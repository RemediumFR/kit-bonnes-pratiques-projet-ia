"""Forme des consignes du dépôt (`.claude/skills/<nom>/DEPOT.md`), à l'essai.

Un skill du kit est copié sans retouche ; les consignes propres au dépôt vivent
dans le fichier `DEPOT.md` de son dossier, que le kit ne livre jamais, en deux
rubriques : « Ajouts » (dont les valeurs que le skill attend du dépôt) et
« Remplacements » (`CLAUDE.md`, « Consignes du dépôt »).

Ce test refuse, avec un message qui nomme le fichier et le remplacement :

- un skill du kit sans la ligne de tête entière, qui demande de lire
  `DEPOT.md`. Seuls les skills du kit sont contrôlés, d'après leur nom
  (`KIT_SKILLS`) : un skill propre au dépôt n'est jamais refusé faute de cette
  ligne, et un skill du kit que le dépôt n'a pas repris n'est pas exigé. Dans
  le kit seulement, un test tient cette liste égale au dossier des skills ;
- un `DEPOT.md` vide, sans ses deux rubriques une fois chacune et dans l'ordre,
  ou sans `SKILL.md` à côté ;
- sous « Remplacements », un texte qui n'est ni un bloc `### R<n> — …` ni
  « Aucun. », ou deux fois le même numéro ;
- un remplacement sans citation du skill (lignes « > »), à la citation de moins
  de 20 caractères, ou absente des fichiers `.md` du skill (espaces et retours à
  la ligne ignorés) : le passage a disparu, ou la citation est fausse ;
- un remplacement sans « Consigne du dépôt : » ou sans « Risque : » rempli
  (« aucun » est permis) ;
- quand `.claude/kit.toml` existe : une valeur attendue par le skill
  (« valeur du dépôt « clé » ») absente du `DEPOT.md`, une puce
  « Valeur « clé » : » vide ou en double, ou dont la clé n'est plus dans le skill.
  Sans `kit.toml` (le kit, un dépôt installé à l'ancienne), ce contrôle ne
  s'applique pas.

Il lit `.claude/kit.toml` à son emplacement, pas la variable `KIT_TOML`, que les
`conftest.py` règlent sur un fichier absent pour éprouver les valeurs du kit.
Les vérifications sont des fonctions, appelées aussi sur des textes fabriqués :
les tests de refus restent dans la suite, même sans aucun `DEPOT.md`. Ce test ne
voit pas une contradiction écrite dans les « Ajouts » : la règle de `CLAUDE.md`
la couvre. Rangé avec le test des descriptions des skills ; il ne dépend
d'aucun hook.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

CLAUDE_FOLDER = Path(__file__).resolve().parents[2]
SKILLS = CLAUDE_FOLDER / "skills"
KIT_TOML = CLAUDE_FOLDER / "kit.toml"
HEAD = (
    "Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte\n"
    "les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des\n"
    "points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).\n"
)
ADDITIONS = "## Ajouts"
REPLACEMENTS = "## Remplacements"
NONE = "Aucun."
INSTRUCTION = "Consigne du dépôt :"
RISK = "Risque :"
MIN_QUOTE = 20
BLOCK_TITLE = re.compile(r"### R(\d+) — \S.*")
# Toute mention « valeur du dépôt « … » » d'un skill, quelle que soit la clé :
# une clé mal écrite (majuscule, espace) est refusée (`key_errors`), jamais
# ignorée en silence.
EXPECTED = re.compile(r"[Vv]aleur du dépôt « ?([^»]*?) ?»")
KEY = re.compile(r"[a-z0-9-]+")
# Lignes qui ouvrent un autre champ d'un remplacement : la fin du précédent.
LABELS = (INSTRUCTION, RISK)
# Titre de Markdown (« # », « ## »…) : sous « Remplacements », seul « ### »
# ouvre un bloc ; tout autre titre est refusé (`depot_errors`).
HEADING = re.compile(r"#+ ")
# Ligne qui ouvre ou ferme un bloc de code balisé (trois espaces au plus devant,
# comme en Markdown) : les lignes du bloc ne sont ni des titres ni des blocs.
FENCE = re.compile(r" {0,3}(```|~~~)")
GIVEN = re.compile(r"- Valeur « ([a-z0-9-]+) » :(.*)")
# Skills livrés par le kit : les seuls dont la ligne de tête est contrôlée. Un
# skill ajouté au kit s'ajoute ici (test_kit_skills_are_listed le rappelle).
KIT_SKILLS = (
    "accueillir-un-membre",
    "archiver-les-conversations",
    "avancer-en-express",
    "cloturer-session",
    "completer-une-pr-empilee",
    "concevoir-un-ecran",
    "corriger-un-bug",
    "ecrire-des-tests",
    "ecrire-du-typescript",
    "lancer-la-demo",
    "modeliser-les-donnees",
    "nettoyer-le-projet",
    "pause-avant-limite",
    "preparer-la-pr",
    "preparer-une-modification",
    "relecture-structurelle",
    "relire-une-pr",
    "revue-des-ressources",
    "travailler-en-mode-booste",
    "verifier-dans-l-application",
)
# Dans le kit, ce test vit dans `modeles/.claude/hooks/tests/`, à côté de
# `INVENTAIRE.md` du kit ; dans un dépôt, dans `.claude/hooks/tests/`.
IN_KIT = (
    CLAUDE_FOLDER.parent.name == "modeles"
    and (CLAUDE_FOLDER.parents[1] / "INVENTAIRE.md").is_file()
)


def squash(text: str) -> str:
    """Le texte sur une ligne : une citation peut être coupée autrement que le skill."""
    return " ".join(text.split())


def body(skill_text: str) -> str:
    """Le skill après son en-tête ; tout le texte s'il n'en a pas."""
    if skill_text.startswith("---\n"):
        end = skill_text.find("\n---\n", 4)
        if end != -1:
            return skill_text[end + len("\n---\n") :]
    return skill_text


def skill_errors(name: str, skill_text: str) -> list[str]:
    """La ligne de tête entière, avant tout autre texte du skill."""
    if squash(body(skill_text)).startswith(squash(HEAD)):
        return []
    return [
        f"{name} : la ligne de tête qui demande de lire DEPOT.md manque ou est incomplète"
    ]


def kit_skill_files(skills: Path) -> list[Path]:
    """`SKILL.md` des skills du kit présents dans `skills` ; ni les skills
    propres au dépôt, ni ceux du kit que le dépôt n'a pas repris."""
    files = (skills / name / "SKILL.md" for name in KIT_SKILLS)
    return [path for path in files if path.is_file()]


