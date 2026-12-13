"""Tests de la lecture de `.claude/kit.toml` (hook_support.py, à l'essai).

Sans fichier, les valeurs du kit ; un fichier invalide est ignoré en entier
(valeurs du kit, aucun contrôle coupé), avec une erreur par défaut trouvé.
"""

from __future__ import annotations

from pathlib import Path

import hook_support as hs
import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "kit.exemple.toml"

MINIMAL = """\
[kit]
schema = 1
commit = "0123456789abcdef0123456789abcdef01234567"
date_import = "01/01/2026"

[projet]
nom = "essai"
"""


def parse(text: str) -> hs.KitSettings:
    return hs.parse_kit_settings(text.encode("utf-8"), Path("kit.toml"))


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "kit.toml"
    path.write_text(text, encoding="utf-8")
    return path


# --- Fichier absent ----------------------------------------------------------------


def test_absent_file_gives_kit_values(tmp_path: Path) -> None:
    settings = hs.load_kit_settings(tmp_path / "kit.toml")
    assert settings == hs.KitSettings(tmp_path / "kit.toml")
    assert (settings.found, settings.errors, settings.disabled) == (False, (), ())
    assert settings.prefix == "projet"
    assert settings.code_folders == ("backend",)
    assert (settings.context_tokens, settings.count_days) == (200_000, 7)
    assert settings.semgrep_rules == ("p/python", "p/django", "p/github-actions")


def test_absent_file_keeps_kit_names_and_every_control(tmp_path: Path) -> None:
    settings = hs.load_kit_settings(tmp_path / "kit.toml")
    assert hs.kit_name("projet-push-guard", settings) == "projet-push-guard"
    assert hs.kit_name("PROJET_STOP_CHECKS", settings) == "PROJET_STOP_CHECKS"
    assert all(hs.control_enabled(name, settings) for name in hs.CONTROLS)


def test_tests_run_with_an_absent_kit_toml() -> None:
    """conftest.py règle KIT_TOML sur un fichier absent : les tests existants
    éprouvent les valeurs du kit, même dans un dépôt qui a son kit.toml."""
    path = hs.kit_toml_path()
    assert not path.exists()
    assert hs.load_kit_settings() == hs.KitSettings(path)


def test_kit_toml_variable_chooses_the_file(tmp_path: Path) -> None:
    assert (
        hs.kit_toml_path({"KIT_TOML": str(tmp_path / "a.toml")}) == tmp_path / "a.toml"
    )
    assert hs.kit_toml_path({}) == hs.KIT_TOML_DEFAULT
    assert hs.kit_toml_path({"KIT_TOML": "  "}) == hs.KIT_TOML_DEFAULT
    assert hs.KIT_TOML_DEFAULT.parts[-2:] == (".claude", "kit.toml")


# --- Fichiers valides --------------------------------------------------------------


# Les deux lignes que l'exemple laisse à remplacer, et des valeurs réelles.
EXAMPLE_TO_FILL = {
    'commit = "' + "0" * 40 + '"': 'commit = "' + "0123456789abcdef" * 2 + '01234567"',
    'date_import = "JJ/MM/AAAA"': 'date_import = "02/12/2026"',
}


def filled_example() -> str:
    """L'exemple, une fois le commit et la date de l'import remplacés."""
    text = EXAMPLE.read_text(encoding="utf-8")
    for old, new in EXAMPLE_TO_FILL.items():
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


def test_example_as_is_is_refused_for_its_two_values_to_fill() -> None:
    """Copié sans rien remplacer, l'exemple est refusé : commit nul, date modèle."""
    settings = hs.load_kit_settings(EXAMPLE)
    assert settings.errors == (
        "[kit] : « commit » nul : noter le commit du kit importé",
        "[kit] : « date_import » : une date réelle, au format JJ/MM/AAAA",
    )


def test_example_is_valid() -> None:
    settings = parse(filled_example())
    assert (settings.found, settings.errors, settings.disabled) == (True, (), ())
    assert settings.project == "exemple"
    assert settings.prefix == "projet"


def test_example_has_no_marker_left() -> None:
    # Repère écrit en deux morceaux : le recomptage des repères du kit
    # (`git grep -c`) ne doit pas compter ce test.
    assert "<" + "à adapter" not in EXAMPLE.read_text(encoding="utf-8")


