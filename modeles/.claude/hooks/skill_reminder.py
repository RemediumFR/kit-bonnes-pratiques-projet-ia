"""Rappel du skill attendu quand Claude modifie certains fichiers (hook
PostToolUse de Claude Code).

Un audit des jetons du projet d'origine (méthode :
`docs/consommation-ia/modele-audit.md`) a mesuré qu'environ une conversation sur
trois modifiait un modèle, des tests ou du code backend sans avoir ouvert le
skill prévu pour cela (`CLAUDE.md`, « Procédures ») :
`modeliser-les-donnees` 11 fois sur 16, `ecrire-des-tests` 21 sur 30,
`preparer-une-modification` 21 sur 30. `CLAUDE.md` demande alors un contrôle
automatique plutôt qu'une phrase de plus. Ce script en est un, qui rappelle sans
jamais bloquer :

- modèle ou migration de `backend/` : `modeliser-les-donnees` ;
- fichier Python d'un dossier `tests/` de `backend/` : `ecrire-des-tests` ;
- autre fichier Python de `backend/` : `preparer-une-modification`.

Les règles reprennent celles de la mesure (`measure_reads.py`, skill
`archiver-les-conversations`), en plus strict : seuls les fichiers Python
comptent, et un modèle ou une migration ne rappelle que `modeliser-les-donnees`,
quand la mesure y attend aussi `preparer-une-modification`. La mesure refaite
après coup, avec le même script, reste comparable à l'audit ; elle ne compte
pas exactement ce que le hook rappelle (écart vu au passage de /simplify).
Un rappel par skill et par conversation, et aucun si le skill a déjà
été ouvert dans la conversation (outil Skill, ou lecture de son `SKILL.md`) : le
script note pour cela les ouvertures de skill qu'il voit passer. Toute lecture
d'un `SKILL.md` compte, même celle faite pour le modifier : le hook ne sait pas
encore si le fichier sera modifié, quand la mesure, qui voit toute la
conversation, écarte ces lectures. Écart voulu : au pire un rappel manqué, jamais
un rappel de trop. Un sous-agent a sa propre conversation : il a ses propres
rappels.

Claude Code le lance après chaque appel des outils d'édition, de l'outil Skill
et de la lecture d'un `SKILL.md` (réglage commun dans `.claude/settings.json`),
et lui passe en JSON l'identifiant de la session, celui du sous-agent éventuel,
le dossier de travail, le nom de l'outil et son entrée. Le script ne lit que le
chemin du fichier et le nom du skill, jamais le contenu écrit ni le fichier de
conversation. Il n'envoie rien à l'extérieur. Il garde, dans un dossier propre à
l'utilisateur (`~/.cache/projet-skill-reminder/`), un petit fichier d'état
par conversation.

Ne jamais bloquer : l'outil a déjà tourné quand un hook PostToolUse est lancé,
et le script sort toujours avec 0 ; toute erreur le rend muet. La commande de
`.claude/settings.json` finit par `|| exit 1` si uv ou Python 3.12 manquent
(erreur affichée, rien de bloqué), comme pour les autres hooks. Décision :
`docs/outils.md`, « Rappel du skill attendu ».
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any, TextIO

# Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
# chemin d'import : il est ajouté ici, pour trouver le module commun aux hooks,
# versionné avec ce script (aucune variable d'environnement n'est lue).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Import placé après l'ajout du dossier au chemin : seule façon de trouver le
# module voisin sous `python -I` (ruff l'accepte après `sys.path.insert`).
from hook_support import (
    SESSION_ID,
    control_enabled,
    kit_name,
    load_kit_settings,
    prompt_output,
    read_state,
    repository_root,
    safe_name,
    state_path,
    use_utf8_streams,
    user_state_dir,
    write_state,
)

EDIT_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})
SKILL_TOOL = "Skill"
READ_TOOL = "Read"

# Dossiers de code Python où s'appliquent les règles (valeur du kit). Un dépôt
# donne les siens dans `projet.dossiers_code` de `.claude/kit.toml`, lu à chaque
# appel (`code_folders`) ; un dossier peut être un chemin (« services/api »).
CODE_FOLDERS = frozenset({"backend"})

# Nom d'un skill du dépôt, tel que l'écrit l'outil Skill ou le dossier du skill.
SKILL_NAME = re.compile(r"[a-z0-9-]{1,64}")
# Au-delà, l'état relu est jugé trafiqué et oublié.
MAX_STATE_SKILLS = 100

PROCEDURES = "CLAUDE.md, « Procédures »"


@dataclass(frozen=True)
class Expectation:
    """Le skill attendu pour un fichier modifié, et pourquoi."""

    skill: str
    reason: str


@dataclass
class State:
    """Ce que le script retient d'une conversation entre deux appels."""

    # Skills ouverts dans la conversation, et skills déjà rappelés.
    opened: set[str] = field(default_factory=set)
    reminded: set[str] = field(default_factory=set)


