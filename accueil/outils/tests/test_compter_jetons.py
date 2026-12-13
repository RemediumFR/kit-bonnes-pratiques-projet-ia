"""Tests de `compter_jetons.py` : un poste jetable, le calcul du vrai kit.

Le kit de chaque test est un dépôt Git jetable, construit avec les modules du
comptage du vrai kit : ceux du dossier du kit quand ces tests y tournent (modèle
`accueil/` du kit, branche en cours), sinon ceux du kit trouvé parmi les dépôts
gérés de l'accueil, sur `origin/main`. Sans kit, les tests de la collecte sont
sautés.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "compter_jetons", TOOLS / "compter_jetons.py"
)
assert spec and spec.loader
compter = importlib.util.module_from_spec(spec)
sys.modules["compter_jetons"] = compter
spec.loader.exec_module(compter)

MARK_LINE = (
    "ACCUEIL-LANCEMENT L007 | dépôt essai | conversation abcd1234 | branche feat/x"
)
LAUNCH_HEADER = (
    "repere;date;heure;conversation_accueil;depot;session;modele;effort;branche;"
    "demande;moyen;etat"
)
# Conversations de l'accueil : rattachée au seul dépôt d'essai, rattachée à deux
# dépôts, et sans lancement.
SEULE = "a1111111-0000-0000-0000-000000000001"
DEUX = "a2222222-0000-0000-0000-000000000002"
LIBRE = "a3333333-0000-0000-0000-000000000003"


def launch(repere: str, conversation: str, depot: str) -> str:
    return (
        f"{repere};02/12/2026;08:00;{conversation};{depot};local_x;"
        "claude-opus-5-5;high;feat/x;journal/demandes/x.md;application;lancée"
    )


def kit_sources() -> dict[str, bytes]:
    """Modules du comptage (fichiers `.py` du skill, sans ses tests) et tarifs
    du vrai kit, par chemin dans le kit."""
    root = TOOLS.parents[1]
    if (root / compter.KIT_SKILL).is_dir():
        modules = {
            path.name: path.read_bytes()
            for path in sorted((root / compter.KIT_SKILL).glob("*.py"))
        }
        rates = (root / compter.KIT_RATES).read_bytes()
    else:
        try:
            managed = compter.lister_skills.managed_folders(
                compter.lister_skills.DEFAULT_SETTINGS
            )
            kit = compter.kit_folder(managed)
            ref = compter.lister_skills.main_ref(kit)
            modules = compter.kit_modules(kit, ref)
            rates = compter.lister_skills.git(kit, "show", f"{ref}:{compter.KIT_RATES}")
        except (
            OSError,
            ValueError,
            compter.CollectError,
            compter.lister_skills.SkillsError,
        ):
            pytest.skip("kit absent de ce poste")
        if "accueil_costs.py" not in modules:
            pytest.skip("kit lu sur origin/main sans les coûts de l'accueil")
    sources = {f"{compter.KIT_SKILL}/{name}": data for name, data in modules.items()}
    sources[compter.KIT_RATES] = rates
    return sources


def git(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=Essai", "-c", "user.email=e@x"]
    return subprocess.run(
        ["git", "-C", str(repo), *identity, *args],
        capture_output=True,
        check=True,
        text=True,
    ).stdout.strip()


def repository(folder: Path, files: dict[str, bytes]) -> Path:
    """Un dépôt Git d'un commit, sur `main`."""
    for name, data in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "essai")
    return folder


def read_rule(folder: Path) -> str:
    text = folder.as_posix()
    if os.name == "nt":
        return f"Read(//{text[0].lower()}/{text[3:]}/**)"
    return f"Read(/{text}/**)"


def folder_name(folder: Path) -> str:
    """Nom du dossier de conversations que Claude Code donne à `folder`."""
    return "".join(c if c.isalnum() and c.isascii() else "-" for c in str(folder))


