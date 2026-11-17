"""Lecture des commandes de Claude, pour push_guard.py (« forme simple »).

Chercher les envois dangereux un par un ne finissait jamais : chaque revue en
trouvait de nouveaux. Le garde-fou pose donc deux questions, dans cet ordre.

1. Quelles commandes la ligne contient-elle vraiment ? `simple_commands` la
   découpe comme le shell (Bash ou PowerShell). Un texte cité n'est jamais une
   commande : entre apostrophes, texte saisi cité (`<<'EOF'`), here-string
   PowerShell (`@'…'@`), commentaire. L'intérieur d'un `$(…)` ou d'apostrophes
   inverses (Bash) en est une, même entre guillemets. Cette lecture est large
   exprès : un mot vu à tort ne fait qu'exiger la forme simple.
2. La ligne a-t-elle la forme simple ? `simple_form` n'accepte qu'une commande,
   sur une ligne, faite de mots ordinaires et de textes entre guillemets sans
   `$`, sans apostrophe inverse ni antislash, suivie au plus de `2>&1` et d'un
   filtre de sortie (`| tail -3`). Ce qu'elle accepte a le même sens pour Bash
   et pour PowerShell : rien ne s'y exécute en plus de la commande lue.

Les deux shells ne forment pas leurs mots de la même façon (revue de
sécurité). Bash colle les morceaux d'un mot (`'ori'gin` : `origin`). Windows
PowerShell 5.1 finit au guillemet fermant un mot qui commence par un texte cité
(`'origin'main` : deux mots), ne passe pas un texte vide au programme, retire un
`"` placé entre apostrophes et coupe `-x.y` en `-x` et `.y`. La lecture large
suit ce qu'elle peut suivre ; la forme simple n'accepte en PowerShell que des
mots d'un seul morceau, qui n'ont qu'un sens (`_powershell_word`).

Rien n'est exécuté ici.
"""

from __future__ import annotations

import re
from typing import Literal, NamedTuple

Dialect = Literal["bash", "powershell"]

# Au-delà, la ligne est jugée illisible : la lecture reste bornée en temps et
# en profondeur, quel que soit le nombre de `$(…)` imbriqués.
MAX_DEPTH = 64

# PowerShell lit aussi les guillemets typographiques comme des guillemets.
POWERSHELL_SINGLE_QUOTES = "'‘’‚‛"
POWERSHELL_DOUBLE_QUOTES = '"“”„'

# Ce qui sépare deux commandes, ou une commande de la cible d'une redirection.
OPERATORS = frozenset(";&|<>")

# Remplace dans un mot la sortie d'une substitution, inconnue avant l'exécution.
SUBSTITUTED = "\x00"


class Unreadable(ValueError):
    """Ligne que le garde-fou ne sait pas découper (guillemets non fermés…)."""


class _Command:
    """La commande en cours de lecture : ses mots, sans leurs guillemets."""

    def __init__(self, found: list[list[str]]) -> None:
        self.found = found
        self.words: list[str] = []
        self.word: list[str] | None = None

    def add(self, text: str) -> None:
        if self.word is None:
            self.word = []
        self.word.append(text)

    def at_word_start(self) -> bool:
        return self.word is None

    def end_word(self) -> None:
        if self.word is not None:
            self.words.append("".join(self.word))
            self.word = None

    def end(self) -> None:
        self.end_word()
        if self.words:
            self.found.append(self.words)
        self.words = []