def head_line_errors(skills: Path) -> list[str]:
    """La ligne de tête de chaque skill du kit présent dans `skills`."""
    errors: list[str] = []
    for path in kit_skill_files(skills):
        name = f"{path.parent.name}/SKILL.md"
        errors += skill_errors(name, path.read_text(encoding="utf-8"))
    return errors


def expected_keys(skill_texts: str) -> set[str]:
    """Clés des valeurs que le skill attend du dépôt (« valeur du dépôt « clé » »)."""
    return set(EXPECTED.findall(squash(skill_texts)))


def key_errors(name: str, skill_texts: str) -> list[str]:
    """Chaque clé attendue par le skill a la forme d'une clé : minuscules,
    chiffres et tirets. Une clé mal écrite ne pourrait jamais être donnée."""
    return [
        f"{name} : clé « {key} » mal écrite (minuscules, chiffres et tirets)"
        for key in sorted(expected_keys(skill_texts))
        if not KEY.fullmatch(key)
    ]


def section(lines: list[str], title: str) -> list[str]:
    """Lignes d'une rubrique, jusqu'à la rubrique suivante (`## `)."""
    start = lines.index(title) + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return lines[start:end]


def in_code(lines: list[str]) -> list[bool]:
    """Pour chaque ligne, vrai si elle est dans un bloc de code balisé (les
    lignes de balise comprises)."""
    flags: list[bool] = []
    fence: str | None = None
    for line in lines:
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)
            flags.append(True)
        elif fence is not None:
            flags.append(True)
            if match and match.group(1) == fence:
                fence = None
        else:
            flags.append(False)
    return flags