def conversation(path: Path, first_message: str, session: str | None = None) -> None:
    """Une conversation d'une requête sur Opus : 1 000 jetons d'entrée, un
    million lus dans le cache, 100 en sortie."""
    session = session or path.stem
    entries = [
        {
            "type": "user",
            "sessionId": session,
            "timestamp": "2026-12-01T10:00:00Z",
            "message": {"role": "user", "content": first_message},
        },
        {
            "type": "assistant",
            "sessionId": session,
            "gitBranch": "feat/x",
            "timestamp": "2026-12-01T10:00:05Z",
            "requestId": "r1",
            "message": {
                "id": f"m-{session}",
                "model": "claude-opus-5-5",
                "usage": {
                    "input_tokens": 1000,
                    "cache_creation_input_tokens": 0,
                    "cache_read_input_tokens": 1_000_000,
                    "output_tokens": 100,
                },
            },
        },
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(entry) for entry in entries) + "\n", encoding="utf-8"
    )


class Poste:
    """Un poste jetable : dossier personnel, kit, accueil, dépôts gérés."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "home"
        self.projects = self.home / ".claude" / "projects"
        self.projects.mkdir(parents=True)
        self.kit = repository(root / "kit", kit_sources())
        self.accueil = repository(root / "accueil", {"CLAUDE.md": b"accueil\n"})
        self.journal = self.accueil / "journal"
        self.settings = self.accueil / ".claude" / "settings.json"
        self.managed = [self.kit]
        self.write_settings()

    def write_settings(self) -> None:
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        rules = [read_rule(folder) for folder in self.managed]
        self.settings.write_text(
            json.dumps({"permissions": {"allow": rules}}), encoding="utf-8"
        )

    def add_depot(self, name: str, with_git: bool = True) -> Path:
        folder = self.root / name
        folder.mkdir()
        if with_git:
            repository(folder, {"fichier.txt": b"contenu\n"})
        else:
            (folder / "fichier.txt").write_text("contenu\n", encoding="utf-8")
        self.managed.append(folder)
        self.write_settings()
        return folder

    def conversations_of(self, folder: Path) -> Path:
        return self.projects / folder_name(folder)

    def launches(self, *lines: str, header: str = LAUNCH_HEADER) -> None:
        self.journal.mkdir(parents=True, exist_ok=True)
        text = "\n".join([header, *lines]) + "\n" if header else ""
        (self.journal / "lancements.csv").write_text(text, encoding="utf-8")

    def costs_file(self, folder: Path) -> Path:
        name = folder_name(folder).lower()
        return self.home / ".claude" / "accueil-couts" / f"{name}.csv"

    def collect(self) -> list[str]:
        return compter.collect(self.settings, self.journal, self.accueil)


@pytest.fixture
def poste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Poste:
    root = tmp_path.resolve()
    monkeypatch.setenv("USERPROFILE", str(root / "home"))
    monkeypatch.setenv("HOME", str(root / "home"))
    return Poste(root)


def rows_of(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_first_message_gives_the_launch_mark(tmp_path: Path) -> None:
    conversation(tmp_path / "s1.jsonl", MARK_LINE + "\n\n**La tâche** : essai.")
    conversation(tmp_path / "s2.jsonl", "Bonjour, où est le dépôt d'essai ?")
    assert compter.launch_marks([tmp_path]) == {"s1": "L007"}


def test_mark_quoted_later_in_the_first_message_is_ignored(tmp_path: Path) -> None:
    conversation(tmp_path / "s1.jsonl", "x" * 500 + " " + MARK_LINE)
    assert compter.launch_marks([tmp_path]) == {}


def test_collect_counts_a_project_and_writes_only_in_the_journal(
    poste: Poste,
) -> None:
    depot = poste.add_depot("depot-essai", with_git=False)
    conversations = poste.conversations_of(depot)
    conversation(conversations / "s1.jsonl", MARK_LINE)
    conversation(conversations / "s2.jsonl", "Une question.")
    before = sorted(p.name for p in depot.rglob("*"))

    lines = poste.collect()

    rows = rows_of(poste.journal / "depot-essai" / "jetons.csv")
    assert [row["session"] for row in rows] == ["s1", "s2"]
    assert rows[0]["branche"] == "feat/x"
    assert rows[0]["modele"] == "claude-opus-5-5"
    assert rows[0]["jetons_lecture_cache"] == "1000000"
    # 1 000 x 4 $ + 1 000 000 x 0,20 $ + 100 x 20 $, par million de jetons.
    assert rows[0]["cout_usd"] == "0.206000"
    assert (poste.journal / "reperes.csv").read_text(encoding="utf-8").splitlines() == [
        "repere;projet;conversation",
        "L007;depot-essai;s1",
    ]
    assert lines[0].startswith("Comptage des jetons du poste, calcul et tarifs du kit")
    assert any(line.startswith("- depot-essai : 2 conversation(s)") for line in lines)
    assert sorted(p.name for p in depot.rglob("*")) == before


def test_error_after_a_write_says_what_was_written(poste: Poste) -> None:
    """`reperes.csv` impossible à écrire (ouvert ailleurs, ici un dossier) :
    les `jetons.csv` sont déjà écrits, le message le dit au lieu de « Rien n'a
    été écrit »."""
    depot = poste.add_depot("depot-essai", with_git=False)
    conversation(poste.conversations_of(depot) / "s1.jsonl", MARK_LINE)
    (poste.journal / "reperes.csv").mkdir(parents=True)
    written: list[Path] = []
    with pytest.raises(OSError) as error:
        compter.collect(poste.settings, poste.journal, poste.accueil, written)
    usage = poste.journal / "depot-essai" / "jetons.csv"
    assert written == [usage]
    assert usage.is_file()
    message = compter.failure_message(error.value, written)
    assert message.startswith("Comptage interrompu : ")
    assert str(usage) in message
    assert "Rien n'a été écrit" not in message
    assert "\n" not in message


def test_marks_file_is_written_whole_or_left_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Panne au milieu de l'écriture des repères : l'ancien fichier reste
    entier, sans fichier temporaire laissé à côté."""
    path = tmp_path / "reperes.csv"
    path.write_text("repere;projet;conversation\nL001;ancien;s0\n", encoding="utf-8")
    before = path.read_bytes()

    class BrokenWriter:
        def __init__(self, *_: object, **__: object) -> None:
            pass

        def writerow(self, _: object) -> None:
            pass

        def writerows(self, _: object) -> None:
            raise OSError("disque plein")

    monkeypatch.setattr(compter.csv, "writer", BrokenWriter)
    with pytest.raises(OSError, match="disque plein"):
        compter.write_marks(path, [("L002", "nouveau", "s1")])
    assert path.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["reperes.csv"]


