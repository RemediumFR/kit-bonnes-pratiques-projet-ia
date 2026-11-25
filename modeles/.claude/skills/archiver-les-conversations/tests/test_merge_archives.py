"""Tests du pilote de fusion des archives (merge_archives.py) : la règle « la
version la plus complète », puis l'essai réel d'une pile dans un dépôt Git
fictif, où une PR du milieu archive après celle du dessus et où celle du dessus
l'intègre par une fusion, sans conflit ni doublon. Enfin le contrôle avant
d'écrire des archives ou des comptages (check_archive_target), venu de
test_stack_check.py avec lui (relecture structurelle) :
la branche déclare le pilote et le poste l'a réglé, sans rien demander à
GitHub."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import count_tokens as ct
import export_conversations as ec
import merge_archives as ma
import pytest
import stack_check as sc
from conftest import MEMBER, FakeGitHub, commit_file, git, pull, write_jsonl
from faker import Faker
from usage_files import USAGE_COLUMNS, read_usage, tokens_of, write_rows

ARCHIVES = Path("docs") / "archives" / "conversations"
TOKENS = Path("docs") / "consommation-ia"
SCRIPT = Path(ma.__file__).resolve()


def fictional_name() -> str:
    """Un nom fictif (Faker, fr_FR), toujours le même d'un lancement à l'autre."""
    fake = Faker("fr_FR")
    fake.seed_instance(140)
    return str(fake.name())


def archive(last: str, body: str) -> str:
    """Une archive fictive au format de l'export : en-tête, puis un message."""
    return (
        f"# Titre\n\n- Du 2026-11-20 09:00 UTC au {last}\n\n"
        f"## Camille — {last}\n\n{body}\n"
    )


def usage_row(session: str, tokens: int, branch: str = "feat/x") -> dict[str, str]:
    """Une ligne de comptage fictive, avec `tokens` jetons d'entrée."""
    row = dict.fromkeys(USAGE_COLUMNS, "0")
    row.update(
        session=session,
        branche=branch,
        jour="2026-11-20",
        modele="modele-a",
        vitesse="standard",
        requetes="1",
        jetons_entree=str(tokens),
    )
    return row


# --- La règle ---


def test_the_later_conversation_wins_whichever_side_it_is_on() -> None:
    older = archive("2026-11-21 10:00 UTC", "début")
    newer = archive("2026-11-22 08:00 UTC", "début")

    assert ma.merge_conversation(older, newer) == newer
    assert ma.merge_conversation(newer, older) == newer


def test_at_the_same_time_the_masks_decide_before_the_length() -> None:
    """Règle d'une revue de sécurité et de la relecture de ses corrections : à
    dernière date égale, avec autant de mots
    masqués des deux côtés, la plus longue, puis la branche en cours ; si
    l'une en compte plus, même plus courte, le conflit est laissé à Git."""
    stamp = "2026-11-22 08:00 UTC"
    short = archive(stamp, "début")
    long = archive(stamp, "début et suite")
    other = archive(stamp, "autre!")
    masked = archive(stamp, "[retiré]")

    assert ma.merge_conversation(short, short) == short
    assert ma.merge_conversation(short, long) == long
    assert ma.merge_conversation(long, short) == long
    assert ma.merge_conversation(short, other) == short
    for ours, theirs in ((masked, long), (long, masked)):
        with pytest.raises(ma.UndecidedMerge):
            ma.merge_conversation(ours, theirs)


def test_a_conversation_renamed_between_two_exports_merges_without_conflict() -> None:
    """Relecture des corrections d'une revue de sécurité : une
    conversation finie, renommée « PR #N : … » entre deux publications, a deux
    versions de même dernière date qui ne diffèrent que par le titre. Rien n'y
    est masqué d'un côté seulement : la plus longue l'emporte, sans conflit."""
    stamp = "2026-11-22 08:00 UTC"
    before = archive(stamp, "Lancé depuis la conversation « Revues ».")
    after = before.replace("« Revues »", "« PR #42 : revues »")

    assert ma.merge_conversation(before, after) == after
    assert ma.merge_conversation(after, before) == after