def field(block: list[str], label: str) -> str:
    """Texte qui suit `label` dans un remplacement, jusqu'à la ligne vide
    suivante ou à la ligne qui ouvre un autre champ (`LABELS`) : une consigne
    vide n'avale pas la ligne « Risque : » qui la suit."""
    for index, line in enumerate(block):
        if line.startswith(label):
            text = [line.removeprefix(label)]
            for following in block[index + 1 :]:
                if not following.strip() or following.startswith(LABELS):
                    break
                text.append(following)
            return squash(" ".join(text))
    return ""


def replacement_errors(where: str, block: list[str], skill_texts: str) -> list[str]:
    errors: list[str] = []
    quote = squash(" ".join(line[1:] for line in block if line.startswith(">")))
    if not quote:
        errors.append(f"{where} : aucune citation du skill (lignes « > »)")
    elif len(quote) < MIN_QUOTE:
        errors.append(f"{where} : citation de moins de {MIN_QUOTE} caractères")
    elif quote not in squash(skill_texts):
        errors.append(f"{where} : passage absent du skill : {quote[:80]}")
    if not field(block, INSTRUCTION):
        errors.append(f"{where} : « {INSTRUCTION} » absente ou vide")
    if not field(block, RISK):
        errors.append(f"{where} : ligne « {RISK} » absente ou vide")
    return errors


def depot_errors(name: str, depot_text: str, skill_texts: str | None) -> list[str]:
    """Forme d'un `DEPOT.md` : rubriques, remplacements. `skill_texts` : les
    fichiers `.md` du skill, `None` s'il n'y a pas de `SKILL.md` à côté."""
    if skill_texts is None:
        return [f"{name} : pas de SKILL.md à côté de ce DEPOT.md"]
    if not depot_text.strip():
        return [f"{name} : fichier vide"]
    lines = depot_text.splitlines()
    if lines.count(ADDITIONS) != 1 or lines.count(REPLACEMENTS) != 1:
        return [
            f"{name} : les rubriques « Ajouts » et « Remplacements » une fois chacune"
        ]
    if lines.index(ADDITIONS) > lines.index(REPLACEMENTS):
        return [f"{name} : « Ajouts » vient avant « Remplacements »"]
    errors: list[str] = []
    # « Remplacements » est la dernière rubrique : tout titre qui n'ouvre pas un
    # bloc « ### » (« ## Notes », « ## R2 — … ») ferait sortir de la rubrique
    # des lignes que le test ne lirait plus.
    after = lines[lines.index(REPLACEMENTS) + 1 :]
    errors.extend(
        f"{name} : titre refusé sous « Remplacements », la dernière rubrique "
        f"(un remplacement s'ouvre par « ### R<n> — … ») : {line[:60]}"
        for line, code in zip(after, in_code(after), strict=True)
        if not code and HEADING.match(line) and not line.startswith("### ")
    )
    blocks: list[tuple[str, list[str]]] = []
    loose: list[str] = []
    for line, code in zip(after, in_code(after), strict=True):
        if not code and line.startswith("### "):
            blocks.append((line, []))
        elif blocks:
            blocks[-1][1].append(line)
        elif line.strip():
            loose.append(line.strip())
    if not blocks and loose != [NONE]:
        errors.append(
            f"{name} : sous « Remplacements », des blocs « ### R<n> — … » ou « {NONE} »"
        )
    elif blocks and loose:
        errors.append(
            f"{name} : texte hors d'un bloc sous « Remplacements » : {loose[0][:60]}"
        )
    numbers: set[str] = set()
    for title, block in blocks:
        match = BLOCK_TITLE.fullmatch(title)
        if not match:
            errors.append(f"{name} : titre de remplacement mal formé : {title[:60]}")
            continue
        where = f"{name}, R{match.group(1)}"
        if match.group(1) in numbers:
            errors.append(f"{where} : numéro déjà pris")
        numbers.add(match.group(1))
        errors.extend(replacement_errors(where, block, skill_texts))
    return errors