def test_marks_file_is_replaced_by_the_new_marks(tmp_path: Path) -> None:
    path = tmp_path / "reperes.csv"
    path.write_text("ancien\n", encoding="utf-8")
    compter.write_marks(path, [("L002", "nouveau", "s1")])
    assert path.read_text(encoding="utf-8").splitlines() == [
        "repere;projet;conversation",
        "L002;nouveau;s1",
    ]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["reperes.csv"]


def test_error_before_any_write_says_nothing_was_written() -> None:
    message = compter.failure_message(compter.CollectError("kit introuvable"), [])
    assert message == "Comptage impossible : kit introuvable. Rien n'a été écrit."


def test_kit_found_by_its_skills_folder_and_read_on_main(poste: Poste) -> None:
    """Le kit est le dépôt géré qui a `modeles/.claude/skills`, lu par Git sur
    `main` : un module changé dans son dossier, sans commit, n'est pas lu."""
    module = poste.kit / compter.KIT_SKILL / "count_tokens.py"
    module.write_text("raise SystemExit('dossier lu au lieu de main')\n", "utf-8")
    sha = git(poste.kit, "rev-parse", "--short", "main")
    assert f"(main au {sha})" in poste.collect()[0]


def test_every_module_of_the_skill_is_extracted_without_a_list(
    poste: Poste, tmp_path: Path
) -> None:
    """Tous les modules du skill sont extraits, même un module ajouté au kit ;
    ni ses tests ni un sous-dossier ne le sont."""
    skill = poste.kit / compter.KIT_SKILL
    (skill / "module_neuf.py").write_text("VALEUR = 1\n", encoding="utf-8")
    (skill / "tests").mkdir(exist_ok=True)
    (skill / "tests" / "test_neuf.py").write_text("x = 1\n", encoding="utf-8")
    git(poste.kit, "add", "-A")
    git(poste.kit, "commit", "-q", "-m", "ajoute un module")
    tools, _, _ = compter.load_kit(poste.kit, tmp_path / "extrait")
    assert callable(tools.accueil_costs_file)
    extracted = tmp_path / "extrait" / compter.EXTRACT_DIR
    assert (extracted / "module_neuf.py").is_file()
    assert not (extracted / "tests").exists()
    assert not (extracted / "test_neuf.py").exists()