def code_folders() -> tuple[tuple[str, ...], ...]:
    """Dossiers du code, découpés en parties et en minuscules : ceux de
    kit.toml s'il est valide, sinon `CODE_FOLDERS`."""
    settings = load_kit_settings()
    names = (
        settings.code_folders
        if settings.found and not settings.errors
        else CODE_FOLDERS
    )
    return tuple(
        tuple(part.lower() for part in PurePosixPath(name.replace("\\", "/")).parts)
        for name in sorted(names)
    )


def code_folder_match(path: PurePath) -> tuple[int, int] | None:
    """Place et nombre de parties du premier dossier du code (`code_folders`)
    dans le chemin d'un fichier Python (casse ignorée) ; None si ce n'est pas
    un tel fichier."""
    if path.suffix.lower() != ".py":
        return None
    folders = [part.lower() for part in path.parts[:-1]]
    candidates = code_folders()
    for position in range(len(folders)):
        for parts in candidates:
            if tuple(folders[position : position + len(parts)]) == parts:
                return position, len(parts)
    return None


def code_folder_position(path: PurePath) -> int | None:
    """Place, dans le chemin, du premier dossier du code d'un fichier Python
    (casse ignorée) ; None si ce n'est pas un tel fichier.

    Seule définition de « fichier Python sous un dossier du code » : sur le
    chemin complet, elle évite de lancer Git pour rien ; sur le chemin relatif
    au dépôt, le dossier doit être à la racine (position 0).
    """
    match = code_folder_match(path)
    return None if match is None else match[0]


def expected_skill(relative: PurePath) -> Expectation | None:
    """Skill attendu pour un fichier, d'après son chemin relatif à la racine du
    dépôt (casse ignorée). None : aucun rappel."""
    match = code_folder_match(relative)
    if match is None or match[0] != 0:
        return None
    parts = [part.lower() for part in relative.parts]
    folders, name = parts[match[1] : -1], parts[-1]
    if "tests" in folders:
        return Expectation("ecrire-des-tests", "un test pytest")
    if "migrations" in folders:
        return Expectation("modeliser-les-donnees", "une migration")
    if name == "models.py" or "models" in folders:
        return Expectation("modeliser-les-donnees", "un modèle Django")
    return Expectation("preparer-une-modification", "du code backend")


def relative_to_repository(file_path: str, root: Path) -> PurePath | None:
    """Chemin du fichier relatif au dépôt ; None s'il est hors du dépôt.

    Chemins du système du poste : sous Windows, la casse ne compte pas et les
    deux séparateurs sont admis. Claude Code donne un chemin absolu ; un chemin
    relatif ou qui remonte (`..`) est écarté plutôt que deviné.
    """
    path = Path(file_path)
    if not path.is_absolute() or ".." in path.parts:
        return None
    try:
        return path.relative_to(root)
    except ValueError:
        return None


def opened_skill(tool_name: str, tool_input: dict[str, Any]) -> str | None:
    """Skill du dépôt ouvert par cet appel d'outil, sinon None."""
    if tool_name == SKILL_TOOL:
        name = tool_input.get("skill")
    elif tool_name == READ_TOOL:
        path = PureWindowsPath(str(tool_input.get("file_path", "")))
        parts = [part.lower() for part in path.parts]
        # …/.claude/skills/<nom>/SKILL.md, quelle que soit la copie de travail.
        if len(parts) < 4 or parts[-4:-2] != [".claude", "skills"]:
            return None
        if parts[-1] != "skill.md":
            return None
        name = path.parts[-2]
    else:
        return None
    return name if isinstance(name, str) and SKILL_NAME.fullmatch(name) else None


