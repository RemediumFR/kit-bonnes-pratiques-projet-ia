"""Tests du comptage des jetons : option `--no-merge-driver` et recopie des coûts
du dépôt d'accueil (count_tokens.py, à l'essai).

Fichier à part de test_count_tokens.py et de test_merge_archives.py, dont il
reprend les données fictives : les fichiers de tests existants ne changent pas
dans ce chantier.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import count_tokens as ct
import merge_archives as ma
import pytest
import usage_files
import usage_report
from conftest import FakeGitHub, any_pull, commit_file, git
from test_count_tokens import (
    BRANCH,
    MEMBER,
    MILLION,
    OTHER_BRANCH,
    RATES,
    SESSION,
    Home,
    Workspace,
    read_rows,
    response,
    usage,
    write_jsonl,
)
from test_merge_archives import TOKENS, make_repo, write_conversation, write_rates

ACCUEIL_SESSION = "33333333-cccc-4ccc-8ccc-333333333333"
OTHER_ACCUEIL_SESSION = "44444444-dddd-4ddd-8ddd-444444444444"


@pytest.fixture(autouse=True)
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Home:
    """Aucun test ne lit ni n'écrit dans le vrai dossier personnel."""
    path = tmp_path / "maison"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setenv("USERPROFILE", str(path))
    return Home(path)


@pytest.fixture(autouse=True)
def pull_requests(fake_gh: FakeGitHub) -> None:
    fake_gh.all_pulls([any_pull(1, BRANCH), any_pull(2, OTHER_BRANCH, "MERGED")])


@pytest.fixture
def ws(tmp_path: Path, home: Home) -> Workspace:
    """Le dossier des comptages, hors d'un dépôt Git, et une conversation du
    dépôt (4,00 $) dans le dossier de conversations du dépôt."""
    docs = tmp_path / "docs" / "consommation-ia"
    docs.mkdir(parents=True)
    (docs / "tarifs.csv").write_text(RATES, encoding="utf-8")
    write_jsonl(
        home.repository_folder / f"{SESSION}.jsonl",
        [response("msg-1", tokens=usage(input=MILLION))],
    )
    return Workspace(home.repository_folder, docs)


def accueil_file() -> Path:
    return ct.accueil_costs_file(Path(ct.__file__).resolve().parent)


def accueil_row(session: str, cost: str, branch: str = "feat/visee") -> dict[str, str]:
    """Une ligne chiffrée par l'accueil, au format du comptage du kit : jetons
    d'entrée au prix de 4 $ le million, en nombre tel que le coût soit juste."""
    row = dict.fromkeys(usage_files.USAGE_COLUMNS, "0")
    row.update(
        {
            "session": session,
            "branche": branch,
            "jour": "2026-11-20",
            "modele": "modele-a",
            "vitesse": "standard",
            "requetes": "3",
            "jetons_entree": str(int(Decimal(cost) * MILLION / 4)),
            "prix_entree": "4",
            "cout_usd": cost,
        }
    )
    return row


def write_accueil(rows: list[dict[str, str]], columns: list[str] | None = None) -> Path:
    path = accueil_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=columns or usage_files.USAGE_COLUMNS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


def full_count(ws: Workspace) -> int:
    return ct.main(["--member", MEMBER, "--dir", str(ws.docs)])


# --- Coûts de l'accueil --------------------------------------------------------------------


def test_accueil_file_is_named_after_the_repository_folder(home: Home) -> None:
    path = accueil_file()
    assert path.parent == home.path / ".claude" / "accueil-couts"
    assert path.name == f"{home.repository_folder.name.lower()}.csv"