def test_example_names_every_control() -> None:
    text = EXAMPLE.read_text(encoding="utf-8")
    assert all(f"\n{name} = true" in text for name in hs.CONTROLS)


def test_repository_values_are_read(tmp_path: Path) -> None:
    text = MINIMAL.replace(
        'nom = "essai"',
        'nom = "essai"\nprefixe = "mon-depot"\ndossiers_code = ["src", "services/api"]',
    )
    text += '[seuils]\ncontexte_jetons = 300000\ncomptage_jours = 14\n[ci]\nregles_semgrep = ["p/python"]\n'
    settings = hs.load_kit_settings(write(tmp_path, text))
    assert settings.errors == ()
    assert settings.prefix == "mon-depot"
    assert settings.code_folders == ("src", "services/api")
    assert (settings.context_tokens, settings.count_days) == (300_000, 14)
    assert settings.semgrep_rules == ("p/python",)


def test_thresholds_are_accepted_up_to_their_upper_bound() -> None:
    settings = parse(
        MINIMAL + "[seuils]\ncontexte_jetons = 1000000\ncomptage_jours = 31\n"
    )
    assert settings.errors == ()
    assert (settings.context_tokens, settings.count_days) == (1_000_000, 31)


def test_prefix_renames_kit_names() -> None:
    settings = parse(
        MINIMAL.replace('nom = "essai"', 'nom = "essai"\nprefixe = "mon-depot"')
    )
    assert hs.kit_name("projet-push-guard", settings) == "mon-depot-push-guard"
    assert (
        hs.kit_name("projet-mots-a-masquer.txt", settings)
        == "mon-depot-mots-a-masquer.txt"
    )
    assert hs.kit_name("PROJET_STOP_CHECKS", settings) == "MON_DEPOT_STOP_CHECKS"
    # Un nom qui ne commence pas par le préfixe du kit reste tel quel.
    assert hs.kit_name("suites-de-pr.json", settings) == "suites-de-pr.json"


def test_information_sections_are_free_lists_of_text() -> None:
    text = MINIMAL + (
        '[modules]\nretenus = ["tronc commun"]\nskills_hors_module = ["ecrire-des-tests"]\n'
        'non_retenus = []\n[outils]\npropres_au_depot = [".claude/hooks/tests/test_depot_md.py"]\n'
        '[documents]\nnon_repris = ["docs/outils.md"]\n[squelettes]\nfichiers = []\n'
    )
    assert parse(text).errors == ()


def test_disabled_control_with_risk_is_cut() -> None:
    settings = parse(
        MINIMAL
        + '[controles]\nci = false\nrisque_ci = "aucune CI"\nrappel_skill = true\n'
    )
    assert settings.errors == ()
    assert settings.disabled == (("ci", "aucune CI"),)
    assert not hs.control_enabled("ci", settings)
    assert hs.control_enabled("rappel_skill", settings)


def test_disabled_control_without_risk_is_refused_and_stays_enabled() -> None:
    for controls in (
        "ci = false\n",
        'ci = false\nrisque_ci = ""\n',
        'ci = false\nrisque_ci = "  \\n "\n',
    ):
        settings = parse(MINIMAL + "[controles]\n" + controls)
        assert settings.errors == (
            "[controles] : « ci » est coupé sans ligne « risque_ci » remplie : il reste actif",
        ), controls
        assert settings.disabled == ()
        assert hs.control_enabled("ci", settings)


def test_one_error_invalidates_the_whole_file() -> None:
    """Un contrôle bien coupé ne l'est pas si une autre ligne est fausse, et les
    valeurs du dépôt ne s'appliquent pas."""
    text = MINIMAL.replace('nom = "essai"', 'nom = "essai"\nprefixe = "autre"')
    settings = parse(
        text
        + '[controles]\nrappel_skill = false\nrisque_rappel_skill = "a"\nci = false\n'
    )
    assert len(settings.errors) == 1
    assert settings.disabled == ()
    assert settings.prefix == "projet"
    assert hs.control_enabled("rappel_skill", settings)


def test_unknown_control_name_in_code_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="contrôle inconnu"):
        hs.control_enabled("garde_des_envois", hs.KitSettings(Path("kit.toml")))


