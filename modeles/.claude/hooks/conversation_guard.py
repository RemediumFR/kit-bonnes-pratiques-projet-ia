"""Avertissement « une conversation par sujet » (hook UserPromptSubmit de Claude Code).

La règle « Une conversation par sujet » (docs/guide-prompting.md) n'a
pas été tenue dans le projet d'origine : un audit des jetons y a trouvé une
conversation qui couvrait de nombreuses branches. `CLAUDE.md` demande alors un contrôle automatique plutôt qu'une phrase
de plus. Ce script en est un, qui avertit sans jamais bloquer :

- quand la branche Git active n'est plus celle du début de la conversation, une
  fois par changement ;
- quand le contexte de la conversation franchit un palier (200 000 jetons par
  défaut, puis 400 000, 600 000…), une fois par palier.

Claude Code le lance avant chaque message de l'utilisateur, et lui passe en JSON
l'identifiant de la session, le chemin du fichier de conversation et le dossier
de travail. Le script ne lit que des métadonnées : la branche (champ `gitBranch`)
et les compteurs de jetons (bloc `usage`), jamais le texte des messages. Il
n'envoie rien à l'extérieur. Il garde, dans un dossier propre à l'utilisateur
(`~/.cache/projet-conversation-guard/`), un petit fichier d'état par
conversation pour ne pas répéter un avertissement.

Ne jamais bloquer : pour ce hook, seul le code de sortie 2 bloque le message
(documentation de Claude Code, « Hooks reference »). Le script sort toujours avec
0 ; toute erreur le rend muet. uv et Python, eux, sortent avec 2 si le script ou
Python 3.12 manque : la commande de `.claude/settings.json` finit donc par
`|| exit 1` (erreur affichée, message non bloqué ; revue de sécurité).

Seuil personnel : variable d'environnement PROJET_CONTEXT_THRESHOLD (nombre
de jetons ; 0 coupe l'avertissement de seuil), à mettre dans la rubrique `env`
de son `.claude/settings.local.json`. Décision : docs/outils.md, « Avertissement
une conversation par sujet ».
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, TextIO

# Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
# chemin d'import : il est ajouté ici, pour trouver le module commun aux hooks,
# versionné avec ce script (aucune variable d'environnement n'est lue).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Import placé après l'ajout du dossier au chemin : seule façon de trouver le
# module voisin sous `python -I` (ruff l'accepte après `sys.path.insert`).
from hook_support import (
    current_branch,
    prompt_output,
    read_state,
    safe_name,
    state_path,
    use_utf8_streams,
    user_state_dir,
    write_state,
)

DEFAULT_THRESHOLD = 200_000
THRESHOLD_VARIABLE = "PROJET_CONTEXT_THRESHOLD"  # <à adapter : nom du projet>

# La branche du début figure dès les premières lignes du fichier de conversation
# (3e ligne dans les conversations du projet d'origine).
HEAD_LINES = 50

# Le fichier de conversation peut dépasser 20 Mo : on le lit depuis la fin, par
# morceaux de plus en plus grands, jusqu'au dernier compteur de jetons.
FIRST_TAIL_BYTES = 256 * 1024

# Branches créées par l'application de bureau pour ses worktrees. `CLAUDE.md`
# impose feat/, fix/, chore/ ou docs/ : quitter une branche claude/ pour sa vraie
# branche est le premier pas attendu, pas un nouveau sujet.
PLACEHOLDER_PREFIX = "claude/"

# Un nom de branche est recopié dans le message destiné à Claude : il passe par
# `safe_name` du module commun (caractères ordinaires, longueur bornée).

# Branche relue dans le fichier d'état : au-delà, l'état est jugé trafiqué.
MAX_STATE_BRANCH_LENGTH = 255

GUIDE = "docs/guide-prompting.md, « Une conversation par sujet »"
GRID = "docs/guide-prompting.md, « Résumer ou repartir »"
# Ligne ajoutée quand un palier de contexte est franchi (grille « Résumer ou repartir »).
CONTEXT_ADVICE = (
    "Même sujet, au milieu d'une étape : continuer, ou /compact puis relire le "
    "skill en cours. Sujet terminé ou nouveau : commiter, puis nouvelle "
    f"conversation ({GRID})."
)


@dataclass
class State:
    """Ce que le script retient d'une conversation entre deux messages."""

    reference_branch: str | None = None
    warned_branch: str | None = None
    warned_level: int = 0


