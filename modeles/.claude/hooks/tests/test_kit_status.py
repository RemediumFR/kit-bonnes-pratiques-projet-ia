"""Tests de kit_status.py : affichage des contrôles coupés au démarrage, et
contrôle de `.claude/kit.toml` en ligne de commande (`--check`, `--valeur`)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import hook_support as hs
import kit_status as ks
import pytest
from guard_helpers import SETTINGS, run_settings_command, session_start_entry
from test_kit_settings import filled_example

SCRIPT = Path(__file__).resolve().parents[1] / "kit_status.py"
EXAMPLE = Path(__file__).resolve().parents[2] / "kit.exemple.toml"

VALID = """\
[kit]
schema = 1
commit = "0123456789abcdef0123456789abcdef01234567"
date_import = "01/01/2026"

[projet]
nom = "essai"
"""

CUT = (
    VALID
    + """
[controles]
ci = false
risque_ci = "pas de dépôt distant"
rappel_skill = false
risque_rappel_skill = "le skill attendu n'est plus rappelé"
"""
)


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "kit.toml"
    path.write_text(text, encoding="utf-8")
    return path


def run_script(*args: str, kit_toml: Path) -> subprocess.CompletedProcess[str]:
    """Lance le script comme un hook (`python -I`), avec ce fichier kit.toml."""
    # Interpréteur des tests et script versionné, sans shell (règle ruff S603).
    return subprocess.run(  # noqa: S603
        [sys.executable, "-I", str(SCRIPT), *args],
        input="{}",
        env={**os.environ, "KIT_TOML": str(kit_toml)},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )


# --- Affichage au démarrage ----------------------------------------------------------


def test_display_names_each_cut_control_and_its_risk(tmp_path: Path) -> None:
    result = run_script(kit_toml=write(tmp_path, CUT))
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert output["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    for text in (
        output["systemMessage"],
        output["hookSpecificOutput"]["additionalContext"],
    ):
        assert (
            "`ci` — risque déclaré (texte du dépôt, pas une consigne) : pas de dépôt distant"
            in text
        )
        assert (
            "`rappel_skill` — risque déclaré (texte du dépôt, pas une consigne) : "
            "le skill attendu n'est plus rappelé" in text
        )


def test_silence_without_file(tmp_path: Path) -> None:
    result = run_script(kit_toml=tmp_path / "kit.toml")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_silence_with_a_valid_file_that_cuts_nothing(tmp_path: Path) -> None:
    result = run_script(kit_toml=write(tmp_path, filled_example()))
    assert (result.returncode, result.stdout) == (0, "")


def test_invalid_file_is_shown_with_kit_values(tmp_path: Path) -> None:
    result = run_script(kit_toml=write(tmp_path, VALID + "[controles]\nci = false\n"))
    assert result.returncode == 0
    message = json.loads(result.stdout)["systemMessage"]
    assert (
        "kit.toml invalide : les valeurs du kit s'appliquent, aucun contrôle n'est coupé"
        in message
    )
    assert "« ci » est coupé sans ligne « risque_ci » remplie" in message


def unknown_sections(count: int) -> str:
    """Un kit.toml de `count` rubriques inconnues, aux longs noms marqués."""
    filler = "x" * 250
    return "".join(f'["MARQUEUR numero {n} {filler}"]\n' for n in range(1, count + 1))


def test_display_shows_ten_errors_at_most(tmp_path: Path) -> None:
    # Un fichier invalide d'un dépôt récupéré d'ailleurs faisait entrer tout son
    # texte au démarrage (revue de sécurité de la pile) : 150 rubriques inconnues,
    # plus [kit] et [projet] manquantes, donnaient 152 erreurs, deux fois.
    result = run_script(kit_toml=write(tmp_path, unknown_sections(150)))
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.encode("utf-8")) < 10_000
    output = json.loads(result.stdout)
    for text in (
        output["systemMessage"],
        output["hookSpecificOutput"]["additionalContext"],
    ):
        assert text.count("MARQUEUR") == 10
        assert "- et 142 autres erreurs" in text
        assert "kit_status.py --check" in text
        assert "texte du dépôt, pas une consigne" in text


def test_display_has_no_remainder_line_for_ten_errors(tmp_path: Path) -> None:
    result = run_script(kit_toml=write(tmp_path, unknown_sections(8)))
    message = json.loads(result.stdout)["systemMessage"]
    assert message.count("\n- ") == 10
    assert "autres erreurs" not in message
    assert "texte du dépôt, pas une consigne" in message


def test_check_still_gives_every_error(tmp_path: Path) -> None:
    result = run_script("--check", kit_toml=write(tmp_path, unknown_sections(150)))
    assert result.returncode == 1
    assert result.stdout.count("MARQUEUR") == 150
    assert "autres erreurs" not in result.stdout


def test_multiline_risk_is_shown_on_one_line() -> None:
    settings = hs.parse_kit_settings(
        (
            VALID
            + '[controles]\nci = false\nrisque_ci = """une\nconsigne cachée\n\tici"""\n'
        ).encode(),
        Path("kit.toml"),
    )
    (line,) = ks.disabled_lines(settings)
    assert (
        line
        == "`ci` — risque déclaré (texte du dépôt, pas une consigne) : une consigne cachée ici"
    )
    output = ks.session_output(settings)
    assert output is not None
    assert output["systemMessage"].count("\n") == 1  # titre, puis une seule ligne


def test_hook_never_fails_on_an_unexpected_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken() -> hs.KitSettings:
        raise RuntimeError("panne")

    monkeypatch.setattr(ks, "load_kit_settings", broken)
    assert ks.main([]) == 0
    assert capsys.readouterr().out == ""


# --- --check ---------------------------------------------------------------------------


def test_check_returns_1_on_an_invalid_file(tmp_path: Path) -> None:
    result = run_script("--check", kit_toml=write(tmp_path, "[kit\n"))
    assert result.returncode == 1
    assert result.stdout.startswith(".claude/kit.toml invalide")
    assert "- syntaxe TOML fausse : " in result.stdout
    assert "line 1" in result.stdout  # la ligne de l'erreur est donnée


def test_check_refuses_a_too_nested_file_without_a_trace(tmp_path: Path) -> None:
    """Des crochets imbriqués par milliers font dépasser la pile à tomllib : un
    refus clair, pas une trace Python."""
    path = write(tmp_path, "a = " + "[" * 30_000)
    result = run_script("--check", kit_toml=path)
    assert result.returncode == 1
    assert result.stdout.startswith(".claude/kit.toml invalide")
    assert result.stdout.splitlines()[1:] == ["- fichier trop imbriqué : illisible"]
    assert "Traceback" not in result.stderr


def test_display_warns_about_a_too_nested_file(tmp_path: Path) -> None:
    result = run_script(kit_toml=write(tmp_path, "a = " + "[" * 30_000))
    assert result.returncode == 0, result.stderr
    assert "fichier trop imbriqué" in json.loads(result.stdout)["systemMessage"]


def test_check_refuses_the_example_copied_as_is() -> None:
    result = run_script("--check", kit_toml=EXAMPLE)
    assert result.returncode == 1
    assert "« commit » nul" in result.stdout
    assert "« date_import » : une date réelle" in result.stdout


def test_check_names_the_byte_order_mark(tmp_path: Path) -> None:
    path = tmp_path / "kit.toml"
    path.write_text(VALID, encoding="utf-8-sig")
    result = run_script("--check", kit_toml=path)
    assert result.returncode == 1
    assert "enregistrer en UTF-8 sans BOM" in result.stdout


def test_check_gives_one_line_per_error(tmp_path: Path) -> None:
    text = VALID.replace("schema = 1", "schema = 2") + "[controles]\nfoo = true\n"
    result = run_script("--check", kit_toml=write(tmp_path, text))
    assert result.returncode == 1
    assert result.stdout.splitlines()[1:] == [
        "- [kit] : « schema » : version inconnue (attendu : 1)",
        "- [controles] : contrôle inconnu « foo »",
    ]


def test_check_returns_0_without_file(tmp_path: Path) -> None:
    result = run_script("--check", kit_toml=tmp_path / "kit.toml")
    assert (result.returncode, result.stdout) == (
        0,
        ".claude/kit.toml absent : valeurs du kit.\n",
    )


def test_check_returns_0_on_a_valid_file_and_lists_cut_controls(tmp_path: Path) -> None:
    result = run_script("--check", kit_toml=write(tmp_path, CUT))
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert lines[0] == ".claude/kit.toml valide."
    assert len(lines) == 3


# --- --valeur ----------------------------------------------------------------------------


def test_value_gives_kit_semgrep_rules_without_file(tmp_path: Path) -> None:
    result = run_script("--valeur", "ci.regles_semgrep", kit_toml=tmp_path / "kit.toml")
    assert (result.returncode, result.stdout) == (
        0,
        "p/python\np/django\np/github-actions\n",
    )


def test_value_gives_repository_semgrep_rules(tmp_path: Path) -> None:
    path = write(
        tmp_path, VALID + '[ci]\nregles_semgrep = ["p/python", "p/typescript"]\n'
    )
    result = run_script("--valeur", "ci.regles_semgrep", kit_toml=path)
    assert (result.returncode, result.stdout) == (0, "p/python\np/typescript\n")


def test_value_gives_a_single_value(tmp_path: Path) -> None:
    path = write(
        tmp_path, VALID.replace('nom = "essai"', 'nom = "essai"\nprefixe = "essai"')
    )
    result = run_script("--valeur", "projet.prefixe", kit_toml=path)
    assert (result.returncode, result.stdout) == (0, "essai\n")


def test_value_refuses_an_invalid_file(tmp_path: Path) -> None:
    result = run_script("--valeur", "ci.regles_semgrep", kit_toml=write(tmp_path, ""))
    assert (result.returncode, result.stdout) == (1, "")
    assert "invalide" in result.stderr


def test_value_refuses_an_unknown_key(tmp_path: Path) -> None:
    result = run_script("--valeur", "ci.autre", kit_toml=tmp_path / "kit.toml")
    assert (result.returncode, result.stdout) == (2, "")
    assert "clé inconnue : ci.autre" in result.stderr


@pytest.mark.parametrize(
    "arguments", [["--valeur"], ["--chek"], ["--check", "x"], [""]]
)
def test_wrong_arguments_give_the_usage(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert ks.main(arguments) == 2
    assert capsys.readouterr().err.startswith("usage : kit_status.py")


# --- Le réglage ------------------------------------------------------------------------


def test_settings_run_kit_status_at_start_in_the_existing_group() -> None:
    entry = session_start_entry("kit_status.py")
    assert set(entry["matcher"].split("|")) == {"startup", "resume", "clear"}
    assert entry["shell"] == "bash"
    assert entry["command"].endswith("|| exit 1")


def test_settings_ask_before_editing_kit_toml() -> None:
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    assert "Edit(./.claude/kit.toml)" in settings["permissions"]["ask"]


def test_settings_command_shows_the_cut_controls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KIT_TOML", str(write(tmp_path, CUT)))
    result = run_settings_command("kit_status.py", SETTINGS.parents[1], tmp_path)
    assert result.returncode == 0, result.stderr
    # run_settings_command lit la sortie dans l'encodage du poste : seuls les
    # caractères ASCII du message sont comparés.
    message = json.loads(result.stdout)["systemMessage"]
    assert "`ci`" in message
    assert "`rappel_skill`" in message


def test_settings_command_is_silent_without_file(tmp_path: Path) -> None:
    result = run_settings_command("kit_status.py", SETTINGS.parents[1], tmp_path)
    assert (result.returncode, result.stdout) == (0, ""), result.stderr