def given_values(depot_text: str) -> list[tuple[str, str]]:
    """Clé et texte de chaque puce « Valeur « clé » : … » des « Ajouts »."""
    lines = depot_text.splitlines()
    if lines.count(ADDITIONS) != 1:
        return []
    values: list[tuple[str, str]] = []
    in_value = False  # la ligne précédente fait partie d'une puce « Valeur »
    for line in section(lines, ADDITIONS):
        match = GIVEN.fullmatch(line)
        if match:
            values.append((match.group(1), match.group(2)))
            in_value = True
        elif in_value and line.startswith("  ") and line.strip():
            key, text = values[-1]
            values[-1] = (key, f"{text} {line}")
        else:
            in_value = False
    return [(key, squash(text)) for key, text in values]


def value_errors(name: str, expected: set[str], depot_text: str | None) -> list[str]:
    """Chaque valeur attendue est donnée, une fois, non vide, et toujours attendue."""
    if depot_text is None:
        missing = ", ".join(sorted(expected))
        return (
            [f"{name} : pas de DEPOT.md, valeurs attendues : {missing}"]
            if expected
            else []
        )
    errors: list[str] = []
    given = given_values(depot_text)
    keys = [key for key, _ in given]
    for key in sorted(expected - set(keys)):
        errors.append(f"{name} : valeur « {key} » attendue par le skill, absente")
    for key, text in given:
        if key not in expected:
            errors.append(f"{name} : valeur « {key} » qui n'est plus dans le skill")
        if not text:
            errors.append(f"{name} : valeur « {key} » vide (« sans objet » est permis)")
        if keys.count(key) > 1:
            errors.append(f"{name} : valeur « {key} » donnée plusieurs fois")
    return sorted(set(errors), key=errors.index)


def skill_texts_of(folder: Path) -> str | None:
    """Les fichiers `.md` du skill, `DEPOT.md` exclu ; `None` sans `SKILL.md`."""
    if not (folder / "SKILL.md").is_file():
        return None
    files = sorted(p for p in folder.rglob("*.md") if p.name != "DEPOT.md")
    return "\n".join(p.read_text(encoding="utf-8") for p in files)


SKILL_FILES = sorted(SKILLS.glob("*/SKILL.md"))
DEPOT_FILES = sorted(SKILLS.glob("*/DEPOT.md"))


@pytest.mark.parametrize(
    "skill_file", kit_skill_files(SKILLS), ids=lambda path: path.parent.name
)
def test_skill_starts_with_the_head_line(skill_file: Path) -> None:
    name = f"{skill_file.parent.name}/SKILL.md"
    assert skill_errors(name, skill_file.read_text(encoding="utf-8")) == []


def test_kit_skills_are_listed() -> None:
    """Dans le kit seulement : `KIT_SKILLS` nomme tous ses skills, et rien d'autre."""
    if not IN_KIT:
        pytest.skip("hors du kit : la liste ne se compare pas aux skills du dépôt")
    assert sorted(path.parent.name for path in SKILL_FILES) == list(KIT_SKILLS)


@pytest.mark.parametrize("depot_file", DEPOT_FILES, ids=lambda path: path.parent.name)
def test_depot_md_is_well_formed(depot_file: Path) -> None:
    name = f"{depot_file.parent.name}/DEPOT.md"
    text = depot_file.read_text(encoding="utf-8")
    assert depot_errors(name, text, skill_texts_of(depot_file.parent)) == []


