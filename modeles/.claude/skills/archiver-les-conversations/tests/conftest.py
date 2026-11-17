"""Rend le script du skill importable par les tests (il n'est pas un paquet), et
remplace GitHub par un faux outil `gh` pour chaque test.

Les scripts demandent à GitHub les PR ouvertes avant d'écrire (stack_check.py).
GitHub est un service extérieur : les tests le simulent (skill `ecrire-des-tests`)
par un faux programme `gh`, placé en tête du chemin de recherche des programmes.
Le code du skill tourne pour de vrai : seule la réponse de GitHub est fixée.
Par défaut, aucune PR ouverte ; un test en choisit d'autres avec `fake_gh`.

Aussi : les outils des tests qui créent un dépôt Git fictif (`git`,
`commit_file`, `isolated_git`) et la description d'une PR par `gh` (`pull`).
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Prénom fictif du membre dont on exporte les conversations.
MEMBER = "Camille"

# Liens signés fictifs : la signature donne un accès temporaire au fichier, elle
# ne doit jamais arriver dans le dépôt.
SIGNED_S3 = (
    "https://bucket-fictif.s3.amazonaws.com/fichier.pdf?X-Amz-Algorithm=AWS4-HMAC"
    "&X-Amz-Credential=FAUSSECLE&X-Amz-Signature=abc123"
)
SIGNED_GOOGLE = "https://storage.googleapis.com/seau/doc.txt?X-Goog-Credential=faux&X-Goog-Signature=def"
SIGNED_AZURE = "https://compte.blob.core.windows.net/c/doc.txt?sv=2024&sig=SIGNATURE"
PLAIN_LINK = "https://docs.djangoproject.com/fr/5.2/?q=signature"

# Le faux `gh` : il écrit la réponse choisie par le test et sort avec son code.
FAKE_GH_SCRIPT = """\
import os, sys
sys.stdout.write(open(os.environ["FAKE_GH_REPLY"], encoding="utf-8").read())
sys.stderr.write(os.environ.get("FAKE_GH_ERROR", ""))
sys.exit(int(os.environ.get("FAKE_GH_EXIT", "0")))
"""


@dataclass
class FakeGitHub:
    """Réponse du faux `gh` à `gh pr list`, modifiable par un test."""

    reply_file: Path
    monkeypatch: pytest.MonkeyPatch

    def open_pulls(self, pulls: list[dict[str, object]]) -> None:
        """PR ouvertes que GitHub renverra."""
        self.reply_file.write_text(json.dumps(pulls), encoding="utf-8")
        self.monkeypatch.setenv("FAKE_GH_EXIT", "0")

    def fail(self, message: str) -> None:
        """GitHub répond par une erreur (pas de réseau, pas connecté...)."""
        self.reply_file.write_text("", encoding="utf-8")
        self.monkeypatch.setenv("FAKE_GH_ERROR", message)
        self.monkeypatch.setenv("FAKE_GH_EXIT", "1")


@pytest.fixture(autouse=True)
def fake_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    """Faux `gh` en tête du chemin de recherche : aucune PR ouverte par défaut."""
    folder = tmp_path / "faux-gh"
    folder.mkdir()
    script = folder / "faux_gh.py"
    script.write_text(FAKE_GH_SCRIPT, encoding="utf-8")
    if os.name == "nt":
        (folder / "gh.bat").write_text(
            f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8"
        )
    else:
        launcher = folder / "gh"
        launcher.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8"
        )
        launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", str(folder) + os.pathsep + os.environ.get("PATH", ""))
    monkeypatch.setenv("FAKE_GH_REPLY", str(folder / "reponse.json"))
    github = FakeGitHub(folder / "reponse.json", monkeypatch)
    github.open_pulls([])
    return github


def git(repo: Path, *args: str) -> str:
    """Lance Git dans le dépôt de test et rend sa sortie."""
    executable = shutil.which("git")
    assert executable is not None, "Git est nécessaire à ces tests"
    # Arguments fixes écrits dans le test, sans shell : rien d'extérieur ne peut
    # modifier la commande (règle ruff S603 levée pour cette ligne).
    result = subprocess.run(  # noqa: S603
        [executable, "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def commit_file(repo: Path, relative: Path, content: str) -> str:
    """Écrit un fichier, le committe et rend l'identifiant du commit."""
    target = repo / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    git(repo, "add", str(relative))
    git(repo, "commit", "--quiet", "-m", f"ajoute {relative.name}")
    return git(repo, "rev-parse", "HEAD")


def pull(number: int, branch: str, head: str, base: str = "main") -> dict[str, object]:
    """Une PR ouverte, telle que `gh pr list --json` la décrit."""
    return {
        "number": number,
        "headRefName": branch,
        "baseRefName": base,
        "headRefOid": head,
    }


@pytest.fixture
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Git isolé du poste, pour les tests qui créent un dépôt fictif."""
    # Git ne lit ni la configuration du poste ni celle du membre, et ne remonte
    # pas au-dessus du dossier de test.
    empty_config = tmp_path / "gitconfig-vide"
    empty_config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for variable in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{variable}_NAME", "Camille")
        monkeypatch.setenv(f"{variable}_EMAIL", "camille@example.test")


@pytest.fixture
def empty_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dossier personnel vide pour chaque test : la liste de mots à masquer du
    poste (dans le dossier personnel) ne doit pas changer le résultat."""
    home = tmp_path / "maison-vide"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))


def write_jsonl(path: Path, entries: list[dict[str, object]]) -> Path:
    path.write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def conversation_file(tmp_path: Path) -> Path:
    ts = "2026-11-09T10:00:00.000Z"
    entries: list[dict[str, object]] = [
        {"type": "custom-title", "customTitle": "Réglage de l'équipe"},
        {
            "type": "user",
            "timestamp": ts,
            "message": {
                "content": "<system-reminder>RAPPEL INTERNE</system-reminder>"
                "Peux-tu vérifier la CI ?"
            },
        },
        {
            "type": "user",
            "isMeta": True,
            "timestamp": ts,
            "message": {"content": "META"},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:01:00.000Z",
            "message": {
                "content": [
                    {"type": "thinking", "thinking": "RAISONNEMENT INTERNE"},
                    {"type": "text", "text": "Je regarde."},
                    {
                        "type": "tool_use",
                        "name": "Bash",
                        "input": {"command": "git status", "description": "État"},
                    },
                    {
                        "type": "tool_use",
                        "name": "Write",
                        "input": {"file_path": "docs/a.md", "content": "CONTENU ÉCRIT"},
                    },
                ]
            },
        },
        {
            "type": "user",
            "timestamp": "2026-11-09T10:02:00.000Z",
            "message": {
                "content": [{"type": "tool_result", "content": "RÉSULTAT DE COMMANDE"}]
            },
        },
        {
            "type": "attachment",
            "timestamp": "2026-11-09T10:03:00.000Z",
            "attachment": {
                "type": "queued_command",
                "prompt": "Mets en pause",
                "origin": "{'kind': 'human'}",
            },
        },
        {
            "type": "user",
            "timestamp": "2026-11-09T10:04:00.000Z",
            "message": {
                "content": "<task-notification>FIN DE TÂCHE</task-notification>"
            },
        },
        {
            "type": "assistant",
            "isSidechain": True,
            "timestamp": "2026-11-09T10:05:00.000Z",
            "message": {"content": [{"type": "text", "text": "SOUS-AGENT"}]},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:06:00.000Z",
            "message": {"content": [{"type": "text", "text": "C'est en pause."}]},
        },
    ]
    return write_jsonl(tmp_path / "abcdef12-3456.jsonl", entries)
