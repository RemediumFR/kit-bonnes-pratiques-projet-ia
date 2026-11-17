"""Cherche les données personnelles dans les fichiers d'une archive de conversations.

Avant de committer une archive (skill `archiver-les-conversations`, section 3),
il faut y chercher e-mails, téléphones, IBAN et civilités suivies d'un nom, puis
montrer au membre ce qui a été trouvé. Les mêmes valeurs sans risque reviennent
d'un export à l'autre (données de test du dépôt, exemples, pseudonymes
publics) : ce script les ignore, d'après la liste `valeurs-ignorees.txt` (même
dossier), et n'affiche que les inconnues.

C'est une aide, pas une garantie : un nom propre écrit sans civilité n'est pas
détecté.

Usage (depuis la racine du dépôt) :
    python .claude/skills/archiver-les-conversations/check_personal_data.py \
        docs/archives/conversations/<fichier>.md [...]

Un dossier donné en argument est parcouru (fichiers `.md`). Code de sortie :
0 sans valeur inconnue, 1 s'il en reste, 2 si la liste est introuvable.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_KNOWN = Path(__file__).resolve().with_name("valeurs-ignorees.txt")

# Ce que l'on cherche. Un nom commence par une majuscule, accents compris, et
# peut être composé (« Dubois-Martin »).
NAME = r"[A-ZÀ-Ý][a-zà-ÿ]+(?:-[A-ZÀ-Ý][a-zà-ÿ]+)?"
PATTERNS: dict[str, re.Pattern[str]] = {
    "e-mail": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    # Numéro français, à 10 chiffres ou avec +33, séparé ou non par des
    # espaces, points ou tirets ; jamais au milieu d'un nombre plus long.
    "téléphone": re.compile(r"(?<!\d)(?:\+33 ?|0)[1-9](?:[ .-]?\d{2}){4}(?!\d)"),
    # Code pays, clé, puis groupes de quatre caractères.
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"),
    "civilité suivie d'un nom": re.compile(rf"\b(?:M\.|Mme|Monsieur|Madame) {NAME}"),
}

# Adresses réservées aux exemples (RFC 2606 et RFC 6761) : jamais une vraie
# personne.
RESERVED_DOMAINS = ("example.com", "example.org", "example.net")
RESERVED_SUFFIXES = (".test", ".example", ".invalid")


def key(value: str) -> str:
    """Forme comparable d'une valeur : sans majuscules ni séparateurs, pour que
    « 04 49 35 44 30 » et « 0449354430 » soient la même valeur."""
    return re.sub(r"[\s.\-]", "", value.casefold())


def load_known(path: Path) -> set[str]:
    """Valeurs ignorées : une par ligne, suivie de sa source après un
    « # » ; lignes vides et lignes de commentaire ignorées."""
    known: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.split("#", 1)[0].strip()
        if value:
            known.add(key(value))
    return known


def is_reserved(address: str) -> bool:
    domain = address.rsplit("@", 1)[-1].casefold()
    return domain.endswith(RESERVED_SUFFIXES) or any(
        domain == reserved or domain.endswith("." + reserved)
        for reserved in RESERVED_DOMAINS
    )


def findings(path: Path, known: set[str]) -> list[tuple[int, str, str]]:
    """Valeurs inconnues d'un fichier : (ligne, sorte, valeur)."""
    found: list[tuple[int, str, str]] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(line):
                value = match.group()
                if key(value) in known:
                    continue
                if kind == "e-mail" and is_reserved(value):
                    continue
                found.append((number, kind, value))
    return found


def files_to_check(arguments: list[Path]) -> list[Path]:
    """Fichiers donnés, et fichiers `.md` des dossiers donnés."""
    files: list[Path] = []
    for argument in arguments:
        if argument.is_dir():
            files.extend(sorted(argument.rglob("*.md")))
        else:
            files.append(argument)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="fichiers ou dossiers")
    parser.add_argument(
        "--known",
        type=Path,
        default=DEFAULT_KNOWN,
        help="liste des valeurs ignorées (par défaut : celle du skill)",
    )
    args = parser.parse_args(argv)

    if not args.known.is_file():
        print(f"Liste des valeurs ignorées introuvable : {args.known}", file=sys.stderr)
        return 2
    known = load_known(args.known)

    count = 0
    for path in files_to_check(args.paths):
        for number, kind, value in findings(path, known):
            print(f"{path}:{number}: {kind} : {value}")
            count += 1
    print(
        f"{count} valeur(s) inconnue(s) : à montrer au membre "
        "(fictive ou pseudonyme public : l'ajouter à la liste, avec sa source ; "
        "réelle : la masquer)."
        if count
        else "Aucune valeur inconnue."
    )
    return 1 if count else 0


if __name__ == "__main__":
    raise SystemExit(main())
