"""Tests du lecteur de `.claude/kit.toml` des scripts (kit_values.py, à l'essai).

Sans fichier, les valeurs du kit ; un fichier invalide fait refuser chaque
script sans rien écrire. Le lecteur juge le fichier comme celui des hooks
(`.claude/hooks/hook_support.py`), dont il recopie les règles.
"""

from __future__ import annotations

import importlib.util
import inspect
from pathlib import Path
from types import ModuleType

import count_tokens as ct
import export_conversations as ec
import kit_values as kv
import measure_reads as mr
import merge_archives as ma
import pytest
import redaction
from conftest import commit_file, git
from stack_check import Repository, StackCheckError

EXAMPLE = Path(__file__).resolve().parents[3] / "kit.exemple.toml"
HOOK_SUPPORT = Path(__file__).resolve().parents[3] / "hooks" / "hook_support.py"

VALID = """\
[kit]
schema = 1
commit = "0123456789abcdef0123456789abcdef01234567"
date_import = "01/01/2026"

[projet]
nom = "essai"
"""
PREFIXED = VALID.replace('nom = "essai"', 'nom = "essai"\nprefixe = "mon-depot"')

# Cas de refus, les mêmes que ceux des hooks (tests/test_kit_settings.py côté hooks).
INVALID = {
    "syntaxe-fausse": "[kit\nschema = 1\n",
    "fichier-vide": "",
    "controle-inconnu": VALID + "[controles]\ngarde_des_envois = false\n",
    "controle-coupe-sans-risque": VALID + "[controles]\nci = false\n",
    "risque-sans-controle": VALID + '[controles]\nrisque_ci = "x"\n',
    "prefixe-refuse": VALID.replace(
        'nom = "essai"', 'nom = "essai"\nprefixe = "Mon Projet"'
    ),
    "rubrique-inconnue": VALID + "[reglages]\nx = 1\n",
    "schema-inconnu": VALID.replace("schema = 1", "schema = 2"),
    "dossier-hors-depot": VALID.replace(
        'nom = "essai"', 'nom = "essai"\ndossiers_code = ["../ailleurs"]'
    ),
    "seuil-nul": VALID + "[seuils]\ncontexte_jetons = 0\n",
    "regle-semgrep-fausse": VALID + '[ci]\nregles_semgrep = ["--config=x"]\n',
    "commit-nul": VALID.replace("0123456789abcdef" * 2 + "01234567", "0" * 40),
    "date-modele": VALID.replace("01/01/2026", "JJ/MM/AAAA"),
    "date-autre-format": VALID.replace("01/01/2026", "2026-01-01"),
    "schema-flottant": VALID.replace("schema = 1", "schema = 1.0"),
    "tableaux-trop-imbriques": "a = " + "[" * 30_000,
    "tables-trop-imbriquees": "a = " + "{ b = " * 5_000,
    "entier-trop-long": VALID + "[seuils]\ncontexte_jetons = 1" + "0" * 5_000 + "\n",
    "marque-d-ordre": "\ufeff" + VALID,
    "date-toml-native": VALID.replace('"01/01/2026"', "2026-01-01"),
    "dossier-espace-au-bord": VALID.replace(
        'nom = "essai"', 'nom = "essai"\ndossiers_code = [" backend"]'
    ),
    "dossier-caractere-de-controle": VALID.replace(
        'nom = "essai"', 'nom = "essai"\ndossiers_code = ["a\\u0000b"]'
    ),
}