# --- Refus -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "error"),
    [
        pytest.param("[kit\nschema = 1\n", "syntaxe TOML fausse", id="syntaxe-fausse"),
        pytest.param("", "fichier vide", id="fichier-vide"),
        pytest.param(" \n\n", "fichier vide", id="fichier-blanc"),
        pytest.param(
            MINIMAL + "[controles]\ngarde_des_envois = false\n",
            "contrôle inconnu « garde_des_envois »",
            id="controle-inconnu",
        ),
        pytest.param(
            MINIMAL.replace('nom = "essai"', 'nom = "essai"\nprefixe = "Mon Projet"'),
            "« prefixe » refusé",
            id="prefixe-refuse",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\nprefixe = "' + "a" * 32 + '"'
            ),
            "« prefixe » refusé",
            id="prefixe-trop-long",
        ),
        pytest.param(
            MINIMAL + '[controles]\nrisque_ci = "x"\n',
            "« risque_ci » sans « ci »",
            id="risque-sans-controle",
        ),
        pytest.param(
            MINIMAL + '[controles]\nrisque_garde = "x"\n',
            "« risque_garde » : contrôle inconnu",
            id="risque-controle-inconnu",
        ),
        pytest.param(
            MINIMAL + '[controles]\nci = "non"\n',
            "« ci » vaut true ou false",
            id="controle-pas-booleen",
        ),
        pytest.param(
            MINIMAL + "[reglages]\nx = 1\n",
            "rubrique inconnue « [reglages] »",
            id="rubrique-inconnue",
        ),
        pytest.param(
            MINIMAL.replace('nom = "essai"', 'nom = "essai"\nprefix = "x"'),
            "[projet] : clé inconnue « prefix »",
            id="cle-inconnue",
        ),
        pytest.param(
            MINIMAL.replace("schema = 1", "schema = 2"),
            "version inconnue",
            id="schema-inconnu",
        ),
        pytest.param(
            MINIMAL.replace("schema = 1\n", ""), "« schema » manque", id="schema-absent"
        ),
        pytest.param(
            MINIMAL.replace("0123456789abcdef", "xyz", 1),
            "« commit »",
            id="commit-faux",
        ),
        pytest.param(
            MINIMAL.replace("0123456789abcdef" * 2 + "01234567", "0" * 40),
            "« commit » nul",
            id="commit-nul",
        ),
        pytest.param(
            MINIMAL.replace("01/01/2026", "JJ/MM/AAAA"),
            "« date_import » : une date réelle",
            id="date-modele",
        ),
        pytest.param(
            MINIMAL.replace("01/01/2026", "2026-01-01"),
            "« date_import » : une date réelle",
            id="date-autre-format",
        ),
        pytest.param(
            MINIMAL.replace("01/01/2026", "31/02/2026"),
            "« date_import » : une date réelle",
            id="date-impossible",
        ),
        pytest.param(
            MINIMAL.replace("01/01/2026", "01/01/\uff12\uff10\uff12\uff16"),
            "« date_import » : une date réelle",
            id="date-chiffres-non-ascii",
        ),
        pytest.param(
            MINIMAL.replace('"01/01/2026"', "2026-01-01"),
            "« date_import » doit être un texte entre guillemets",
            id="date-toml-native",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\ndossiers_code = [" backend"]'
            ),
            "sans espace au bord ni caractère de contrôle",
            id="dossier-espace-au-bord",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\ndossiers_code = ["backend "]'
            ),
            "sans espace au bord ni caractère de contrôle",
            id="dossier-espace-a-la-fin",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\ndossiers_code = ["a\\u0000b"]'
            ),
            "sans espace au bord ni caractère de contrôle",
            id="dossier-caractere-de-controle",
        ),
        pytest.param(
            MINIMAL.replace("schema = 1", "schema = 1.0"),
            "version inconnue",
            id="schema-flottant",
        ),
        pytest.param(
            "a = " + "[" * 30_000,
            "fichier trop imbriqué",
            id="tableaux-trop-imbriques",
        ),
        pytest.param(
            "a = " + "{ b = " * 5_000,
            "fichier trop imbriqué",
            id="tables-trop-imbriquees",
        ),
        pytest.param(
            MINIMAL + "[seuils]\ncontexte_jetons = 1" + "0" * 5_000 + "\n",
            "valeur illisible",
            id="entier-trop-long",
        ),
        pytest.param(
            "\ufeff" + MINIMAL,
            "sans BOM",
            id="marque-d-ordre",
        ),
        pytest.param(
            MINIMAL.replace('[projet]\nnom = "essai"\n', ""),
            "rubrique [projet] manquante",
            id="projet-absent",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\ndossiers_code = ["../ailleurs"]'
            ),
            "sans « .. »",
            id="dossier-hors-depot",
        ),
        pytest.param(
            MINIMAL.replace(
                'nom = "essai"', 'nom = "essai"\ndossiers_code = ["C:/code"]'
            ),
            "sans « .. »",
            id="dossier-absolu",
        ),
        pytest.param(
            MINIMAL.replace('nom = "essai"', 'nom = "essai"\ndossiers_code = []'),
            "liste de textes non vide",
            id="dossiers-vides",
        ),
        pytest.param(
            MINIMAL + "[seuils]\ncontexte_jetons = 0\n",
            "entier d'au moins 1",
            id="seuil-nul",
        ),
        pytest.param(
            MINIMAL + "[seuils]\ncomptage_jours = true\n",
            "entier d'au moins 1",
            id="seuil-booleen",
        ),
        pytest.param(
            MINIMAL + '[ci]\nregles_semgrep = ["p/python", "--config=x"]\n',
            "p/<nom>",
            id="regle-semgrep-fausse",
        ),
        pytest.param(
            MINIMAL + "[ci]\nregles_semgrep = []\n",
            "liste de textes non vide",
            id="regles-semgrep-vides",
        ),
        # Seuil démesuré : l'avertissement ou le rappel ne viendrait jamais,
        # comme coupé sans ligne de risque (revue de sécurité de la pile).
        pytest.param(
            MINIMAL + "[seuils]\ncontexte_jetons = 1000001\n",
            "« contexte_jetons » : 1 000 000 au plus",
            id="seuil-contexte-trop-grand",
        ),
        pytest.param(
            MINIMAL + "[seuils]\ncomptage_jours = 32\n",
            "« comptage_jours » : 31 au plus",
            id="seuil-comptage-trop-grand",
        ),
        pytest.param(
            MINIMAL + "[modules]\nretenus = 3\n",
            "[modules] : « retenus » doit être une liste de textes",
            id="information-mal-typee",
        ),
    ],
)
def test_invalid_file_is_refused_with_kit_values(text: str, error: str) -> None:
    settings = parse(text)
    assert settings.found
    assert any(error in line for line in settings.errors), settings.errors
    assert settings._replace(
        path=Path("kit.toml"), found=False, errors=()
    ) == hs.KitSettings(Path("kit.toml"))