class _Reader:
    """Découpe une ligne de commande en commandes simples, à tous les niveaux."""

    def __init__(self, text: str, dialect: Dialect, depth: int = 0) -> None:
        self.text = text
        self.pos = 0
        self.dialect: Dialect = dialect
        self.depth = depth
        self.commands: list[list[str]] = []
        # Textes saisis (heredoc) annoncés sur la ligne en cours : délimiteur,
        # corps cité (jamais lu comme du code), tabulations retirées (`<<-`).
        self.heredocs: list[tuple[str, bool, bool]] = []

    @property
    def powershell(self) -> bool:
        return self.dialect == "powershell"

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def line_end(self, position: int) -> int:
        """Position de la fin de la ligne qui contient `position`."""
        end = self.text.find("\n", position)
        return len(self.text) if end == -1 else end

    def substitution(
        self, command: _Command, closer: str, comments: bool = True
    ) -> None:
        """`$(…)`, apostrophes inverses… : leur contenu est lu comme des
        commandes, et le mot n'en garde qu'une marque."""
        self.code(closer, comments)
        command.add(SUBSTITUTED)

    def escape(self, command: _Command) -> None:
        """Caractère échappé (`\\x` en Bash, `` `x `` en PowerShell) : x tel quel ;
        suivi d'une fin de ligne : la ligne continue."""
        escaped = self.peek()
        self.pos += 1
        if escaped and escaped != "\n":
            command.add(escaped)

    def code(self, closer: str | None, comments: bool = True) -> None:
        """Lit des commandes jusqu'à `closer` (consommé) ou la fin du texte."""
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise Unreadable("trop d'imbrications")
        command = _Command(self.commands)
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == closer:
                self.pos += 1
                command.end()
                self.depth -= 1
                return
            self.pos += 1
            if char == "\n":
                command.end()
                self.read_heredoc_bodies()
            elif char in " \t\r" or (self.powershell and char.isspace()):
                command.end_word()
            elif char == "#" and comments and command.at_word_start():
                self.skip_to_line_end()
            elif self.powershell:
                self.powershell_char(char, command)
            else:
                self.bash_char(char, command)
        if closer is not None:
            raise Unreadable(f"« {closer} » jamais fermé")
        command.end()
        self.depth -= 1

    # --- Bash ------------------------------------------------------------------------

    def bash_char(self, char: str, command: _Command) -> None:
        if char == "<" and self.peek() == "<":
            self.pos += 1
            if self.peek() == "<":  # `<<<` : le mot suivant est lu comme du code
                self.pos += 1
            else:
                self.register_heredoc()
            command.end_word()
        elif char in OPERATORS or char == ")":
            command.end()
        elif char == "(":
            command.end()
            self.code(")")
        elif char == "'":
            command.add(self.until("'"))
        elif char == '"':
            command.add("")  # `""` est un mot, même vide : `git -C "" push`
            self.bash_double_quotes(command)
        elif char == "\\":
            self.escape(command)
        elif char == "`":
            self.substitution(command, "`")
        elif char == "$":
            self.bash_dollar(command)
        else:
            command.add(char)

    def bash_dollar(self, command: _Command) -> None:
        following = self.peek()
        if following == "(":  # `$(…)` et `$((…))`
            self.pos += 1
            self.substitution(command, ")")
        elif following == "{":  # `${x:-$(…)}` : `#` n'y ouvre pas de commentaire
            self.pos += 1
            self.substitution(command, "}", comments=False)
        elif following == "'":  # `$'…'` : antislash d'échappement
            self.pos += 1
            command.add(self.until("'", escape="\\"))
        elif following != '"':
            command.add("$")

    def bash_double_quotes(self, command: _Command, closer: str | None = '"') -> None:
        """Texte entre guillemets, jusqu'à `closer` ; sans `closer`, jusqu'à la fin
        du texte (corps d'un texte saisi non cité, qui suit les mêmes règles)."""
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == closer:
                return
            if char == "\\" and self.peek() in {"$", "`", '"', "\\", "\n"}:
                self.escape(command)
            elif char == "$" and self.peek() in {"(", "{"}:
                self.bash_dollar(command)
            elif char == "`":
                self.substitution(command, "`")
            else:
                command.add(char)
        if closer is not None:
            raise Unreadable("guillemets jamais fermés")

    def register_heredoc(self) -> None:
        """`<<EOF`, `<<-EOF`, `<<'EOF'`, `<< "EOF"`, `<<\\EOF` : le corps suit la
        prochaine fin de ligne ; cité, il n'est jamais lu comme du code."""
        strip_tabs = self.peek() == "-"
        if strip_tabs:
            self.pos += 1
        while self.peek() in {" ", "\t"}:
            self.pos += 1
        delimiter: list[str] = []
        quoted = False
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char in " \t\r\n()" or char in OPERATORS:
                break
            self.pos += 1
            if char in {"'", '"'}:
                quoted = True
                delimiter.append(self.until(char))
            elif char == "\\":
                quoted = True
                delimiter.append(self.peek())
                self.pos += 1
            else:
                delimiter.append(char)
        if not delimiter:
            raise Unreadable("texte saisi sans délimiteur")
        self.heredocs.append(("".join(delimiter), quoted, strip_tabs))

    def read_heredoc_bodies(self) -> None:
        """Corps des textes saisis annoncés sur la ligne qui vient de finir."""
        pending, self.heredocs = self.heredocs, []
        for delimiter, quoted, strip_tabs in pending:
            body: list[str] = []
            while True:
                if self.pos >= len(self.text):
                    raise Unreadable(f"texte saisi sans sa ligne « {delimiter} »")
                end = self.line_end(self.pos)
                line = self.text[self.pos : end]
                self.pos = min(end + 1, len(self.text))
                compared = line.rstrip("\r")
                if (compared.lstrip("\t") if strip_tabs else compared) == delimiter:
                    break
                body.append(line)
            if not quoted:
                self.read_expandable("\n".join(body))

    # --- PowerShell ------------------------------------------------------------------

    def powershell_char(self, char: str, command: _Command) -> None:
        if char == "<" and self.peek() == "#":
            end = self.text.find("#>", self.pos + 1)
            if end == -1:
                raise Unreadable("commentaire <# jamais fermé")
            self.pos = end + 2
        elif char in OPERATORS or char in "{})":
            command.end()
        elif char == "(":
            command.end()
            self.code(")")
        elif char == ",":
            command.end_word()  # `push,origin` : deux éléments d'un tableau
        elif char in POWERSHELL_SINGLE_QUOTES + POWERSHELL_DOUBLE_QUOTES:
            self.powershell_quoted(char, command)
        elif char == "`":
            self.escape(command)
        elif char == "$" and self.peek() == "(":
            self.pos += 1
            self.substitution(command, ")")
        elif char == "$" and self.peek() == "{":  # `${nom}` : un nom de variable
            self.until("}", escape="`")
            command.add("$")
        elif char == "@" and self.here_string_follows():
            self.powershell_here_string(command)
        else:
            command.add(char)

    def powershell_quoted(self, quote: str, command: _Command) -> None:
        """Texte entre guillemets ou apostrophes. Un mot qui commence par lui
        finit à son guillemet fermant (`'pr'merge` : les mots `pr` et `merge`) ;
        un mot qui commence nu continue (`--base='main'` : un seul mot)."""
        starts_word = command.at_word_start()
        command.add("")  # `''` est un mot, même vide
        if quote in POWERSHELL_SINGLE_QUOTES:
            command.add(self.powershell_single_quotes())
        else:
            self.powershell_double_quotes(command)
        if starts_word:
            command.end_word()

    def powershell_single_quotes(self) -> str:
        text: list[str] = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char in POWERSHELL_SINGLE_QUOTES:
                if self.peek() and self.peek() in POWERSHELL_SINGLE_QUOTES:
                    text.append(char)  # `''` : une apostrophe
                    self.pos += 1
                    continue
                return "".join(text)
            text.append(char)
        raise Unreadable("apostrophes jamais fermées")

    def powershell_double_quotes(self, command: _Command, closed: bool = True) -> None:
        """Texte entre guillemets ; non fermé (`closed=False`), jusqu'à la fin du
        texte (corps d'une here-string `@"…"@`, qui suit les mêmes règles)."""
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if closed and char in POWERSHELL_DOUBLE_QUOTES:
                if self.peek() and self.peek() in POWERSHELL_DOUBLE_QUOTES:
                    command.add(char)  # `""` : un guillemet
                    self.pos += 1
                    continue
                return
            if char == "`":
                self.escape(command)
            elif char == "$" and self.peek() == "(":
                self.pos += 1
                self.substitution(command, ")")
            else:
                command.add(char)
        if closed:
            raise Unreadable("guillemets jamais fermés")

    def here_string_follows(self) -> bool:
        """`@'` ou `@"` suivi de la fin de la ligne : début d'une here-string."""
        quote = self.peek()
        if (
            not quote
            or quote not in POWERSHELL_SINGLE_QUOTES + POWERSHELL_DOUBLE_QUOTES
        ):
            return False
        end = self.line_end(self.pos)
        return end < len(self.text) and not self.text[self.pos + 1 : end].strip()

    def powershell_here_string(self, command: _Command) -> None:
        """Corps jusqu'à la ligne qui commence par `'@` (ou `"@`) ; `@'…'@` est un
        texte, `@"…"@` peut contenir des `$(…)`."""
        literal = self.peek() in POWERSHELL_SINGLE_QUOTES
        quotes = POWERSHELL_SINGLE_QUOTES if literal else POWERSHELL_DOUBLE_QUOTES
        start = self.line_end(self.pos) + 1
        position = start
        while position < len(self.text):
            end = self.line_end(position)
            line = self.text[position:end]
            if len(line) >= 2 and line[0] in quotes and line[1] == "@":
                body = self.text[start : max(position - 1, start)]
                self.pos = position + 2
                if not literal:
                    self.read_expandable(body)
                command.add(body)
                return
            position = end + 1
        raise Unreadable("here-string jamais fermée")

    # --- Commun ----------------------------------------------------------------------

    def until(self, quote: str, escape: str | None = None) -> str:
        """Texte jusqu'au caractère `quote` (consommé), sans interprétation."""
        text: list[str] = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(text)
            if char == escape:
                text.append(self.peek())
                self.pos += 1
            else:
                text.append(char)
        raise Unreadable(f"« {quote} » jamais fermé")

    def skip_to_line_end(self) -> None:
        self.pos = self.line_end(self.pos)

    def read_expandable(self, body: str) -> None:
        """Commandes d'un texte qui suit les règles des guillemets sans en avoir :
        texte saisi non cité (Bash), here-string `@"…"@` (PowerShell)."""
        reader = _Reader(body, self.dialect, self.depth)
        text_around = _Command([])  # le texte lui-même n'est pas une commande
        if self.powershell:
            reader.powershell_double_quotes(text_around, closed=False)
        else:
            reader.bash_double_quotes(text_around, closer=None)
        self.commands.extend(reader.commands)