@pytest.fixture
def kit_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un kit.toml fabriqué, désigné par KIT_TOML (vide : à écrire par le test)."""
    path = tmp_path / "kit-essai.toml"
    monkeypatch.setenv("KIT_TOML", str(path))
    return path


def hook_support() -> ModuleType:
    """Le lecteur des hooks, chargé par son chemin : ce test vérifie que les
    deux lecteurs jugent pareil. Sans les hooks dans ce dépôt, test sauté."""
    if not HOOK_SUPPORT.is_file():
        pytest.skip("pas de .claude/hooks/hook_support.py dans ce dépôt")
    spec = importlib.util.spec_from_file_location(
        "hook_support_pour_test", HOOK_SUPPORT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- Lecture -------------------------------------------------------------------------------


def test_absent_file_gives_kit_values(tmp_path: Path) -> None:
    assert kv.load_kit_values(tmp_path / "kit.toml") == kv.KitValues()
    assert kv.KitValues() == kv.KitValues(False, "projet", ("backend",))


def test_tests_run_with_an_absent_kit_toml() -> None:
    """conftest.py règle KIT_TOML sur un fichier absent : les tests éprouvent
    les valeurs du kit, même dans un dépôt qui a son kit.toml."""
    assert not kv.kit_toml_path().exists()
    assert kv.load_kit_values() == kv.KitValues()


def test_default_file_is_claude_kit_toml() -> None:
    assert kv.KIT_TOML_DEFAULT.parts[-2:] == (".claude", "kit.toml")
    assert kv.KIT_TOML_DEFAULT == EXAMPLE.parent / "kit.toml"


def filled_example() -> bytes:
    """L'exemple, une fois le commit et la date de l'import remplacés (il les
    laisse à remplacer, et la validation les refuse tels quels)."""
    text = EXAMPLE.read_text(encoding="utf-8")
    for old, new in {
        'commit = "' + "0" * 40 + '"': 'commit = "'
        + "0123456789abcdef" * 2
        + '01234567"',
        'date_import = "JJ/MM/AAAA"': 'date_import = "02/12/2026"',
    }.items():
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text.encode("utf-8")


def test_example_as_is_is_refused_like_the_hooks_do() -> None:
    with pytest.raises(kv.KitValuesError) as refused:
        kv.load_kit_values(EXAMPLE)
    assert "« commit » nul" in str(refused.value)
    assert "« date_import » : une date réelle" in str(refused.value)


def test_example_gives_the_same_values_as_the_hooks() -> None:
    values = kv.parse_kit_values(filled_example())
    settings = hook_support().parse_kit_settings(filled_example(), Path("kit.toml"))
    assert values == kv.KitValues(True, settings.prefix, settings.code_folders)
    assert settings.errors == ()


def test_repository_values_are_read() -> None:
    text = PREFIXED.replace(
        'prefixe = "mon-depot"', 'prefixe = "mon-depot"\ndossiers_code = ["src"]'
    )
    assert kv.parse_kit_values(text.encode()) == kv.KitValues(
        True, "mon-depot", ("src",)
    )


@pytest.mark.parametrize("case", sorted(INVALID))
def test_invalid_file_is_refused_and_nothing_is_written(case: str) -> None:
    with pytest.raises(kv.KitValuesError) as refused:
        kv.parse_kit_values(INVALID[case].encode())
    message = str(refused.value)
    assert message.startswith(".claude/kit.toml invalide : ")
    assert message.endswith("Rien n'a été écrit.")
    assert "\n" not in message


def test_refusal_does_not_send_to_the_hooks() -> None:
    """Un dépôt peut prendre ce skill seul : le message ne renvoie ni aux
    hooks ni à un document du kit qu'il n'a peut-être pas."""
    with pytest.raises(kv.KitValuesError) as refused:
        kv.parse_kit_values(b"")
    assert ".claude/hooks" not in str(refused.value)
    assert "docs/" not in str(refused.value)
    assert "Le corriger d'après ces erreurs." in str(refused.value)


@pytest.mark.parametrize(
    ("case", "error"),
    [
        ("tableaux-trop-imbriques", "fichier trop imbriqué"),
        ("tables-trop-imbriquees", "fichier trop imbriqué"),
        ("marque-d-ordre", "sans BOM"),
        ("commit-nul", "« commit » nul"),
        ("date-modele", "« date_import » : une date réelle"),
        ("schema-flottant", "version inconnue"),
        ("date-toml-native", "doit être un texte entre guillemets"),
        ("dossier-espace-au-bord", "sans espace au bord"),
        ("dossier-caractere-de-controle", "ni caractère de contrôle"),
    ],
)
def test_refusal_names_the_cause(case: str, error: str) -> None:
    with pytest.raises(kv.KitValuesError) as refused:
        kv.parse_kit_values(INVALID[case].encode())
    assert error in str(refused.value)


@pytest.mark.parametrize("case", sorted(INVALID))
def test_both_readers_refuse_the_same_files(case: str) -> None:
    settings = hook_support().parse_kit_settings(
        INVALID[case].encode(), Path("kit.toml")
    )
    assert settings.errors
    with pytest.raises(kv.KitValuesError) as refused:
        kv.parse_kit_values(INVALID[case].encode())
    for error in settings.errors:
        assert error in str(refused.value)


def test_rules_are_copied_word_for_word_from_the_hooks() -> None:
    """Les règles du fichier sont recopiées de hook_support.py, sans écart."""
    hooks = hook_support()
    for name in (
        "_check_document",
        "_check_kit",
        "_is_import_date",
        "_check_project",
        "_check_thresholds",
        "_check_ci",
        "_check_controls",
        "_check_information",
        "_unknown_keys",
        "_is_relative_folder",
        "_is_text_list",
        "_is_count",
        "shown_text",
    ):
        assert inspect.getsource(getattr(kv, name)) == inspect.getsource(
            getattr(hooks, name)
        ), name
    for name in (
        "PREFIX_PATTERN",
        "COMMIT_PATTERN",
        "NULL_COMMIT",
        "IMPORT_DATE_PATTERN",
        "BOM",
        "BOM_ERROR",
        "SEMGREP_RULE_PATTERN",
        "CONTROLS",
        "KNOWN_SECTIONS",
    ):
        assert getattr(kv, name) == getattr(hooks, name), name


def test_unreadable_file_is_refused(tmp_path: Path) -> None:
    (tmp_path / "kit.toml").mkdir()
    with pytest.raises(kv.KitValuesError, match="fichier illisible"):
        kv.load_kit_values(tmp_path / "kit.toml")


def test_too_big_file_is_refused() -> None:
    with pytest.raises(kv.KitValuesError, match="64 Ko"):
        kv.parse_kit_values((VALID + "#" + "x" * kv.KIT_TOML_MAX_BYTES).encode())


# --- Le préfixe des noms -------------------------------------------------------------------


def test_prefix_renames_every_script_name(kit_toml: Path) -> None:
    before = (
        redaction.mask_file().name,
        ct.personal_sources_file().name,
        ct.count_marker().parent.name,
        ma.driver_name(),
    )
    assert before == (
        "projet-mots-a-masquer.txt",
        "projet-dossiers-de-conversations.txt",
        "projet-comptage-jetons",
        "projet-archives",
    )
    kit_toml.write_text(PREFIXED, encoding="utf-8")
    assert (
        redaction.mask_file().name,
        ct.personal_sources_file().name,
        ct.count_marker().parent.name,
        ma.driver_name(),
    ) == (
        "mon-depot-mots-a-masquer.txt",
        "mon-depot-dossiers-de-conversations.txt",
        "mon-depot-comptage-jetons",
        "mon-depot-archives",
    )
    assert ct.count_marker().parts[-3:] == (
        ".cache",
        "mon-depot-comptage-jetons",
        "dernier-comptage.json",
    )
    assert kv.kit_name("suites-de-pr.json") == "suites-de-pr.json"


def test_driver_check_uses_the_prefixed_name(
    kit_toml: Path, tmp_path: Path, isolated_git: None
) -> None:
    """Un dépôt au préfixe « mon-depot » attend le pilote « mon-depot-archives » :
    la déclaration du nom du kit ne suffit plus, et la commande donnée porte le
    nouveau nom."""
    repo = tmp_path / "Depot"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "base")
    commit_file(
        repo,
        Path(".gitattributes"),
        "docs/archives/conversations/*.md merge=mon-depot-archives\n"
        "docs/consommation-ia/*.csv merge=mon-depot-archives\n",
    )
    git(repo, "config", "merge.mon-depot-archives.driver", ma.DRIVER_COMMAND)
    found = Repository.find(repo)
    assert found is not None
    assert (
        ma.archive_driver_problem(found) is not None
    )  # sans kit.toml : projet-archives
    kit_toml.write_text(PREFIXED, encoding="utf-8")
    assert ma.archive_driver_problem(found) is None
    git(repo, "config", "--unset", "merge.mon-depot-archives.driver")
    problem = ma.archive_driver_problem(found)
    assert problem is not None
    assert "git config merge.mon-depot-archives.driver" in problem


# --- Refus des scripts sur un fichier invalide ---------------------------------------------


def test_count_refuses_an_invalid_kit_toml_and_writes_nothing(
    kit_toml: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kit_toml.write_text(INVALID["controle-coupe-sans-risque"], encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    sources = tmp_path / "conversations"
    sources.mkdir()
    code = ct.main(
        ["--member", "Camille", "--dir", str(docs), "--source", str(sources)]
    )
    assert code == 1
    assert "Rien n'a été écrit." in capsys.readouterr().err
    assert list(docs.iterdir()) == []


def test_export_refuses_an_invalid_kit_toml_and_writes_nothing(
    kit_toml: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kit_toml.write_text(INVALID["syntaxe-fausse"], encoding="utf-8")
    sources = tmp_path / "conversations"
    sources.mkdir()
    dest = tmp_path / "archives"
    code = ec.main(
        ["--member", "Camille", "--dest", str(dest), "--source", str(sources)]
    )
    assert code == 1
    assert "kit.toml invalide" in capsys.readouterr().err
    assert not dest.exists()


def test_archive_target_check_refuses_an_invalid_kit_toml(
    kit_toml: Path, tmp_path: Path
) -> None:
    kit_toml.write_text(INVALID["prefixe-refuse"], encoding="utf-8")
    with pytest.raises(StackCheckError, match="Rien n'a été écrit"):
        ma.check_archive_target(tmp_path)


def test_measure_refuses_an_invalid_kit_toml(
    kit_toml: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kit_toml.write_text(INVALID["fichier-vide"], encoding="utf-8")
    sources = tmp_path / "conversations"
    sources.mkdir()
    assert mr.main(["--source", str(sources)]) == 1
    assert "fichier vide" in capsys.readouterr().err