def test_kit_missing_an_imported_module_is_refused(
    poste: Poste, tmp_path: Path
) -> None:
    """`kit_values.py` importe `kit_rules.py` : sans lui, l'outil s'arrête sur
    une ligne d'erreur, avant toute écriture."""
    git(poste.kit, "rm", "-q", f"{compter.KIT_SKILL}/kit_rules.py")
    git(poste.kit, "commit", "-q", "-m", "retire kit_rules")
    with pytest.raises(
        compter.CollectError,
        match=r"^modules du kit inutilisables \(No module named 'kit_rules'\)",
    ):
        compter.load_kit(poste.kit, tmp_path / "sans-kit-rules")


def test_missing_kit_is_reported_without_writing(
    poste: Poste, capsys: pytest.CaptureFixture[str]
) -> None:
    poste.managed = []
    poste.add_depot("depot-essai")
    code = compter.main(
        ["--settings", str(poste.settings), "--journal", str(poste.journal)]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert out.startswith("Comptage impossible : kit introuvable : aucun dépôt géré")
    assert out.rstrip().endswith("Rien n'a été écrit.")
    assert not poste.journal.exists()


def test_kit_without_main_is_reported(poste: Poste) -> None:
    git(poste.kit, "branch", "-m", "main", "master")
    with pytest.raises(compter.CollectError, match=r"ni origin/main ni main"):
        poste.collect()
    assert not poste.journal.exists()


@pytest.mark.parametrize("content", [None, "{ pas du json", "[]", '{"permissions": 3}'])
def test_unreadable_settings_give_one_clear_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str | None
) -> None:
    settings = tmp_path / "settings.json"
    if content is not None:
        settings.write_text(content, encoding="utf-8")
    journal = tmp_path / "journal"
    code = compter.main(["--settings", str(settings), "--journal", str(journal)])
    out = capsys.readouterr().out
    assert code == 1
    assert out.startswith("Comptage impossible : ")
    assert out.count("\n") == 1
    assert not journal.exists()


def test_absent_folder_gets_a_line_and_the_rest_is_counted(poste: Poste) -> None:
    depot = poste.add_depot("depot-essai", with_git=False)
    poste.managed.insert(1, poste.root / "parti")
    poste.write_settings()
    conversation(poste.conversations_of(depot) / "s1.jsonl", "Une question.")
    lines = poste.collect()
    assert "- parti : dossier absent, non compté." in lines
    assert any(line.startswith("- depot-essai : 1 conversation(s)") for line in lines)


def accueil_conversations(poste: Poste) -> None:
    folder = poste.conversations_of(poste.accueil)
    for session in (SEULE, DEUX, LIBRE):
        conversation(folder / f"{session}.jsonl", "Préparer une demande.")


def test_accueil_costs_are_deposited_for_the_only_depot_named(poste: Poste) -> None:
    depot = poste.add_depot("Depot-Essai")
    other = poste.add_depot("autre-depot")
    accueil_conversations(poste)
    poste.launches(
        launch("L001", SEULE, "Depot-Essai"),
        launch("L002", DEUX, "Depot-Essai"),
        launch("L003", DEUX, "autre-depot"),
    )

    lines = poste.collect()

    target = poste.costs_file(depot)
    # Nom en minuscules, celui que le comptage du dépôt cherche.
    assert target.name == target.name.lower()
    rows = rows_of(target)
    assert [row["session"] for row in rows] == [SEULE]
    assert rows[0]["branche"] == "(accueil)"
    assert rows[0]["cout_usd"] == "0.206000"
    # Le même fichier, relu par le comptage du dépôt (fonction du kit).
    # Avec la table des tarifs du kit : modèle connu, coût égal à jetons x prix.
    tools, rates_file, _ = compter.load_kit(poste.kit, poste.root / "relu")
    assert tools.read_accueil_costs(target, tools.load_rates(rates_file)) == rows
    assert not poste.costs_file(other).exists()
    assert (
        "- Depot-Essai : 1 conversation(s) de l'accueil déposée(s), 0.21 $, "
        f"dans ~/.claude/accueil-couts/{target.name}." in lines
    )
    # L'accueil garde ses trois conversations dans son propre comptage.
    accueil_rows = rows_of(poste.journal / "accueil" / "jetons.csv")
    assert {row["session"] for row in accueil_rows} == {SEULE, DEUX, LIBRE}