def simple_commands(text: str, dialect: Dialect) -> list[list[str]]:
    """Toutes les commandes simples de la ligne, à tous les niveaux d'imbrication,
    mots sans leurs guillemets ; Unreadable si le garde-fou ne sait pas la lire."""
    reader = _Reader(text, dialect)
    reader.code(None)
    if reader.heredocs:
        raise Unreadable("texte saisi annoncé sur la dernière ligne, sans corps")
    return reader.commands


# --- Forme simple ---------------------------------------------------------------------


class Word(NamedTuple):
    """Un mot de la forme simple : tel qu'écrit, et sans ses guillemets."""

    raw: str
    value: str


# Caractères d'un mot ordinaire : sans sens particulier pour Bash ni PowerShell.
BARE_START = "A-Za-z0-9_./:=+~^"
BARE = BARE_START + "-"
BARE_WITHOUT_DOT = "A-Za-z0-9_/:=+~^-"


def _bash_word() -> str:
    """Un mot de la forme simple en Bash, qui colle ses morceaux : caractères
    ordinaires, textes entre guillemets sans `$`, apostrophe inverse ni
    antislash, textes entre apostrophes."""
    return rf"""(?:[{BARE}]|"[^"$`\\\r\n]*"|'[^'\r\n]*')+"""