def read_threshold(environ: Mapping[str, str]) -> int:
    """Seuil en jetons ; 0 coupe l'avertissement. Valeur illisible : le défaut."""
    raw = environ.get(THRESHOLD_VARIABLE, "").strip()
    if not raw:
        return DEFAULT_THRESHOLD
    try:
        value = int(raw.replace("_", "").replace(" ", ""))
    except ValueError:
        return DEFAULT_THRESHOLD
    return max(value, 0)


def first_branch(transcript: Path) -> str | None:
    """Branche du début de la conversation, d'après ses premières lignes."""
    with transcript.open(encoding="utf-8", errors="replace") as lines:
        for number, line in enumerate(lines):
            if number >= HEAD_LINES:
                break
            entry = _parse(line)
            branch = entry.get("gitBranch") if entry else None
            if isinstance(branch, str) and branch:
                return branch
    return None


def last_context_tokens(transcript: Path) -> int | None:
    """Taille du contexte de la dernière réponse de la conversation principale.

    Contexte = jetons d'entrée + lecture du cache + écriture du cache (définition
    de la barre d'état de Claude Code). Les réponses des sous-agents
    (`isSidechain`) ont leur propre contexte : elles sont ignorées.
    """
    size = transcript.stat().st_size
    chunk = FIRST_TAIL_BYTES
    while True:
        start = max(size - chunk, 0)
        with transcript.open("rb") as handle:
            handle.seek(start)
            data = handle.read()
        lines = data.split(b"\n")
        if start > 0:
            lines = lines[1:]  # première ligne coupée par le début du morceau
        for line in reversed(lines):
            tokens = _context_of(_parse(line.decode("utf-8", errors="replace")))
            if tokens is not None:
                return tokens
        if start == 0:
            return None
        chunk *= 4


def _context_of(entry: dict[str, Any] | None) -> int | None:
    """Contexte d'une réponse de la conversation principale, sinon None."""
    if not entry or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict):
        return None
    keys = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    values = [usage.get(key, 0) for key in keys]
    counts = [value for value in values if isinstance(value, int) and value >= 0]
    return sum(counts) if len(counts) == len(keys) else None


def _parse(line: str) -> dict[str, Any] | None:
    """Une ligne JSON du fichier de conversation, ou None si elle est illisible."""
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    return entry if isinstance(entry, dict) else None


def load_state(path: Path) -> State:
    """État retenu pour la conversation ; un état illisible repart de zéro."""
    raw = read_state(path)
    if raw is None:
        return State()
    level = raw.get("warned_level")
    return State(
        reference_branch=_stored_branch(raw.get("reference_branch")),
        warned_branch=_stored_branch(raw.get("warned_branch")),
        warned_level=level if isinstance(level, int) and level >= 0 else 0,
    )


def _stored_branch(value: object) -> str | None:
    """Branche relue dans l'état ; une valeur invalide ou démesurée est oubliée."""
    if isinstance(value, str) and 0 < len(value) <= MAX_STATE_BRANCH_LENGTH:
        return value
    return None


def check_branch(state: State, start: str | None, current: str | None) -> str | None:
    """Met l'état à jour ; rend le constat à signaler si la branche a changé."""
    if state.reference_branch is None:
        state.reference_branch = start or current
    reference = state.reference_branch
    if current is None or reference is None:
        return None
    if reference.startswith(PLACEHOLDER_PREFIX) and not current.startswith(
        PLACEHOLDER_PREFIX
    ):
        # Premier passage de la branche du worktree à la vraie branche du sujet.
        state.reference_branch = current
        state.warned_branch = None
        return None
    if current == reference:
        state.warned_branch = None  # retour au point de départ : on réarme
        return None
    if current == state.warned_branch:
        return None
    state.warned_branch = current
    return (
        f"la conversation a commencé sur la branche « {safe_name(reference)} » et se "
        f"poursuit sur « {safe_name(current)} »"
    )