@pytest.mark.parametrize("skill_file", SKILL_FILES, ids=lambda path: path.parent.name)
def test_expected_keys_are_well_formed(skill_file: Path) -> None:
    folder = skill_file.parent
    assert key_errors(folder.name, skill_texts_of(folder) or "") == []


def test_expected_values_are_given() -> None:
    if not KIT_TOML.is_file():
        pytest.skip("pas de .claude/kit.toml : valeurs attendues non contrôlées")
    errors: list[str] = []
    for skill_file in SKILL_FILES:
        folder = skill_file.parent
        depot = folder / "DEPOT.md"
        texts = skill_texts_of(folder) or ""
        errors += value_errors(
            f"{folder.name}/DEPOT.md",
            expected_keys(texts),
            depot.read_text(encoding="utf-8") if depot.is_file() else None,
        )
    assert errors == []


# Textes fabriqués : chaque refus est prouvé à chaque passage, même sans DEPOT.md.

SKILL = (
    '---\nname: essai\ndescription: "À suivre quand on essaie."\n---\n\n'
    + HEAD
    + "\n# Essai\n\nLancer les tests avant chaque commit, sans exception aucune.\n"
    "Simuler les services tiers du projet (valeur du dépôt\n« services-tiers », "
    "dans `DEPOT.md`).\n"
)
REFERENCE = "Un modèle de compte rendu, rangé à part dans references/.\n"
DEPOT = """# Consignes du dépôt : essai

Copié du kit sans retouche (commit du kit : `.claude/kit.toml`).

Dernière mise à jour : 01/01/2026.

## Ajouts

- Une consigne de plus.
- Valeur « services-tiers » : messagerie,
  et rien d'autre

## Remplacements

### R1 — tests avant le push

> Lancer les tests avant chaque
> commit, sans exception aucune.

Consigne du dépôt : lancer les tests avant chaque envoi.

Risque : aucun.

### R2 — modèle à part

> rangé à part dans references/

Consigne du dépôt : pas de modèle.

Risque : un compte rendu de forme libre.
"""
NAME = "essai/DEPOT.md"
# Un remplacement dont la consigne porte un bloc de code : ses lignes « # … »
# sont des commentaires, pas des titres.
WITH_CODE = DEPOT.replace(
    "Consigne du dépôt : lancer les tests avant chaque envoi.\n",
    "Consigne du dépôt : lancer les tests avant chaque envoi, ainsi :\n"
    "\n"
    "```bash\n"
    "# installer les dépendances\n"
    "uv sync\n"
    "## puis lancer les tests\n"
    "### R9 — pas un bloc\n"
    "uv run pytest\n"
    "```\n",
)


def check(depot: str = DEPOT) -> list[str]:
    return depot_errors(NAME, depot, SKILL + REFERENCE)


def test_accepts_a_well_formed_depot_md() -> None:
    assert skill_errors("essai/SKILL.md", SKILL) == []
    assert check() == []
    no_replacement = DEPOT.split("### R1")[0] + "Aucun.\n"
    assert check(no_replacement) == []
    assert check(WITH_CODE) == []
    assert expected_keys(SKILL + REFERENCE) == {"services-tiers"}
    assert key_errors("essai", SKILL + REFERENCE) == []
    assert value_errors(NAME, {"services-tiers"}, DEPOT) == []
    assert value_errors(NAME, set(), None) == []


def test_only_kit_skills_need_the_head_line(tmp_path: Path) -> None:
    """Un skill propre au dépôt passe sans ligne de tête ; un skill du kit,
    non ; un skill du kit absent n'est pas exigé."""
    without_head = SKILL.replace(HEAD + chr(10), "")
    for name in ("mon-skill-du-depot", "preparer-la-pr"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "SKILL.md").write_text(without_head, encoding="utf-8")
    assert [path.parent.name for path in kit_skill_files(tmp_path)] == [
        "preparer-la-pr"
    ]
    message = skill_errors("preparer-la-pr/SKILL.md", without_head)
    assert message and head_line_errors(tmp_path) == message
    (tmp_path / "preparer-la-pr" / "SKILL.md").write_text(SKILL, encoding="utf-8")
    assert head_line_errors(tmp_path) == []