def test_accueil_rows_are_added_under_accueil_with_the_right_total(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    write_accueil(
        [
            accueil_row(ACCUEIL_SESSION, "1.25"),
            accueil_row(ACCUEIL_SESSION, "0.25", branch="autre"),
            accueil_row(OTHER_ACCUEIL_SESSION, "0.50"),
        ]
    )
    assert full_count(ws) == 0
    out = capsys.readouterr().out
    assert "Coûts de l'accueil recopiés : 2 conversation(s), 2.00 $" in out
    assert "coût hypothétique 6.00 $" in out
    rows = read_rows(ws.member_file)
    branches = {(row["session"], row["branche"]) for row in rows}
    assert branches == {
        (SESSION, BRANCH),
        (ACCUEIL_SESSION, "(accueil)"),
        (OTHER_ACCUEIL_SESSION, "(accueil)"),
    }
    # La branche écrite par l'accueil n'entre jamais dans le dépôt.
    assert "feat/visee" not in ws.member_file.read_text(encoding="utf-8")
    assert sum(Decimal(row["cout_usd"]) for row in rows) == Decimal("6.00")


def test_counting_twice_with_accueil_costs_gives_the_same_file(ws: Workspace) -> None:
    write_accueil([accueil_row(ACCUEIL_SESSION, "1.25")])
    assert full_count(ws) == 0
    first = ws.member_file.read_text(encoding="utf-8")
    assert full_count(ws) == 0
    assert ws.member_file.read_text(encoding="utf-8") == first


def test_without_accueil_file_nothing_changes(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    assert full_count(ws) == 0
    out = capsys.readouterr().out
    assert "Coûts de l'accueil" not in out
    rows = read_rows(ws.member_file)
    assert [(row["session"], row["branche"], row["cout_usd"]) for row in rows] == [
        (SESSION, BRANCH, "4.000000")
    ]


def test_source_option_does_not_read_the_accueil_file(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    write_accueil([accueil_row(ACCUEIL_SESSION, "1.25")])
    code = ct.main(
        ["--member", MEMBER, "--dir", str(ws.docs), "--source", str(ws.conversations)]
    )
    assert code == 0
    assert {row["session"] for row in read_rows(ws.member_file)} == {SESSION}
    assert "Coûts de l'accueil" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("change", "line", "reason"),
    [
        pytest.param(
            {"cout_usd": "beaucoup"}, 2, "jour ou nombre illisible", id="nombre"
        ),
        pytest.param({"jour": "20/11/2026"}, 2, "jour ou nombre illisible", id="jour"),
        pytest.param({"requetes": "-1"}, 2, "nombre entier illisible", id="entier"),
        pytest.param(
            {"session": "../../etc"},
            2,
            "identifiant de conversation douteux",
            id="session",
        ),
        pytest.param(
            {"modele": "C:/Users/Camille/Dupont"},
            2,
            "modèle ou vitesse illisible",
            id="modele",
        ),
        pytest.param(
            {"vitesse": "rapide"}, 2, "modèle ou vitesse illisible", id="vitesse"
        ),
        pytest.param(
            {"requetes": "\u00b2"}, 2, "nombre entier illisible", id="entier-exposant"
        ),
        pytest.param(
            {"palier_au_dela_de": "\u00b2"},
            2,
            "nombre entier illisible",
            id="palier-exposant",
        ),
        pytest.param(
            {"jetons_sortie": "1" * 16}, 2, "nombre entier illisible", id="entier-long"
        ),
        pytest.param(
            {"jour": "20261120"}, 2, "jour ou nombre illisible", id="jour-compact"
        ),
        pytest.param(
            {"jour": "2026-02-30"}, 2, "jour ou nombre illisible", id="jour-impossible"
        ),
        pytest.param(
            {"cout_usd": "1E+99999"},
            2,
            "jour ou nombre illisible",
            id="nombre-exposant",
        ),
        pytest.param(
            {"prix_sortie": "-1"}, 2, "jour ou nombre illisible", id="prix-negatif"
        ),
        pytest.param(
            {"modele": "modele-z"},
            2,
            "modèle absent de la table des tarifs du dépôt : mettre à jour "
            "{tarifs} d'après celle du kit",
            id="modele-sans-tarif",
        ),
        pytest.param(
            {"vitesse": "fast", "modele": "modele-b"},
            2,
            "modèle absent de la table des tarifs du dépôt : mettre à jour "
            "{tarifs} d'après celle du kit",
            id="vitesse-sans-tarif",
        ),
        pytest.param(
            {"cout_usd": "1.250002"},
            2,
            "coût différent du calcul jetons × prix",
            id="cout-faux",
        ),
    ],
)
def test_malformed_accueil_file_is_refused_without_writing(
    ws: Workspace,
    capsys: pytest.CaptureFixture[str],
    change: dict[str, str],
    line: int,
    reason: str,
) -> None:
    path = write_accueil([{**accueil_row(ACCUEIL_SESSION, "1.25"), **change}])
    assert full_count(ws) == 1
    err = capsys.readouterr().err
    assert (
        err.strip() == f"Coûts de l'accueil, ligne {line} : "
        f"{reason.format(tarifs=ws.docs / 'tarifs.csv')}. Rien n'a été écrit."
    )
    # Ni le contenu ni le chemin du fichier ne sont recopiés.
    for value in change.values():
        assert value not in err
    assert str(path) not in err and path.name not in err
    assert not ws.member_file.exists()


def test_accueil_file_with_a_missing_column_is_refused(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    columns = [c for c in usage_files.USAGE_COLUMNS if c != "cout_usd"]
    row = {
        k: v for k, v in accueil_row(ACCUEIL_SESSION, "1").items() if k != "cout_usd"
    }
    write_accueil([row], columns)
    assert full_count(ws) == 1
    assert "ligne 1 : colonnes inattendues" in capsys.readouterr().err
    assert not ws.member_file.exists()


def test_accueil_line_with_a_wrong_number_of_columns_is_refused(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_accueil([accueil_row(ACCUEIL_SESSION, "1.25")])
    with path.open("a", encoding="utf-8") as handle:
        handle.write("court,ligne\n")
    assert full_count(ws) == 1
    assert "ligne 3 : nombre de colonnes faux" in capsys.readouterr().err
    assert not ws.member_file.exists()


def test_totals_by_branch_are_unchanged_outside_the_accueil_line(ws: Workspace) -> None:
    assert full_count(ws) == 0
    before = usage_report.by_branch(ws.docs, frozenset({BRANCH}))
    write_accueil([accueil_row(ACCUEIL_SESSION, "1.25")])
    assert full_count(ws) == 0
    after = usage_report.by_branch(ws.docs, frozenset({BRANCH}))
    assert next(line for line in after if line.startswith(f"  {BRANCH} :")) == next(
        line for line in before if line.startswith(f"  {BRANCH} :")
    )
    assert "      (accueil) : 3 requêtes ; 312,500 jetons ; 1.25 $" in after
    # Sans réponse de GitHub, « (accueil) » a sa propre ligne.
    alone = usage_report.by_branch(ws.docs, None)
    assert "  (accueil) : 3 requêtes ; 312,500 jetons ; 1.25 $" in alone


# --- --no-merge-driver ---------------------------------------------------------------------


def count_into(repo: Path, sources: Path, *options: str) -> int:
    return ct.main(
        [
            "--member",
            "Camille",
            "--dir",
            str(repo / TOKENS),
            "--source",
            str(sources),
            *options,
        ]
    )


def test_option_writes_in_a_repository_without_the_driver(
    tmp_path: Path, isolated_git: None
) -> None:
    repo = make_repo(tmp_path, declared=False, configured=None)
    sources = tmp_path / "conversations"
    write_conversation(sources)
    write_rates(repo / TOKENS)
    # Sans l'option : le refus d'aujourd'hui.
    assert count_into(repo, sources) == 1
    assert not (repo / TOKENS / "camille.csv").exists()
    assert count_into(repo, sources, "--no-merge-driver") == 0
    assert (repo / TOKENS / "camille.csv").exists()


def test_option_is_refused_where_the_driver_is_declared(
    tmp_path: Path, isolated_git: None, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo(tmp_path, declared=True, configured=None)
    sources = tmp_path / "conversations"
    write_conversation(sources)
    write_rates(repo / TOKENS)
    assert count_into(repo, sources, "--no-merge-driver") == 1
    err = capsys.readouterr().err
    assert "cette destination déclare un pilote de fusion" in err
    assert "(merge=projet-archives)" in err
    assert err.strip().endswith("Rien n'a été écrit.")
    assert not (repo / TOKENS / "camille.csv").exists()


def test_option_is_refused_for_any_declared_merge_attribute(
    tmp_path: Path, isolated_git: None
) -> None:
    """Un pilote d'un autre nom (préfixe changé) compte aussi comme déclaré."""
    repo = make_repo(tmp_path, declared=False, configured=None)
    commit_file(
        repo,
        Path(".gitattributes"),
        "docs/consommation-ia/*.csv merge=autre-archives\n",
    )
    assert ma.declared_driver(repo / TOKENS) is not None
    assert ma.declared_driver(repo / TOKENS) == "autre-archives"
    git(repo, "rm", "--quiet", ".gitattributes")
    git(repo, "commit", "--quiet", "-m", "retire")
    assert ma.declared_driver(repo / TOKENS) is None


def test_option_outside_git_writes(tmp_path: Path, isolated_git: None) -> None:
    docs = tmp_path / "hors-depot" / "jetons"
    sources = tmp_path / "conversations"
    write_conversation(sources)
    write_rates(docs)
    assert ma.declared_driver(docs) is None
    code = ct.main(
        [
            "--member",
            "Camille",
            "--dir",
            str(docs),
            "--source",
            str(sources),
            "--no-merge-driver",
        ]
    )
    assert code == 0
    assert (docs / "camille.csv").exists()