def check_context(state: State, tokens: int | None, threshold: int) -> str | None:
    """Met l'état à jour ; rend le constat à signaler si un palier est franchi."""
    if tokens is None or threshold <= 0:
        return None
    level = tokens // threshold
    if level < state.warned_level:
        # Le contexte a baissé (/compact) : un nouveau franchissement comptera.
        state.warned_level = level
        return None
    if level == state.warned_level:
        return None
    state.warned_level = level
    return (
        f"le contexte de la conversation atteint {_thousands(tokens)} jetons "
        f"(palier de {_thousands(threshold)}) ; chaque réponse relit tout ce contexte"
    )


def _thousands(number: int) -> str:
    """12345678 → « 12 345 678 » (espace insécable fine, usage français)."""
    return f"{number:,}".replace(",", " ")


def build_output(
    findings: list[str], *, context_crossed: bool = False
) -> dict[str, Any]:
    """Message pour l'humain (systemMessage) et consigne pour Claude.

    `context_crossed` : un palier de contexte vient d'être franchi ; le message
    ajoute alors la grille « résumer ou repartir ».
    """
    facts = " ; ".join(findings)
    human = (
        f"Avertissement : {facts}. Un nouveau sujet qui deviendra sa propre PR "
        f"s'ouvre de préférence dans une nouvelle conversation ({GUIDE})."
    )
    model = (
        f"Avertissement automatique du hook conversation_guard : {facts}. "
        f"Selon {GUIDE}, propose à l'utilisateur, en une phrase et sans "
        "interrompre la tâche en cours, d'ouvrir une nouvelle conversation pour le "
        "prochain sujet, avec une demande de départ en trois parties (tâche, "
        "contexte, scénarios de vérification)."
    )
    if context_crossed:
        human = f"{human} {CONTEXT_ADVICE}"
        model = (
            f"{model} Le contexte a franchi un palier : applique la grille de "
            f"{GRID} (sujet, taille du contexte, travail non commité, besoin de "
            "l'historique, longue pause) et dis en une phrase l'option retenue "
            "(continuer, /compact ou nouvelle conversation) et pourquoi."
        )
    return prompt_output(human, model)


def run(
    stdin: TextIO,
    stdout: TextIO,
    state_dir: Path,
    environ: Mapping[str, str],
) -> None:
    """Lit l'entrée du hook, met l'état à jour, écrit l'avertissement éventuel."""
    payload = json.load(stdin)
    if not isinstance(payload, dict):
        return
    path = state_path(state_dir, payload.get("session_id"))
    if path is None:
        return
    cwd = payload.get("cwd")
    transcript_value = payload.get("transcript_path")
    transcript = Path(transcript_value) if isinstance(transcript_value, str) else None

    state = load_state(path)

    start: str | None = None
    tokens: int | None = None
    if transcript is not None and transcript.is_file():
        if state.reference_branch is None:
            start = first_branch(transcript)
        tokens = last_context_tokens(transcript)
    current = (
        current_branch(Path(cwd), timeout=3) if isinstance(cwd, str) and cwd else None
    )

    context_finding = check_context(state, tokens, read_threshold(environ))
    findings = [
        finding
        for finding in (check_branch(state, start, current), context_finding)
        if finding is not None
    ]
    write_state(path, asdict(state))
    if findings:
        output = build_output(findings, context_crossed=context_finding is not None)
        json.dump(output, stdout, ensure_ascii=False)


def default_state_dir() -> Path:
    """Dossier d'état, hors du dépôt, propre à l'utilisateur (module commun :
    jamais le dossier temporaire, partagé entre comptes)."""
    return user_state_dir("projet-conversation-guard")  # <à adapter : nom du projet>


def main() -> int:
    """Point d'entrée du hook : ne bloque jamais, quoi qu'il arrive."""
    use_utf8_streams()
    try:
        run(sys.stdin, sys.stdout, default_state_dir(), os.environ)
    except Exception:  # noqa: BLE001
        # Un avertissement manqué vaut mieux qu'un message bloqué ou une erreur
        # affichée à chaque message : toute erreur rend le hook muet (règle ruff
        # BLE001, « exception trop large », levée ici pour cette raison).
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