def test_refuses_a_skill_without_the_full_head_line() -> None:
    first_line_only = SKILL.replace(HEAD, HEAD.splitlines()[0] + "\n")
    assert skill_errors("essai/SKILL.md", first_line_only) == [
        "essai/SKILL.md : la ligne de tête qui demande de lire DEPOT.md manque ou est incomplète"
    ]
    after_title = SKILL.replace(HEAD + "\n# Essai\n", "# Essai\n\n" + HEAD)
    assert skill_errors("essai/SKILL.md", after_title)


@pytest.mark.parametrize(
    ("depot", "message"),
    [
        ("", "fichier vide"),
        (DEPOT.replace("## Ajouts\n", ""), "une fois chacune"),
        (DEPOT + "\n## Ajouts\n", "une fois chacune"),
        (
            DEPOT.replace("## Ajouts", "## X")
            .replace("## Remplacements", "## Ajouts")
            .replace("## X", "## Remplacements"),
            "vient avant",
        ),
    ],
    ids=["vide", "sans-ajouts", "ajouts-deux-fois", "ordre-inverse"],
)
def test_refuses_a_depot_md_without_its_two_sections(depot: str, message: str) -> None:
    errors = check(depot)
    assert len(errors) == 1
    assert errors[0].startswith(f"{NAME} : ") and message in errors[0]
    assert depot_errors(NAME, DEPOT, None) == [
        f"{NAME} : pas de SKILL.md à côté de ce DEPOT.md"
    ]


@pytest.mark.parametrize(
    ("depot", "message"),
    [
        (
            DEPOT.split("### R1")[0] + "Rien à remplacer.\n",
            "des blocs « ### R<n> — … » ou « Aucun. »",
        ),
        (DEPOT.split("### R1")[0], "des blocs « ### R<n> — … » ou « Aucun. »"),
        (
            DEPOT.replace("## Remplacements\n", "## Remplacements\n\nVoir plus bas.\n"),
            "texte hors d'un bloc",
        ),
        (
            DEPOT.replace("### R2 — modèle à part", "### R2 modèle à part"),
            "titre de remplacement mal formé",
        ),
        (
            DEPOT.replace("### R2 —", "### R1 —"),
            "essai/DEPOT.md, R1 : numéro déjà pris",
        ),
        (
            DEPOT.split("### R1")[0]
            + "Aucun.\n\n## Notes\n\n### R1 — sans citation ni risque\n",
            "titre refusé sous « Remplacements »",
        ),
        (
            DEPOT.replace("### R2 —", "## R2 —"),
            "titre refusé sous « Remplacements »",
        ),
        (
            DEPOT + "\n# Annexe\n\nUn texte que personne ne lit.\n",
            "titre refusé sous « Remplacements »",
        ),
        (
            WITH_CODE + "\n## Notes\n",
            "titre refusé sous « Remplacements »",
        ),
    ],
    ids=[
        "texte-libre",
        "rubrique-vide",
        "texte-avant-les-blocs",
        "titre-sans-tiret",
        "numero-double",
        "rubrique-apres-remplacements",
        "bloc-de-niveau-deux",
        "titre-de-niveau-un",
        "titre-apres-un-bloc-de-code",
    ],
)
def test_refuses_text_that_is_not_a_replacement_block(depot: str, message: str) -> None:
    errors = check(depot)
    assert any(message in error for error in errors), errors


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("> rangé à part dans references/\n", "", "R2 : aucune citation du skill"),
        (
            "> rangé à part dans references/",
            "> rangé à part",
            "R2 : citation de moins de 20 caractères",
        ),
        (
            "> commit, sans exception aucune.",
            "> commit, sans aucune exception.",
            "R1 : passage absent du skill",
        ),
    ],
    ids=["sans-citation", "citation-courte", "citation-fausse"],
)
def test_refuses_a_replacement_whose_quote_is_not_in_the_skill(
    old: str, new: str, message: str
) -> None:
    errors = check(DEPOT.replace(old, new))
    assert len(errors) == 1
    assert errors[0].startswith(f"{NAME}, ") and message in errors[0]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "Consigne du dépôt : pas de modèle.\n",
            "",
            "R2 : « Consigne du dépôt : » absente ou vide",
        ),
        (
            "Consigne du dépôt : pas de modèle.",
            "Consigne du dépôt :",
            "R2 : « Consigne du dépôt : » absente ou vide",
        ),
        ("Risque : aucun.\n", "", "R1 : ligne « Risque : » absente ou vide"),
        ("Risque : aucun.", "Risque :  ", "R1 : ligne « Risque : » absente ou vide"),
        (
            "Consigne du dépôt : pas de modèle.\n\nRisque",
            "Consigne du dépôt :\nRisque",
            "R2 : « Consigne du dépôt : » absente ou vide",
        ),
        (
            "Consigne du dépôt : pas de modèle.\n\nRisque : un compte rendu de forme libre.",
            "Risque :\nConsigne du dépôt : pas de modèle.",
            "R2 : ligne « Risque : » absente ou vide",
        ),
    ],
    ids=[
        "sans-consigne",
        "consigne-vide",
        "sans-risque",
        "risque-vide",
        "consigne-vide-collee-au-risque",
        "risque-vide-colle-a-la-consigne",
    ],
)
def test_refuses_a_replacement_without_instruction_or_risk(
    old: str, new: str, message: str
) -> None:
    errors = check(DEPOT.replace(old, new))
    assert len(errors) == 1
    assert errors[0].startswith(f"{NAME}, ") and message in errors[0]