def test_too_big_file_is_refused(tmp_path: Path) -> None:
    path = write(tmp_path, MINIMAL + "# " + "x" * hs.KIT_TOML_MAX_BYTES + "\n")
    assert hs.load_kit_settings(path).errors == ("fichier de plus de 64 Ko",)


def test_file_not_in_utf8_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "kit.toml"
    path.write_bytes(MINIMAL.replace("essai", "\xe9t\xe9").encode("latin-1"))
    assert hs.load_kit_settings(path).errors == ("fichier illisible : pas en UTF-8",)


def test_unreadable_file_is_refused(tmp_path: Path) -> None:
    # Un dossier à la place du fichier : illisible, sans être absent.
    (tmp_path / "kit.toml").mkdir()
    settings = hs.load_kit_settings(tmp_path / "kit.toml")
    assert settings.found
    assert settings.errors[0].startswith("fichier illisible")


def test_several_errors_give_one_line_each() -> None:
    settings = parse(
        MINIMAL.replace("schema = 1", "schema = 2")
        + "[controles]\nci = false\nfoo = true\n"
    )
    assert len(settings.errors) == 3


def test_text_from_the_file_is_made_safe_in_errors() -> None:
    settings = parse(MINIMAL + '[controles]\n"ligne\\nsuivante" = true\n')
    (error,) = settings.errors
    assert "\n" not in error


def test_shown_text_keeps_one_short_printable_line() -> None:
    assert (
        hs.shown_text("un\nrisque\t sur\r\nplusieurs   lignes")
        == "un risque sur plusieurs lignes"
    )
    assert hs.shown_text("a\x1b[31mb") == "a [31mb"
    assert hs.shown_text("x" * 400) == "x" * 300 + "…"
    assert (
        hs.shown_text("D'Arcy, « accents » et tirets – oui")
        == "D'Arcy, « accents » et tirets – oui"
    )