def _powershell_word() -> str:
    """Un mot de la forme simple en PowerShell : un seul morceau, suivi d'un
    espace, d'un `|` ou de la fin.

    Soit un mot ordinaire, sans point s'il commence par un seul tiret (`-x.y`
    est coupé en `-x` et `.y`). Soit un seul texte cité, jamais vide (un texte
    vide n'est pas passé au programme) : entre guillemets, sans `$`, apostrophe
    inverse ni antislash ; entre apostrophes, sans guillemet (retiré, ou qui
    coupe le mot) ni antislash final (qui avale les mots suivants). Les
    guillemets typographiques, que PowerShell lit comme des guillemets, sont
    exclus.
    """
    single, double = POWERSHELL_SINGLE_QUOTES, POWERSHELL_DOUBLE_QUOTES
    return (
        rf"(?:--[{BARE}]*"
        rf"|-[{BARE_WITHOUT_DOT}]*"
        rf"|[{BARE_START}][{BARE}]*"
        rf'|"[^{double}$`\\\r\n]+"'
        rf"|'[^{single}{double}\r\n]*[^{single}{double}\\\r\n]'"
        r")(?=[ \t|]|$)"
    )


def _simple_token(word: str) -> re.Pattern[str]:
    """Morceaux de la forme simple : espaces, `2>&1`, `|`, et les mots du shell
    (`word`). Chaque morceau commence par un caractère différent : la lecture
    reste linéaire."""
    return re.compile(
        r"(?P<space>[ \t]+)"
        r"|(?P<redirect>2>&1)(?=[ \t|]|$)"
        r"|(?P<pipe>\|)"
        rf"|(?P<word>{word})"
    )