@pytest.mark.parametrize(
    "mention",
    [
        "valeur du dépôt « Services-Tiers »",
        "valeur du dépôt « services tiers »",
        "Valeur du dépôt « services_tiers »",
        "valeur du dépôt «  »",
    ],
    ids=["majuscules", "espace", "souligne", "vide"],
)
def test_refuses_a_badly_written_key_in_a_skill(mention: str) -> None:
    skill = SKILL.replace("valeur du dépôt\n« services-tiers »", mention)
    assert skill != SKILL
    errors = key_errors("essai", skill)
    assert len(errors) == 1 and "mal écrite" in errors[0], errors


@pytest.mark.parametrize(
    ("expected", "depot", "message"),
    [
        (
            {"services-tiers", "ports"},
            DEPOT,
            "valeur « ports » attendue par le skill, absente",
        ),
        (set(), DEPOT, "valeur « services-tiers » qui n'est plus dans le skill"),
        (
            {"services-tiers"},
            DEPOT.replace("messagerie,\n  et rien d'autre", ""),
            "valeur « services-tiers » vide (« sans objet » est permis)",
        ),
        (
            {"services-tiers"},
            DEPOT.replace(
                "- Une consigne",
                "- Valeur « services-tiers » : sans objet\n- Une consigne",
            ),
            "valeur « services-tiers » donnée plusieurs fois",
        ),
        (
            {"services-tiers"},
            None,
            "pas de DEPOT.md, valeurs attendues : services-tiers",
        ),
    ],
    ids=[
        "valeur-absente",
        "cle-disparue",
        "valeur-vide",
        "valeur-en-double",
        "sans-depot-md",
    ],
)
def test_refuses_missing_empty_or_unknown_values(
    expected: set[str], depot: str | None, message: str
) -> None:
    errors = value_errors(NAME, expected, depot)
    assert errors == [f"{NAME} : {message}"]
