"""Tests du comptage des jetons, sur des conversations et des tarifs fictifs."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import count_tokens as ct
import pytest

MEMBER = "Camille"
SESSION = "11111111-aaaa-4aaa-8aaa-111111111111"
OTHER_SESSION = "22222222-bbbb-4bbb-8bbb-222222222222"
BRANCH = "feat/exemple"
OTHER_BRANCH = "docs/autre-exemple"

# Tarifs fictifs, choisis pour des calculs faciles à vérifier de tête.
RATES = """\
modele,vitesse,palier_au_dela_de,valable_depuis,prix_entree,prix_ecriture_cache_5min,prix_ecriture_cache_1h,prix_lecture_cache,prix_sortie,releve_le,source
modele-a,standard,0,,4,5,8,0.20,20,2026-11-01,https://exemple.test/tarifs
modele-a,standard,0,2026-11-10,2,2.50,4,0.10,10,2026-11-10,https://exemple.test/tarifs
modele-a,fast,0,,8,10,16,0.40,40,2026-11-01,https://exemple.test/tarifs
modele-b,standard,0,,0.10,0.125,0.20,0.01,0.50,2026-11-01,https://exemple.test/tarifs
modele-b,standard,100000,,0.50,0.625,1,0.05,2.50,2026-11-01,https://exemple.test/tarifs
"""


@dataclass
class Workspace:
    """Un poste fictif : ses conversations et le dossier des comptages."""

    conversations: Path
    docs: Path

    @property
    def member_file(self) -> Path:
        return self.docs / "camille.csv"


@pytest.fixture
def ws(tmp_path: Path) -> Workspace:
    conversations = tmp_path / "conversations"
    docs = tmp_path / "docs" / "consommation-ia"
    conversations.mkdir()
    docs.mkdir(parents=True)
    (docs / "tarifs.csv").write_text(RATES, encoding="utf-8")
    return Workspace(conversations, docs)


def usage(
    *, input: int = 0, w5: int = 0, w1h: int = 0, read: int = 0, output: int = 0
) -> dict[str, object]:
    return {
        "input_tokens": input,
        "cache_creation_input_tokens": w5 + w1h,
        "cache_read_input_tokens": read,
        "output_tokens": output,
        "cache_creation": {
            "ephemeral_5m_input_tokens": w5,
            "ephemeral_1h_input_tokens": w1h,
        },
    }


def response(
    message_id: str,
    *,
    session: str | None = SESSION,
    at: str = "2026-11-09T10:00:00.000Z",
    model: str = "modele-a",
    tokens: dict[str, object] | None = None,
    speed: str | None = None,
    text: str = "Réponse fictive.",
    branch: object = BRANCH,
) -> dict[str, object]:
    """Une réponse du modèle, telle que Claude Code l'enregistre.

    `branch` : branche Git notée par Claude Code ; None pour ne pas la noter.
    """
    entry_usage = dict(tokens if tokens is not None else usage(input=10, output=5))
    if speed is not None:
        entry_usage["speed"] = speed
    entry: dict[str, object] = {
        "type": "assistant",
        "timestamp": at,
        "requestId": f"req-{message_id}",
        "message": {
            "id": message_id,
            "model": model,
            "content": [{"type": "text", "text": text}],
            "usage": entry_usage,
        },
    }
    if session is not None:
        entry["sessionId"] = session
    if branch is not None:
        entry["gitBranch"] = branch
    return entry


def write_jsonl(path: Path, entries: list[dict[str, object]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n",
        encoding="utf-8",
    )
    return path


def run(ws: Workspace, member: str = MEMBER) -> int:
    return ct.main(
        ["--member", member, "--dir", str(ws.docs), "--source", str(ws.conversations)]
    )


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def only_row(ws: Workspace) -> dict[str, str]:
    rows = read_rows(ws.member_file)
    assert len(rows) == 1, rows
    return rows[0]


# --- Chaque requête comptée une fois, dans la bonne conversation ---------------


def test_response_written_several_times_counts_once(ws: Workspace) -> None:
    # Une réponse diffusée en continu est écrite plusieurs fois ; la dernière
    # version porte le total définitif.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", tokens=usage(input=10, output=1)),
            response("msg-1", tokens=usage(input=10, output=7)),
        ],
    )

    assert run(ws) == 0
    row = only_row(ws)
    assert row["requetes"] == "1"
    assert row["jetons_entree"] == "10"
    assert row["jetons_sortie"] == "7"


def test_copied_conversation_counts_once_in_its_original_session(
    ws: Workspace,
) -> None:
    # Une conversation copiée (« fork ») reprend les messages de l'originale, avec
    # le sessionId d'origine, puis continue avec les siens.
    original = response("msg-1", session=SESSION)
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [original])
    write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [original, response("msg-2", session=OTHER_SESSION)],
    )

    assert run(ws) == 0
    rows = {r["session"]: r for r in read_rows(ws.member_file)}
    assert set(rows) == {SESSION, OTHER_SESSION}
    assert rows[SESSION]["requetes"] == "1"
    assert rows[OTHER_SESSION]["requetes"] == "1"


def test_subagents_count_in_their_conversation(ws: Workspace) -> None:
    # Sans sessionId, un sous-agent est rattaché au dossier de sa conversation.
    write_jsonl(
        ws.conversations / SESSION / "subagents" / "agent-1.jsonl",
        [response("msg-1", session=None)],
    )
    write_jsonl(
        ws.conversations / OTHER_SESSION / "subagents" / "agent-2.jsonl",
        [response("msg-2", session=OTHER_SESSION)],
    )

    assert run(ws) == 0
    assert sorted(r["session"] for r in read_rows(ws.member_file)) == [
        SESSION,
        OTHER_SESSION,
    ]


def test_synthetic_messages_and_other_lines_are_ignored(ws: Workspace) -> None:
    path = write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            {"type": "user", "message": {"content": "Bonjour"}},
            response("msg-0", model="<synthetic>", tokens=usage()),
            response("msg-1"),
        ],
    )
    with path.open("a", encoding="utf-8") as handle:
        handle.write("{ligne coupée\n")

    assert run(ws) == 0
    assert only_row(ws)["requetes"] == "1"


def test_conversation_content_is_never_copied(ws: Workspace) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1", text="CONTENU-CONFIDENTIEL")],
    )

    assert run(ws) == 0
    assert "CONTENU-CONFIDENTIEL" not in ws.member_file.read_text(encoding="utf-8")


# --- Prix et coût ---------------------------------------------------------------


def test_price_in_force_on_the_day_is_applied(ws: Workspace) -> None:
    # Les prix de modele-a baissent de moitié le 10/11 (table RATES).
    million = 1_000_000
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", at="2026-11-09T12:00:00Z", tokens=usage(input=million)),
            response("msg-2", at="2026-11-10T12:00:00Z", tokens=usage(input=million)),
        ],
    )

    assert run(ws) == 0
    rows = {r["jour"]: r for r in read_rows(ws.member_file)}
    assert (rows["2026-11-09"]["prix_entree"], rows["2026-11-09"]["cout_usd"]) == (
        "4",
        "4.000000",
    )
    assert (rows["2026-11-10"]["prix_entree"], rows["2026-11-10"]["cout_usd"]) == (
        "2",
        "2.000000",
    )


def test_every_token_type_has_its_own_price(ws: Workspace) -> None:
    million = 1_000_000
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response(
                "msg-1",
                tokens=usage(
                    input=million, w5=million, w1h=million, read=million, output=million
                ),
            )
        ],
    )

    assert run(ws) == 0
    row = only_row(ws)
    assert [row[c] for c in ct.PRICE_COLUMNS] == ["4", "5", "8", "0.20", "20"]
    # 4 + 5 + 8 + 0,20 + 20
    assert row["cout_usd"] == "37.200000"


@pytest.mark.parametrize(
    ("prompt_tokens", "tier", "input_price"),
    [(100_000, "0", "0.10"), (100_001, "100000", "0.50")],
)
def test_long_prompt_uses_the_higher_tier(
    ws: Workspace, prompt_tokens: int, tier: str, input_price: str
) -> None:
    # La taille d'une requête compte toute son entrée, cache compris.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response(
                "msg-1",
                model="modele-b",
                tokens=usage(input=1, w1h=1, read=prompt_tokens - 2),
            )
        ],
    )

    assert run(ws) == 0
    row = only_row(ws)
    assert (row["palier_au_dela_de"], row["prix_entree"]) == (tier, input_price)


def test_fast_mode_has_its_own_price(ws: Workspace) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", tokens=usage(output=1_000_000), speed="fast"),
            response("msg-2", tokens=usage(output=1_000_000), speed="standard"),
        ],
    )

    assert run(ws) == 0
    costs = {r["vitesse"]: r["cout_usd"] for r in read_rows(ws.member_file)}
    assert costs == {"fast": "40.000000", "standard": "20.000000"}


def test_cost_is_rounded_half_up_to_the_millionth(ws: Workspace) -> None:
    # 4 jetons à 0,125 $ le million = 0,0000005 $ : arrondi au millionième
    # supérieur, comme on l'attend d'un montant (jamais de calcul en float).
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1", model="modele-b", tokens=usage(w5=4))],
    )

    assert run(ws) == 0
    assert only_row(ws)["cout_usd"] == "0.000001"


def test_missing_cache_detail_is_counted_as_one_hour(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # Sans détail, le cache le plus cher est retenu : le coût n'est pas sous-estimé.
    tokens: dict[str, object] = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 1_000_000,
        "output_tokens": 0,
    }
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl", [response("msg-1", tokens=tokens)]
    )

    assert run(ws) == 0
    row = only_row(ws)
    assert (row["jetons_ecriture_cache_1h"], row["cout_usd"]) == ("1000000", "8.000000")
    assert "1 requête(s) sans détail du cache" in capsys.readouterr().out


def test_day_is_the_utc_day(ws: Workspace) -> None:
    # 00 h 30 à Paris le 10/11 est encore le 9/11 en UTC.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", at="2026-11-09T23:30:00Z"),
            response("msg-2", at="2026-11-10T00:30:00+01:00"),
        ],
    )

    assert run(ws) == 0
    row = only_row(ws)
    assert (row["jour"], row["requetes"]) == ("2026-11-09", "2")


# --- Refus : rien n'est écrit -----------------------------------------------------


def test_model_without_rate_is_refused(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1", model="modele-inconnu")],
    )

    assert run(ws) == 1
    assert "modele-inconnu" in capsys.readouterr().err
    assert not ws.member_file.exists()


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("modele-a,standard,0,,4,", "modele-a,standard,0,,-4,"),  # prix négatif
        ("modele-a,standard,0,,4,", "modele-a,standard,0,,quatre,"),  # pas un nombre
        ("2026-11-10,2,", "10/11/2026,2,"),  # date mal écrite
        ("modele-a,fast,", "modele-a,turbo,"),  # vitesse inconnue
        ("modele-b,standard,0,,", "modele-b,standard,10,,"),  # palier sans base
        (",source\n", "\n"),  # colonne manquante
        ("modele-a,fast,0,,", "modele-a,standard,0,,"),  # tarif en double
    ],
)
def test_invalid_rates_table_is_refused(ws: Workspace, old: str, new: str) -> None:
    rates = ws.docs / "tarifs.csv"
    content = rates.read_text(encoding="utf-8")
    assert old in content
    rates.write_text(content.replace(old, new, 1), encoding="utf-8")
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])

    assert run(ws) == 1
    assert not ws.member_file.exists()


@pytest.mark.parametrize(
    "tokens",
    [
        usage(input=-1),
        {**usage(), "input_tokens": "12"},
        {**usage(), "output_tokens": True},
        {**usage(w5=10), "cache_creation_input_tokens": 11},  # détail incohérent
    ],
)
def test_unreadable_token_count_is_refused(
    ws: Workspace, tokens: dict[str, object]
) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl", [response("msg-1", tokens=tokens)]
    )

    assert run(ws) == 1
    assert not ws.member_file.exists()


@pytest.mark.parametrize("at", ["2026-11-09T10:00:00", "hier", ""])
def test_timestamp_without_timezone_is_refused(ws: Workspace, at: str) -> None:
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1", at=at)])

    assert run(ws) == 1
    assert not ws.member_file.exists()


def test_no_usage_at_all_is_an_error(ws: Workspace) -> None:
    # Des conversations sans aucun bloc `usage` : le format a sans doute changé ;
    # mieux vaut s'arrêter que d'enregistrer zéro.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [{"type": "assistant", "message": {"content": "sans usage"}}],
    )

    assert run(ws) == 1
    assert not ws.member_file.exists()


def test_missing_rates_table_is_an_error(ws: Workspace) -> None:
    # Lancé hors de la racine du dépôt, le dossier par défaut n'a pas de tarifs.
    (ws.docs / "tarifs.csv").unlink()
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])

    assert run(ws) == 1
    assert not ws.member_file.exists()


def test_existing_file_with_other_columns_is_left_untouched(ws: Workspace) -> None:
    ws.member_file.write_text("autre,format\n1,2\n", encoding="utf-8")
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])

    assert run(ws) == 1
    assert ws.member_file.read_text(encoding="utf-8") == "autre,format\n1,2\n"


# --- Prénom du membre -------------------------------------------------------------


@pytest.mark.parametrize(
    ("member", "file_name"),
    [
        ("Camille", "camille.csv"),
        ("Éloïse", "eloise.csv"),
        ("Jean-Luc", "jean-luc.csv"),
        ("D'Arcy", "d-arcy.csv"),
        ("Marie Claire", "marie-claire.csv"),
    ],
)
def test_member_file_is_named_after_the_first_name(
    ws: Workspace, member: str, file_name: str
) -> None:
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])

    assert run(ws, member) == 0
    assert (ws.docs / file_name).is_file()


@pytest.mark.parametrize(
    "member", ["../../ailleurs", "a/b", "", "  ", "Camille2", "Tarifs", "李"]
)
def test_invalid_first_name_is_refused(
    ws: Workspace, tmp_path: Path, member: str
) -> None:
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])
    before = sorted(tmp_path.rglob("*"))

    assert run(ws, member) == 1
    # Aucun fichier créé nulle part, et la table des tarifs intacte.
    assert sorted(tmp_path.rglob("*")) == before
    assert (ws.docs / "tarifs.csv").read_text(encoding="utf-8") == RATES


# --- Comptages successifs ---------------------------------------------------------


def test_counting_twice_gives_the_same_file(ws: Workspace) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1"), response("msg-2", at="2026-11-10T08:00:00Z")],
    )
    write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [response("msg-3", session=OTHER_SESSION, model="modele-b")],
    )

    assert run(ws) == 0
    first = ws.member_file.read_bytes()
    assert run(ws) == 0
    assert ws.member_file.read_bytes() == first


def test_conversation_gone_from_this_computer_keeps_its_rows(ws: Workspace) -> None:
    # Historique effacé du poste, ou conversation faite sur un autre poste.
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [response("msg-1")])
    gone = write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [response("msg-2", session=OTHER_SESSION)],
    )
    assert run(ws) == 0
    kept_row = next(
        r for r in read_rows(ws.member_file) if r["session"] == OTHER_SESSION
    )

    gone.unlink()
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl", [response("msg-1"), response("msg-3")]
    )
    assert run(ws) == 0

    rows = {r["session"]: r for r in read_rows(ws.member_file)}
    assert rows[OTHER_SESSION] == kept_row
    assert rows[SESSION]["requetes"] == "2"


def test_partial_history_does_not_shrink_a_conversation(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # L'original a disparu ; seule reste une copie (« fork ») qui n'en reprend
    # que le début : l'ancien comptage, plus complet, est gardé.
    original = write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1"), response("msg-2")],
    )
    assert run(ws) == 0
    before = read_rows(ws.member_file)

    original.unlink()
    write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [response("msg-1"), response("msg-9", session=OTHER_SESSION)],
    )
    assert run(ws) == 0

    rows = read_rows(ws.member_file)
    assert [r for r in rows if r["session"] == SESSION] == before
    assert SESSION in capsys.readouterr().out


# --- Synthèse de l'équipe ---------------------------------------------------------


def test_summary_adds_up_members_and_months(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    million = 1_000_000
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", at="2026-10-20T10:00:00Z", tokens=usage(input=million)),
            response("msg-2", at="2026-11-09T10:00:00Z", tokens=usage(input=million)),
        ],
    )
    assert run(ws, "Camille") == 0
    assert run(ws, "Dominique") == 0
    capsys.readouterr()

    assert ct.main(["--summary", "--dir", str(ws.docs)]) == 0
    out = capsys.readouterr().out
    assert "camille :" in out
    assert "dominique :" in out
    assert "2026-10 : 1 requêtes" in out
    # 2 membres × (4 $ en octobre + 4 $ en novembre)
    assert "tous membres : 16.00 $" in out


# --- Répartition par branche (donc par PR) ----------------------------------------

MILLION = 1_000_000


def branch_costs(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> tuple[dict[str, str], str]:
    """Coût de chaque branche affiché par --by-branch, et le total affiché."""
    capsys.readouterr()
    assert ct.main(["--by-branch", "--dir", str(ws.docs)]) == 0
    lines = capsys.readouterr().out.splitlines()
    # « <branche> : <requêtes> ; <jetons> ; <coût> $ » ; le libellé d'un
    # regroupement peut lui-même contenir « : », d'où le découpage par la droite.
    costs = {
        line.strip().rsplit(" : ", 1)[0]: line.rsplit(" ; ", 1)[1].removesuffix(" $")
        for line in lines[1:-1]
    }
    return costs, lines[-1].rsplit(" : ", 1)[1].removesuffix(" $")


def test_request_written_several_times_counts_once_on_its_branch(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # Diffusée en continu (deux versions), puis recopiée dans une conversation
    # copiée qui continue sur une autre branche : la réponse reste sur la sienne.
    first = response("msg-1", tokens=usage(input=MILLION, output=1))
    final = response("msg-1", tokens=usage(input=MILLION, output=7))
    write_jsonl(ws.conversations / f"{SESSION}.jsonl", [first, final])
    write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [
            final,
            response(
                "msg-2",
                session=OTHER_SESSION,
                branch=OTHER_BRANCH,
                tokens=usage(input=MILLION),
            ),
        ],
    )

    assert run(ws) == 0
    rows = {(r["session"], r["branche"]): r for r in read_rows(ws.member_file)}
    assert set(rows) == {(SESSION, BRANCH), (OTHER_SESSION, OTHER_BRANCH)}
    assert rows[SESSION, BRANCH]["requetes"] == "1"
    assert rows[SESSION, BRANCH]["jetons_sortie"] == "7"
    # 1 million de jetons d'entrée à 4 $ ; 7 jetons de sortie à 20 $ le million.
    costs, _ = branch_costs(ws, capsys)
    assert costs == {BRANCH: "4.00", OTHER_BRANCH: "4.00"}


def test_conversation_changing_branch_splits_its_cost(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", tokens=usage(input=MILLION)),
            response("msg-2", branch=OTHER_BRANCH, tokens=usage(input=MILLION)),
            response("msg-3", tokens=usage(input=MILLION)),
        ],
    )

    assert run(ws) == 0
    rows = {r["branche"]: r["requetes"] for r in read_rows(ws.member_file)}
    assert rows == {BRANCH: "2", OTHER_BRANCH: "1"}
    costs, total = branch_costs(ws, capsys)
    assert costs == {BRANCH: "8.00", OTHER_BRANCH: "4.00"}
    assert total == "12.00"


def test_total_by_branch_equals_total_by_conversation(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # Plusieurs conversations, branches, jours et modèles, et deux membres.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", tokens=usage(input=123_457, w5=9, read=77_777)),
            response(
                "msg-2",
                branch=OTHER_BRANCH,
                at="2026-11-10T08:00:00Z",
                tokens=usage(w1h=55_555, output=3_333),
            ),
            response("msg-3", branch="HEAD", tokens=usage(output=1)),
        ],
    )
    write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [
            response(
                "msg-4",
                session=OTHER_SESSION,
                model="modele-b",
                tokens=usage(input=150_000, output=999),
            )
        ],
    )
    assert run(ws, "Camille") == 0
    assert run(ws, "Dominique") == 0

    by_session: dict[str, Decimal] = {}
    for path in (ws.docs / "camille.csv", ws.docs / "dominique.csv"):
        for row in read_rows(path):
            by_session[row["session"]] = by_session.get(
                row["session"], Decimal(0)
            ) + Decimal(row["cout_usd"])
    costs, total = branch_costs(ws, capsys)
    by_conversation = sum(by_session.values(), Decimal(0))
    assert Decimal(total) == by_conversation.quantize(Decimal("0.01"))
    assert sum((Decimal(c) for c in costs.values()), Decimal(0)) == Decimal(total)
    assert ct.main(["--summary", "--dir", str(ws.docs)]) == 0
    assert f"tous membres : {total} $" in capsys.readouterr().out


def test_head_and_worktree_branches_are_outside_prs(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [
            response("msg-1", branch="HEAD", tokens=usage(input=MILLION)),
            response(
                "msg-2", branch="claude/copie-a1b2c3", tokens=usage(input=MILLION)
            ),
            response("msg-3", tokens=usage(input=MILLION)),
        ],
    )

    assert run(ws) == 0
    # Le fichier garde le nom brut ; seul l'affichage regroupe.
    assert {r["branche"] for r in read_rows(ws.member_file)} == {
        "HEAD",
        "claude/copie-a1b2c3",
        BRANCH,
    }
    costs, _ = branch_costs(ws, capsys)
    assert costs == {ct.OUTSIDE_PR: "8.00", BRANCH: "4.00"}


def test_missing_branch_is_unknown(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # Une version de Claude Code qui ne note pas la branche.
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-1", branch=None, tokens=usage(input=MILLION))],
    )

    assert run(ws) == 0
    assert only_row(ws)["branche"] == ""
    costs, _ = branch_costs(ws, capsys)
    assert costs == {ct.UNKNOWN_BRANCH: "4.00"}


@pytest.mark.parametrize("branch", [12, ["feat/a"], {"nom": "feat/a"}])
def test_unreadable_branch_is_refused(ws: Workspace, branch: object) -> None:
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl", [response("msg-1", branch=branch)]
    )

    assert run(ws) == 1
    assert not ws.member_file.exists()


def test_file_without_branch_column_is_read_and_rewritten(
    ws: Workspace, capsys: pytest.CaptureFixture[str]
) -> None:
    # Un fichier compté avant l'ajout de la branche, dont une conversation n'est
    # plus sur le poste.
    gone = write_jsonl(
        ws.conversations / f"{OTHER_SESSION}.jsonl",
        [response("msg-1", session=OTHER_SESSION, tokens=usage(input=MILLION))],
    )
    assert run(ws) == 0
    old_row = only_row(ws)
    del old_row["branche"]
    with ws.member_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=ct.LEGACY_USAGE_COLUMNS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerow(old_row)
    # Un autre membre, à l'ancien format lui aussi.
    (ws.docs / "dominique.csv").write_bytes(ws.member_file.read_bytes())

    gone.unlink()
    write_jsonl(
        ws.conversations / f"{SESSION}.jsonl",
        [response("msg-2", tokens=usage(input=MILLION))],
    )
    assert run(ws) == 0

    with ws.member_file.open(encoding="utf-8", newline="") as handle:
        assert csv.DictReader(handle).fieldnames == ct.USAGE_COLUMNS
    rows = {r["session"]: r for r in read_rows(ws.member_file)}
    assert rows[OTHER_SESSION] == {**old_row, "branche": ""}
    assert rows[SESSION]["branche"] == BRANCH
    # Les deux formats se lisent ensemble.
    costs, total = branch_costs(ws, capsys)
    assert costs == {ct.UNKNOWN_BRANCH: "8.00", BRANCH: "4.00"}
    assert ct.main(["--summary", "--dir", str(ws.docs)]) == 0
    assert f"tous membres : {total} $" in capsys.readouterr().out
