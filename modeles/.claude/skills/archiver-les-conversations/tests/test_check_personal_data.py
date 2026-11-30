"""Tests de la recherche de données personnelles dans les archives, sur des
fichiers fictifs."""

from __future__ import annotations

from pathlib import Path

import check_personal_data as cpd
import pytest


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def known(tmp_path: Path) -> Path:
    """Liste de valeurs fictives connues, au format du fichier du skill."""
    return write(
        tmp_path / "valeurs-ignorees.txt",
        "# Une valeur par ligne, avec sa source.\n"
        "\n"
        "Madame Durand  # tests/clients/test_client_api.py\n"
        "04 49 35 44 30  # validé par Camille le 14/11/2026\n"
        "connu@fictif.fr\n",
    )


def run(files: list[Path], known: Path) -> int:
    return cpd.main([*map(str, files), "--known", str(known)])


@pytest.mark.parametrize(
    ("value", "kind"),
    [
        ("inconnu@fournisseur.fr", "e-mail"),
        ("06 12 34 56 78", "téléphone"),
        ("+33 6 12 34 56 78", "téléphone"),
        ("FR76 3000 6000 0112 3456 7890 189", "IBAN"),
        ("Monsieur Lefèvre", "civilité suivie d'un nom"),
        ("Mme Dubois-Martin", "civilité suivie d'un nom"),
    ],
)
def test_unknown_personal_data_is_reported_with_its_place(
    tmp_path: Path,
    known: Path,
    value: str,
    kind: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    archive = write(tmp_path / "archive.md", f"Bonjour.\nVoici : {value} fin.\n")

    assert run([archive], known) == 1

    output = capsys.readouterr().out
    assert f"{archive}:2" in output
    assert kind in output
    assert value in output


def test_known_values_are_ignored_whatever_the_case_and_spacing(
    tmp_path: Path, known: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    archive = write(
        tmp_path / "archive.md",
        "MADAME DURAND a appelé du 0449354430 ; écrire à Connu@Fictif.fr.\n",
    )

    assert run([archive], known) == 0

    assert "Madame Durand" not in capsys.readouterr().out.replace("MADAME", "")


@pytest.mark.parametrize(
    "address",
    [
        "camille@example.com",
        "a@example.org",
        "b@sous.example.net",
        "c@poste.test",
        "d@entreprise.example",
        "e@rien.invalid",
    ],
)
def test_addresses_reserved_for_examples_are_ignored(
    tmp_path: Path, known: Path, address: str
) -> None:
    archive = write(tmp_path / "archive.md", f"Adresse : {address}\n")

    assert run([archive], known) == 0


def test_comments_and_blank_lines_of_the_list_ignore_nothing(
    tmp_path: Path, known: Path
) -> None:
    # « source » figure dans un commentaire de la liste : il ne doit pas devenir
    # une valeur connue.
    archive = write(tmp_path / "archive.md", "Écrire à source@fournisseur.fr\n")

    assert run([archive], known) == 1


def test_a_folder_is_searched_through_its_markdown_files(
    tmp_path: Path, known: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "archives"
    folder.mkdir()
    write(folder / "a.md", "Rien à signaler.\n")
    write(folder / "b.md", "Mme Lefèvre\n")
    write(folder / "c.txt", "Mme Ignorée\n")

    assert run([folder], known) == 1

    output = capsys.readouterr().out
    assert "Lefèvre" in output
    assert "Ignorée" not in output


def test_missing_list_is_an_error(tmp_path: Path) -> None:
    archive = write(tmp_path / "archive.md", "Rien.\n")

    assert run([archive], tmp_path / "absente.txt") == 2


def test_the_project_list_has_a_source_for_every_value() -> None:
    # Règle du skill : chaque valeur dit d'où elle vient (données de test du
    # dépôt, faux positif connu, ou validation datée par un membre), pour
    # qu'une valeur réelle ne s'y glisse pas sans trace. Le kit ne livre que son en-tête et un faux
    # positif connu.
    lines = cpd.DEFAULT_KNOWN.read_text(encoding="utf-8").splitlines()
    assert lines, "en-tête de valeurs-ignorees.txt absent"
    values = [line for line in lines if line.strip() and not line.startswith("#")]
    assert all("#" in line and line.split("#", 1)[1].strip() for line in values)


def test_the_project_list_ignores_the_known_parametrize_false_positive(
    tmp_path: Path,
) -> None:
    # Code Python cité dans une commande : « \n@pytest.mark.parametrize » se lit
    # comme un e-mail. Faux positif connu, livré dans la liste du skill.
    archive = write(
        tmp_path / "archive.md",
        'Commande : printf "def f():\\n@pytest.mark.parametrize"\n',
    )

    assert cpd.findings(archive, cpd.load_known(cpd.DEFAULT_KNOWN)) == []
    assert cpd.findings(archive, set()) == [(1, "e-mail", "n@pytest.mark.parametrize")]