def test_two_different_versions_at_the_same_time_leave_the_conflict_to_git(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Un nom masqué d'un seul côté (relevé par une revue de sécurité) : même
    dernière date, textes différents. Départager à la
    longueur garderait la version non masquée, plus longue que « [retiré] » ;
    le conflit est laissé à Git, et la relance de l'export le règle avec la
    liste de mots à jour. Dans les deux sens de la fusion."""
    stamp = "2026-11-22 08:00 UTC"
    masked = archive(stamp, "Le dossier de [retiré].")
    clear = archive(stamp, f"Le dossier de {fictional_name()}.")
    for ours_text, theirs_text in ((masked, clear), (clear, masked)):
        ours, theirs = tmp_path / "ours.md", tmp_path / "theirs.md"
        ours.write_bytes(ours_text.encode("utf-8"))
        theirs.write_bytes(theirs_text.encode("utf-8"))

        code = ma.main([str(tmp_path / "base"), str(ours), str(theirs), "c/x.md"])

        assert code == 1
        assert ours.read_text(encoding="utf-8") == ours_text
    error = capsys.readouterr().err
    assert "relancer l'export" in error
    assert fictional_name() not in error


def test_the_driver_reads_the_dates_the_export_writes() -> None:
    """Le pilote recopie le format des horodatages de l'export : s'il changeait
    d'un seul côté, le pilote ne verrait plus aucune date et laisserait chaque
    version différente en conflit (simplification relevée en relecture)."""
    written = ec.format_timestamp("2026-11-22T08:05:41.123Z")

    assert ma.TIMESTAMP.fullmatch(written)
    assert ma.last_timestamp(f"au {written}") == written


def test_the_merge_writes_no_new_text() -> None:
    """Aucun mélange des deux versions : le résultat est l'une d'elles, mot pour
    mot (donc aucune donnée qui n'était déjà dans une archive vérifiée)."""
    ours = archive("2026-11-21 10:00 UTC", "contenu A")
    theirs = archive("2026-11-22 10:00 UTC", "contenu B")

    assert ma.merge_conversation(ours, theirs) in {ours, theirs}


def test_counts_keep_each_conversation_from_the_side_with_more_tokens(
    tmp_path: Path,
) -> None:
    ours, theirs = tmp_path / "ours.csv", tmp_path / "theirs.csv"
    write_rows(ours, [usage_row("s-commune", 100), usage_row("s-ici", 7)])
    write_rows(theirs, [usage_row("s-commune", 250), usage_row("s-la-bas", 9)])

    assert ma.main([str(tmp_path / "base"), str(ours), str(theirs), "x.csv"]) == 0

    rows = read_usage(ours)
    by_session = {row["session"]: row for row in rows}
    assert sorted(by_session) == ["s-commune", "s-ici", "s-la-bas"]
    assert by_session["s-commune"]["jetons_entree"] == "250"
    assert len(rows) == 3  # aucune conversation comptée deux fois


def test_an_unreadable_count_leaves_the_conflict_to_git(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ours, theirs = tmp_path / "ours.csv", tmp_path / "theirs.csv"
    write_rows(ours, [usage_row("s", 1)])
    theirs.write_text("<<<<<<< pas un comptage\n", encoding="utf-8")
    before = ours.read_bytes()

    assert ma.main([str(tmp_path / "base"), str(ours), str(theirs), "x.csv"]) == 1
    assert ours.read_bytes() == before
    assert "relancer l'export ou le comptage" in capsys.readouterr().err


def test_an_unexpected_file_type_leaves_the_conflict_to_git(tmp_path: Path) -> None:
    ours, theirs = tmp_path / "a", tmp_path / "b"
    ours.write_text("a", encoding="utf-8")
    theirs.write_text("b", encoding="utf-8")

    assert ma.main([str(tmp_path / "o"), str(ours), str(theirs), "x.txt"]) == 1
    assert ma.main([str(ours)]) == 1


def test_the_setup_commands_name_the_declared_driver() -> None:
    attributes = (SCRIPT.parents[3] / ".gitattributes").read_text(encoding="utf-8")
    assert f"docs/archives/conversations/*.md merge={ma.DRIVER_NAME}" in attributes
    assert f"docs/consommation-ia/*.csv merge={ma.DRIVER_NAME}" in attributes
    assert "docs/consommation-ia/tarifs.csv merge=text" in attributes
    assert ma.DRIVER_COMMAND in ma.SETUP_COMMANDS[1]
    assert ".claude/skills/archiver-les-conversations/merge_archives.py" in (
        ma.DRIVER_COMMAND
    )


def test_the_driver_never_downloads_python_like_the_hooks() -> None:
    """Relevé par une revue de sécurité : Git lance le pilote à
    chaque fusion, depuis n'importe quel terminal. Sans `UV_PYTHON_DOWNLOADS=
    never`, uv téléchargerait Python 3.12 sur un poste qui ne l'a pas, alors que
    les hooks l'interdisent tous (docs/outils.md : aucun accès au réseau)."""
    settings = json.loads(
        (SCRIPT.parents[2] / "settings.json").read_text(encoding="utf-8")
    )
    hooks = [
        hook["command"]
        for groups in settings["hooks"].values()
        for group in groups
        for hook in group["hooks"]
    ]
    prefix = "UV_PYTHON_DOWNLOADS=never uv run --no-project --python 3.12 python -I "

    assert hooks
    assert all(command.startswith(prefix) for command in hooks)
    assert ma.DRIVER_COMMAND.startswith(prefix)


# --- Essai réel : une pile, une fusion ---


def make_stack(tmp_path: Path, *, configured: bool = True) -> Path:
    """Dépôt fictif : `milieu` (une PR du milieu de la pile) et `dessus`, posée
    sur elle. Le pilote est déclaré, et réglé avec ce Python (le test ne
    dépend pas de `uv`)."""
    repo = tmp_path / "Depot"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "milieu")
    commit_file(
        repo,
        Path(".gitattributes"),
        f"docs/archives/conversations/*.md merge={ma.DRIVER_NAME}\n"
        f"docs/consommation-ia/*.csv merge={ma.DRIVER_NAME}\n",
    )
    commit_file(repo, ARCHIVES / "x.md", archive("2026-11-20 10:00 UTC", "début"))
    if configured:
        command = f'"{Path(sys.executable).as_posix()}" -I "{SCRIPT.as_posix()}"'
        git(
            repo,
            "config",
            f"merge.{ma.DRIVER_NAME}.driver",
            f"{command} %O %A %B %P",
        )
    git(repo, "switch", "--quiet", "-c", "dessus")
    return repo


def write_and_commit(repo: Path, files: dict[Path, str], message: str) -> None:
    for relative, content in files.items():
        (repo / relative).parent.mkdir(parents=True, exist_ok=True)
        (repo / relative).write_text(content, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", message)


def counts(rows: list[dict[str, str]]) -> str:
    """Contenu d'un fichier de comptage, tel que write_rows l'écrit."""
    lines = [",".join(USAGE_COLUMNS)]
    lines += [",".join(row[column] for column in USAGE_COLUMNS) for row in rows]
    return "\n".join(lines) + "\n"


@pytest.mark.parametrize("newer", ["milieu", "dessus"])
def test_an_archive_in_the_middle_merges_upward_without_conflict(
    tmp_path: Path, isolated_git: None, newer: str
) -> None:
    """La PR du dessus archive, puis celle du milieu (ou l'inverse) ; la fusion
    du milieu dans le dessus garde, pour chaque fichier, la plus complète."""
    repo = make_stack(tmp_path)
    older = "dessus" if newer == "milieu" else "milieu"
    versions = {
        older: archive("2026-11-21 10:00 UTC", "début, suite"),
        newer: archive("2026-11-22 10:00 UTC", "début, suite, fin"),
    }
    tokens = {older: 100, newer: 300}
    for branch in ("dessus", "milieu"):
        git(repo, "switch", "--quiet", branch)
        write_and_commit(
            repo,
            {
                ARCHIVES / "x.md": versions[branch],
                ARCHIVES / f"seulement-{branch}.md": f"{branch}\n",
                TOKENS / "camille.csv": counts(
                    [usage_row("commune", tokens[branch]), usage_row(branch, 5)]
                ),
            },
            f"docs: archive sur {branch}",
        )

    git(repo, "switch", "--quiet", "dessus")
    git(repo, "merge", "--no-edit", "milieu")

    assert git(repo, "status", "--porcelain") == ""
    assert (repo / ARCHIVES / "x.md").read_text(encoding="utf-8") == versions[newer]
    names = sorted(p.name for p in (repo / ARCHIVES).iterdir())
    assert names == ["seulement-dessus.md", "seulement-milieu.md", "x.md"]
    rows = read_usage(repo / TOKENS / "camille.csv")
    assert sorted(row["session"] for row in rows) == ["commune", "dessus", "milieu"]
    assert tokens_of(r for r in rows if r["session"] == "commune") == tokens[newer]


def test_without_the_setting_git_still_reports_a_conflict(
    tmp_path: Path, isolated_git: None
) -> None:
    """Raison du refus de l'export sur un poste qui n'a pas réglé le pilote."""
    repo = make_stack(tmp_path, configured=False)
    write_and_commit(
        repo, {ARCHIVES / "x.md": archive("2026-11-21 10:00 UTC", "a")}, "dessus"
    )
    git(repo, "switch", "--quiet", "milieu")
    write_and_commit(
        repo, {ARCHIVES / "x.md": archive("2026-11-22 10:00 UTC", "b")}, "milieu"
    )
    git(repo, "switch", "--quiet", "dessus")

    with pytest.raises(subprocess.CalledProcessError):
        git(repo, "merge", "--no-edit", "milieu")
    assert "x.md" in git(repo, "diff", "--name-only", "--diff-filter=U")


@pytest.mark.parametrize("masked_on", ["milieu", "dessus"])
def test_a_name_masked_on_one_side_only_is_a_conflict_not_a_choice(
    tmp_path: Path, isolated_git: None, masked_on: str
) -> None:
    """Le scénario d'une revue de sécurité : un nom ajouté à la
    liste de mots, l'export relancé sur une seule branche ; la conversation est
    finie, la dernière date est la même des deux côtés. La fusion s'arrête sur
    un conflit au lieu de garder en silence la version non masquée."""
    repo = make_stack(tmp_path)
    stamp = "2026-11-21 10:00 UTC"
    versions = {
        branch: archive(
            stamp,
            "Le dossier de "
            + ("[retiré]" if branch == masked_on else fictional_name())
            + ".",
        )
        for branch in ("dessus", "milieu")
    }
    for branch in ("dessus", "milieu"):
        git(repo, "switch", "--quiet", branch)
        write_and_commit(repo, {ARCHIVES / "x.md": versions[branch]}, branch)
    git(repo, "switch", "--quiet", "dessus")

    with pytest.raises(subprocess.CalledProcessError):
        git(repo, "merge", "--no-edit", "milieu")
    assert "x.md" in git(repo, "diff", "--name-only", "--diff-filter=U")


def test_a_subagent_of_a_renamed_conversation_merges_without_conflict(
    tmp_path: Path, isolated_git: None
) -> None:
    """Relecture des corrections d'une revue de sécurité :
    chaque publication exporte toutes les conversations du poste, et l'en-tête
    d'un sous-agent reprend le titre de sa conversation. Renommée « PR #N : … »
    entre deux publications, elle laissait un conflit sur chaque sous-agent,
    fini depuis longtemps (même dernière date), à chaque fusion de la pile."""
    repo = make_stack(tmp_path)
    stamp = "2026-11-21 10:00 UTC"
    before = archive(stamp, "Lancé depuis la conversation « Revues ».")
    versions = {
        "milieu": before,
        "dessus": before.replace("« Revues »", "« PR #42 : revues »"),
    }
    subagent = ARCHIVES / "x_sous-agent-a1b2c3.md"
    for branch in ("dessus", "milieu"):
        git(repo, "switch", "--quiet", branch)
        write_and_commit(repo, {subagent: versions[branch]}, branch)
    git(repo, "switch", "--quiet", "dessus")

    git(repo, "merge", "--no-edit", "milieu")

    assert git(repo, "status", "--porcelain") == ""
    assert (repo / subagent).read_text(encoding="utf-8") == versions["dessus"]


def jsonl_conversation(path: Path, title: str, messages: int) -> Path:
    """Conversation fictive de `messages` échanges, un par minute."""
    entries: list[dict[str, object]] = [{"type": "custom-title", "customTitle": title}]
    entries += [
        {
            "type": "user" if i % 2 == 0 else "assistant",
            "timestamp": f"2026-11-22T10:{i:02d}:00.000Z",
            "message": {
                "content": f"question {i}"
                if i % 2 == 0
                else [{"type": "text", "text": f"réponse {i}"}]
            },
        }
        for i in range(messages)
    ]
    return write_jsonl(path, entries)


def test_a_renamed_conversation_archived_on_two_branches_gives_one_file(
    tmp_path: Path, isolated_git: None
) -> None:
    """Le scénario du pilote : la PR du dessus archive une conversation ;
    elle est renommée (« PR #N : … ») et continue ; la PR du milieu l'archive à
    son tour. Après la fusion : un seul fichier, à jour."""
    repo = make_stack(tmp_path)
    source = tmp_path / "conversations"
    source.mkdir()
    raw = source / "cafe0123-0000-4000-8000-000000000000.jsonl"

    jsonl_conversation(raw, "Sans titre", 4)
    conversation = ec.read_conversation(raw, MEMBER)
    assert conversation is not None
    first = ec.export(conversation, MEMBER, repo / ARCHIVES)
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", "docs: archive sur dessus")

    jsonl_conversation(raw, "PR #42 : archivage", 9)
    git(repo, "switch", "--quiet", "milieu")
    conversation = ec.read_conversation(raw, MEMBER)
    assert conversation is not None
    second = ec.export(conversation, MEMBER, repo / ARCHIVES)
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", "docs: archive sur milieu")

    assert [p.name for p in first] == [p.name for p in second]
    git(repo, "switch", "--quiet", "dessus")
    git(repo, "merge", "--no-edit", "milieu")
    assert git(repo, "status", "--porcelain") == ""
    files = sorted(p.name for p in (repo / ARCHIVES).iterdir())
    assert files == ["2026-11-22_cafe0123.md", "x.md"]
    text = (repo / ARCHIVES / "2026-11-22_cafe0123.md").read_text(encoding="utf-8")
    assert "# PR #42 : archivage" in text
    assert "question 8" in text


def test_counts_merge_has_no_duplicate_line(tmp_path: Path) -> None:
    """Contrôle du format écrit par la fusion : relisible, sans ligne en double."""
    ours, theirs = tmp_path / "o.csv", tmp_path / "t.csv"
    rows = [usage_row("s", 3, branch) for branch in ("a", "b")]
    write_rows(ours, rows)
    write_rows(theirs, rows)

    assert ma.main(["base", str(ours), str(theirs), "docs/x.csv"]) == 0
    assert len(read_usage(ours)) == 2
    assert json.dumps(read_usage(ours)) == json.dumps(rows)


DECLARATION = (
    f"docs/archives/conversations/*.md merge={ma.DRIVER_NAME}\n"
    f"docs/consommation-ia/*.csv merge={ma.DRIVER_NAME}\n"
    "docs/consommation-ia/tarifs.csv merge=text\n"
)


def make_repo(tmp_path: Path, *, declared: bool, configured: str | None) -> Path:
    """Dépôt fictif avec une archive ; la branche déclare le pilote ou non, et
    le dépôt l'a réglé avec la commande `configured` (aucun réglage si None)."""
    repo = tmp_path / "Depot"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "base")
    commit_file(repo, ARCHIVES / "ancienne.md", "Ancienne conversation.\n")
    if declared:
        commit_file(repo, Path(".gitattributes"), DECLARATION)
    if configured is not None:
        git(repo, "config", f"merge.{ma.DRIVER_NAME}.driver", configured)
    return repo


@pytest.fixture
def ready(tmp_path: Path, isolated_git: None) -> Path:
    """Branche qui déclare le pilote, sur un poste qui l'a réglé."""
    return make_repo(tmp_path, declared=True, configured=ma.DRIVER_COMMAND)


# --- Le contrôle avant écriture ---


def test_outside_git_writing_is_allowed(tmp_path: Path, isolated_git: None) -> None:
    """Hors d'un dépôt, rien ne sera fusionné : rien à craindre."""
    ma.check_archive_target(tmp_path / "pas-un-depot")


def test_declared_and_configured_driver_allows_writing_without_github(
    ready: Path, fake_gh: FakeGitHub
) -> None:
    """Le contrôle ne demande plus rien à GitHub : les PR ouvertes, même
    nombreuses et avec des archives, ne changent rien."""
    fake_gh.open_pulls([pull(n, f"b{n}", "a" * 40) for n in range(1, 80)])

    ma.check_archive_target(ready / ARCHIVES)

    assert fake_gh.calls() == []


def test_the_check_costs_the_same_number_of_git_calls_whatever_the_pulls(
    ready: Path, fake_gh: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    original = sc.run_command

    def counted(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return original(command, cwd)

    monkeypatch.setattr(sc, "run_command", counted)
    for count in (2, 60):
        fake_gh.open_pulls([pull(n, f"b{n}", "a" * 40) for n in range(count)])
        calls.clear()
        ma.check_archive_target(ready / ARCHIVES)
        assert len(calls) == 3, calls
        assert all(Path(command[0]).stem.lower() == "git" for command in calls)


def test_a_branch_older_than_the_driver_is_refused(
    tmp_path: Path, isolated_git: None
) -> None:
    repo = make_repo(tmp_path, declared=False, configured=ma.DRIVER_COMMAND)

    with pytest.raises(sc.StackCheckError) as refused:
        ma.check_archive_target(repo / ARCHIVES)

    message = str(refused.value)
    assert "ne déclare pas le pilote" in message
    assert "branche qui le déclare" in message
    assert message.endswith("Rien n'a été écrit.")


@pytest.mark.parametrize(
    ("configured", "state"),
    [(None, "n'est pas réglé"), ("cat %A", "est réglé autrement")],
)
def test_a_computer_without_the_driver_is_refused_with_the_commands(
    tmp_path: Path, isolated_git: None, configured: str | None, state: str
) -> None:
    repo = make_repo(tmp_path, declared=True, configured=configured)

    with pytest.raises(sc.StackCheckError) as refused:
        ma.check_archive_target(repo / ARCHIVES)

    message = str(refused.value)
    assert state in message
    for command in ma.SETUP_COMMANDS:
        assert command in message
    assert message.endswith("Rien n'a été écrit.")


def test_missing_git_refuses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "aucun-programme"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))

    with pytest.raises(sc.StackCheckError, match="Git est introuvable"):
        ma.check_archive_target(tmp_path)


def test_the_sample_paths_are_those_of_the_skill() -> None:
    """Les fichiers témoins sont bien dans les dossiers qu'écrit le skill."""
    assert ARCHIVES.as_posix() in ma.ARCHIVE_SAMPLES[0]
    assert TOKENS.as_posix() in ma.ARCHIVE_SAMPLES[1]


# --- Effet sur l'export et le comptage ---


def write_conversation(folder: Path) -> None:
    """Une conversation fictive avec une réponse comptable."""
    folder.mkdir(parents=True, exist_ok=True)
    entries = [
        {
            "type": "user",
            "timestamp": "2026-11-09T10:00:00.000Z",
            "message": {"content": "Bonjour"},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:01:00.000Z",
            "requestId": "req-1",
            "message": {
                "id": "msg-1",
                "model": "modele-a",
                "content": [{"type": "text", "text": "Bonjour."}],
                "usage": {"input_tokens": 10, "output_tokens": 5},
            },
        },
    ]
    (folder / "cafe0123-0000-4000-8000-000000000000.jsonl").write_text(
        "\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8"
    )


def write_rates(docs: Path) -> None:
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "tarifs.csv").write_text(
        "modele,vitesse,palier_au_dela_de,valable_depuis,prix_entree,"
        "prix_ecriture_cache_5min,prix_ecriture_cache_1h,prix_lecture_cache,"
        "prix_sortie,releve_le,source\n"
        "modele-a,standard,0,,4,5,8,0.20,20,2026-11-01,https://exemple.test\n",
        encoding="utf-8",
    )


def export_into(repo: Path, sources: Path) -> int:
    return ec.main(
        [
            "--member",
            "Camille",
            "--dest",
            str(repo / ARCHIVES),
            "--source",
            str(sources),
        ]
    )


def test_export_refused_writes_nothing(tmp_path: Path, isolated_git: None) -> None:
    repo = make_repo(tmp_path, declared=True, configured=None)
    sources = tmp_path / "conversations"
    write_conversation(sources)
    before = sorted(p.name for p in (repo / ARCHIVES).iterdir())

    assert export_into(repo, sources) == 1
    assert sorted(p.name for p in (repo / ARCHIVES).iterdir()) == before


def test_count_refused_writes_nothing(tmp_path: Path, isolated_git: None) -> None:
    repo = make_repo(tmp_path, declared=False, configured=ma.DRIVER_COMMAND)
    sources = tmp_path / "conversations"
    write_conversation(sources)
    write_rates(repo / TOKENS)

    code = ct.main(
        ["--member", "Camille", "--dir", str(repo / TOKENS), "--source", str(sources)]
    )

    assert code == 1
    assert not (repo / TOKENS / "camille.csv").exists()


def test_export_and_count_are_allowed_with_the_driver(
    ready: Path, fake_gh: FakeGitHub, tmp_path: Path
) -> None:
    """Même avec une autre PR ouverte qui porte des archives absentes d'ici :
    leur fusion se fera sans conflit."""
    fake_gh.open_pulls([pull(36, "archive-plus-haut", "a" * 40)])
    sources = tmp_path / "conversations"
    write_conversation(sources)
    write_rates(ready / TOKENS)

    assert export_into(ready, sources) == 0
    assert any("cafe0123" in p.name for p in (ready / ARCHIVES).iterdir())
    code = ct.main(
        ["--member", "Camille", "--dir", str(ready / TOKENS), "--source", str(sources)]
    )
    assert code == 0
    assert (ready / TOKENS / "camille.csv").exists()