def test_two_collects_write_the_same_deposit(poste: Poste) -> None:
    depot = poste.add_depot("depot-essai")
    accueil_conversations(poste)
    poste.launches(launch("L001", SEULE, "depot-essai"))
    poste.collect()
    first = poste.costs_file(depot).read_bytes()
    poste.collect()
    assert poste.costs_file(depot).read_bytes() == first


def test_failed_accueil_count_leaves_the_deposits_as_they_were(poste: Poste) -> None:
    """Le comptage de l'accueil échoue (modèle absent de la table des tarifs) :
    rien n'est déposé, et le fichier de passage d'une collecte précédente
    reste tel quel, au lieu d'être remplacé par un fichier vide."""
    depot = poste.add_depot("depot-essai")
    accueil_conversations(poste)
    poste.launches(launch("L001", SEULE, "depot-essai"))
    poste.collect()
    target = poste.costs_file(depot)
    before = target.read_bytes()
    unknown = poste.conversations_of(poste.accueil) / "a4444444-inconnu.jsonl"
    conversation(unknown, "Préparer une demande.")
    unknown.write_text(
        unknown.read_text(encoding="utf-8").replace(
            "claude-opus-5-5", "modele-sans-tarif"
        ),
        encoding="utf-8",
    )

    lines = poste.collect()

    assert any(line.startswith("- accueil : comptage impossible (") for line in lines)
    assert "Coûts de l'accueil non déposés : comptage de l'accueil impossible." in lines
    assert not any("déposée(s)" in line for line in lines)
    assert target.read_bytes() == before


@pytest.mark.parametrize(
    ("header", "lines", "problem"),
    [
        (None, [], "registre des lancements absent"),
        ("", [], "registre des lancements vide"),
        ("repere;date", [launch("L001", SEULE, "depot-essai")], "sans en-tête"),
        (LAUNCH_HEADER, [f"L001;{SEULE};depot-essai"], "ligne 2 : colonnes"),
        (LAUNCH_HEADER, [launch("L001", "", "depot-essai")], "ligne 2 : vide"),
    ],
)
def test_bad_registry_gives_a_line_and_deposits_nothing(
    poste: Poste, header: str | None, lines: list[str], problem: str
) -> None:
    depot = poste.add_depot("depot-essai")
    accueil_conversations(poste)
    if header is not None:
        poste.launches(*lines, header=header)
    output = poste.collect()
    assert any(
        line.startswith("Coûts de l'accueil non déposés : ") and problem in line
        for line in output
    )
    assert not poste.costs_file(depot).exists()
    assert (poste.journal / "accueil" / "jetons.csv").is_file()


def test_registry_naming_an_unmanaged_or_non_git_depot(poste: Poste) -> None:
    poste.add_depot("sans-git", with_git=False)
    accueil_conversations(poste)
    poste.launches(launch("L001", SEULE, "inconnu"), launch("L002", DEUX, "sans-git"))
    lines = poste.collect()
    assert "- inconnu : pas un dépôt géré, coûts de l'accueil non déposés." in lines
    assert "- sans-git : pas un dépôt Git, coûts de l'accueil non déposés." in lines
    assert not (poste.home / ".claude" / "accueil-couts").exists()


def test_no_conversation_tied_to_a_single_depot(poste: Poste) -> None:
    poste.add_depot("depot-essai")
    poste.launches()
    lines = poste.collect()
    assert "- aucune conversation rattachée à un seul dépôt." in lines


def test_kit_modules_garde_les_seuls_noms_de_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    r"""Un nom avec `\` s'écrirait hors du dossier d'extraction sous Windows :
    seuls les noms d'un module Python importable sont gardés (revue de sécurité
    de la pile). Archive fabriquée, rien n'est écrit sur le disque."""
    import io
    import tarfile

    archive = io.BytesIO()
    names = (
        "count_tokens.py",
        r"..\..\..\..\evasion.py",
        "nom-avec-tiret.py",
        "sous/dossier.py",
        "LISEZMOI.md",
    )
    with tarfile.open(fileobj=archive, mode="w") as tar:
        for name in names:
            info = tarfile.TarInfo(name)
            info.size = 1
            tar.addfile(info, io.BytesIO(b"\n"))
    monkeypatch.setattr(
        compter.lister_skills, "git", lambda *args, **kwargs: archive.getvalue()
    )
    assert compter.kit_modules(Path("kit"), "main") == {"count_tokens.py": b"\n"}