def load_state(path: Path) -> State:
    """État retenu pour la conversation ; un état illisible repart de zéro."""
    raw = read_state(path)
    if raw is None:
        return State()
    return State(
        opened=_skills(raw.get("opened")), reminded=_skills(raw.get("reminded"))
    )


def _skills(value: object) -> set[str]:
    """Liste de skills relue dans l'état ; une valeur invalide est oubliée."""
    if not isinstance(value, list) or len(value) > MAX_STATE_SKILLS:
        return set()
    return {
        item for item in value if isinstance(item, str) and SKILL_NAME.fullmatch(item)
    }


def conversation_key(payload: dict[str, Any]) -> str | None:
    """Clé de la conversation : la session, et le sous-agent s'il y en a un."""
    session = payload.get("session_id")
    agent = payload.get("agent_id")
    if not isinstance(session, str):
        return None
    if isinstance(agent, str) and agent:
        if not SESSION_ID.fullmatch(agent):
            return None
        return f"{session}-{agent}"
    return session


def build_output(relative: PurePath, expectation: Expectation) -> dict[str, Any]:
    """Message pour l'humain (systemMessage) et consigne pour Claude."""
    shown = safe_name(relative.as_posix())
    skill = expectation.skill
    human = (
        f"Rappel : {shown} est {expectation.reason} ; skill attendu : {skill} "
        f"({PROCEDURES})."
    )
    model = (
        f"Rappel automatique du hook skill_reminder : tu modifies {shown}, "
        f"{expectation.reason}. Le skill attendu est `{skill}` ({PROCEDURES}). "
        "S'il n'est pas déjà suivi dans cette conversation, ouvre-le avec l'outil "
        "Skill avant de continuer, et applique-le à ce qui est déjà modifié. Ce "
        "rappel ne bloque rien et ne reviendra pas pour ce skill."
    )
    return prompt_output(human, model, "PostToolUse")


def run(stdin: TextIO, stdout: TextIO, state_dir: Path) -> None:
    """Lit l'entrée du hook, met l'état à jour, écrit le rappel éventuel."""
    if not control_enabled("rappel_skill"):
        return  # coupé par le dépôt (kit.toml) : le hook se tait
    payload = json.load(stdin)
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "PostToolUse":
        return
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_name, str) or not isinstance(tool_input, dict):
        return
    path = state_path(state_dir, conversation_key(payload))
    if path is None:
        return

    skill = opened_skill(tool_name, tool_input)
    if skill is not None:
        state = load_state(path)
        if skill not in state.opened:
            state.opened.add(skill)
            _save(path, state)
        return
    if tool_name not in EDIT_TOOLS:
        return

    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    cwd = payload.get("cwd")
    if not isinstance(file_path, str) or not isinstance(cwd, str) or not cwd:
        return
    # Git n'est lancé que pour un fichier qui peut relever d'une règle : la
    # plupart des modifications s'arrêtent ici, sans processus de plus.
    if code_folder_position(PureWindowsPath(file_path)) is None:
        return
    root = repository_root(Path(cwd))
    relative = relative_to_repository(file_path, root) if root else None
    expectation = expected_skill(relative) if relative else None
    if relative is None or expectation is None:
        return
    state = load_state(path)
    if expectation.skill in state.opened | state.reminded:
        return
    state.reminded.add(expectation.skill)
    _save(path, state)
    json.dump(build_output(relative, expectation), stdout, ensure_ascii=False)


def _save(path: Path, state: State) -> None:
    write_state(
        path, {"opened": sorted(state.opened), "reminded": sorted(state.reminded)}
    )


def default_state_dir() -> Path:
    """Dossier d'état, hors du dépôt, propre à l'utilisateur (module commun :
    jamais le dossier temporaire, partagé entre comptes)."""
    return user_state_dir(kit_name("projet-skill-reminder"))


def main() -> int:
    """Point d'entrée du hook : ne bloque jamais, quoi qu'il arrive."""
    use_utf8_streams()
    try:
        run(sys.stdin, sys.stdout, default_state_dir())
    except Exception:  # noqa: BLE001
        # Un rappel manqué vaut mieux qu'une erreur affichée à chaque
        # modification : toute erreur rend le hook muet (règle ruff BLE001,
        # « exception trop large », levée ici pour cette raison).
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