SIMPLE_TOKENS: dict[Dialect, re.Pattern[str]] = {
    "bash": _simple_token(_bash_word()),
    "powershell": _simple_token(_powershell_word()),
}

QUOTED = re.compile(r'"([^"]*)"|\'([^\']*)\'')

# Filtres de sortie admis après l'envoi, sous leur forme écrite.
OUTPUT_FILTERS = (
    re.compile(r"(?:tail|head) (?:-n )?-?[0-9]{1,4}"),
    re.compile(r"(?i:select-object) -(?i:last|first) [0-9]{1,4}"),
)


def simple_form(text: str, dialect: Dialect) -> list[Word] | None:
    """Les mots de la commande si la ligne a la forme simple, sinon None."""
    token = SIMPLE_TOKENS[dialect]
    words: list[Word] = []
    after: list[str] = []  # `2>&1`, `|` et le filtre de sortie, dans l'ordre
    position = 0
    while position < len(text):
        match = token.match(text, position)
        if match is None:
            return None
        position = match.end()
        if match["space"]:
            continue
        if match["word"] and not after:
            words.append(Word(match[0], _unquote(match[0])))
        else:
            after.append(match[0])
    if not words or not _valid_ending(after):
        return None
    return words


def _unquote(raw: str) -> str:
    return QUOTED.sub(lambda match: match[1] or match[2] or "", raw)


def _valid_ending(after: list[str]) -> bool:
    """Rien, `2>&1`, un filtre `| …`, ou `2>&1` puis le filtre."""
    if after[:1] == ["2>&1"]:
        after = after[1:]
    if not after:
        return True
    if after[0] != "|":
        return False
    rest = " ".join(after[1:])
    return any(pattern.fullmatch(rest) for pattern in OUTPUT_FILTERS)
