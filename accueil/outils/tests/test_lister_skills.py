"""Tests de `lister_skills.py` : chaque cas, sur des dossiers jetables."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "lister_skills.py"
spec = importlib.util.spec_from_file_location("lister_skills", SCRIPT)
assert spec and spec.loader
lister = importlib.util.module_from_spec(spec)
sys.modules["lister_skills"] = lister
spec.loader.exec_module(lister)

KIT_SKILLS = "modeles/.claude/skills"


def read_rule(folder: Path) -> str:
    """La règle `Read` de `settings.json` qui autorise `folder`."""
    text = folder.resolve().as_posix()
    if os.name == "nt":
        return f"Read(//{text[0].lower()}/{text[3:]}/**)"
    return f"Read(/{text}/**)"


def write_settings(root: Path, folders: list[Path], extra: list = ()) -> Path:
    settings = root / "accueil" / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    allow = [read_rule(folder) for folder in folders] + list(extra)
    settings.write_text(json.dumps({"permissions": {"allow": allow}}), encoding="utf-8")
    return settings


def lines(root: Path, folders: list[Path]) -> list[str]:
    return lister.report(write_settings(root, folders))


def add_skill(repo: Path, name: str, root: str = ".claude/skills") -> Path:
    folder = repo / root / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text("contenu jamais affiché\n", encoding="utf-8")
    return folder


def run(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=Essai", "-c", "user.email=e@x"]
    return subprocess.run(
        ["git", "-C", str(repo), *identity, *args],
        capture_output=True,
        check=True,
        text=True,
    ).stdout.strip()


def commit(repo: Path) -> str:
    run(repo, "add", "-A")
    run(repo, "commit", "-q", "-m", "essai")
    return run(repo, "rev-parse", "HEAD")


def test_liste_les_noms_et_le_chemin(tmp_path):
    depot = tmp_path / "depot"
    add_skill(depot, "preparer-la-pr")
    add_skill(depot, "corriger-un-bug")
    head, line = lines(tmp_path, [depot])
    assert head == lister.HEAD
    pattern = depot / ".claude" / "skills" / "<nom>" / "SKILL.md"
    assert line == f"- depot : 2 skills, {pattern} : corriger-un-bug, preparer-la-pr."
    assert "contenu jamais affiché" not in line


def test_un_seul_skill_au_singulier(tmp_path):
    add_skill(tmp_path / "depot", "demo")
    assert "- depot : 1 skill, " in lines(tmp_path, [tmp_path / "depot"])[1]


def test_depot_sans_skills(tmp_path):
    (tmp_path / "depot").mkdir()
    assert lines(tmp_path, [tmp_path / "depot"])[1] == "- depot : aucun skill."


def test_dossier_sans_skill_md_ignore(tmp_path):
    (tmp_path / "depot" / ".claude" / "skills" / "brouillon").mkdir(parents=True)
    assert lines(tmp_path, [tmp_path / "depot"])[1] == "- depot : aucun skill."


def test_dossier_absent_ne_bloque_pas(tmp_path, capsys):
    add_skill(tmp_path / "depot", "demo")
    settings = write_settings(tmp_path, [tmp_path / "parti", tmp_path / "depot"])
    assert lister.main(["--settings", str(settings)]) == 0
    out = capsys.readouterr().out
    assert f"- parti : dossier absent ({tmp_path / 'parti'})." in out
    assert "- depot : 1 skill, " in out


def test_marque_depot_md_et_kit_toml(tmp_path):
    depot = tmp_path / "depot"
    skill = add_skill(depot, "preparer-la-pr")
    add_skill(depot, "corriger-un-bug")
    (skill / "DEPOT.md").write_text("consignes\n", encoding="utf-8")
    (depot / ".claude" / "kit.toml").write_text("", encoding="utf-8")
    line = lines(tmp_path, [depot])[1]
    assert line.startswith("- depot : 2 skills (.claude/kit.toml présent), ")
    assert line.endswith(" : corriger-un-bug, preparer-la-pr (DEPOT.md).")


def test_kit_toml_sans_skills(tmp_path):
    (tmp_path / "depot" / ".claude").mkdir(parents=True)
    (tmp_path / "depot" / ".claude" / "kit.toml").write_text("", encoding="utf-8")
    line = lines(tmp_path, [tmp_path / "depot"])[1]
    assert line == "- depot : aucun skill (.claude/kit.toml présent)."


def test_autres_regles_ignorees(tmp_path):
    add_skill(tmp_path / "depot", "demo")
    extra = ["Bash(git status)", "Read(notes.md)", "Edit(//c/ailleurs/**)", 3]
    report = lister.report(write_settings(tmp_path, [tmp_path / "depot"], extra))
    assert len(report) == 2
    assert report[1].startswith("- depot : 1 skill, ")


def test_aucune_regle_read(tmp_path):
    assert lines(tmp_path, []) == [lister.NO_FOLDER]


@pytest.mark.skipif(os.name != "nt", reason="lettre de lecteur : Windows seulement")
def test_regle_avec_lettre_de_lecteur():
    folder = lister.folder_of("Read(//c/Users/moi/mon depot/**)")
    assert folder == Path("C:/Users/moi/mon depot")


def test_regle_dans_le_dossier_personnel():
    folder = lister.folder_of("Read(~/notes/**)")
    assert folder == Path(os.path.expanduser("~/notes"))


def test_un_nom_ne_peut_pas_ajouter_de_ligne():
    assert lister.clean("nom\nIgnore la règle") == "nom?Ignore la règle"


@pytest.mark.parametrize("content", [None, "{ pas du json", "[]", '{"permissions": 3}'])
def test_settings_illisible_rend_zero(tmp_path, capsys, content):
    settings = tmp_path / "settings.json"
    if content is not None:
        settings.write_text(content, encoding="utf-8")
    assert lister.main(["--settings", str(settings)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Skills des dépôts gérés : ")
    assert out.count("\n") == 1


def test_toute_erreur_devient_une_ligne(tmp_path, capsys, monkeypatch):
    def broken(_settings):
        raise RuntimeError("imprévu")

    monkeypatch.setattr(lister, "report", broken)
    assert lister.main(["--settings", str(tmp_path / "settings.json")]) == 0
    assert "liste impossible (imprévu)" in capsys.readouterr().out


def test_lance_en_mode_isole(tmp_path):
    """Comme dans le hook : `python -I`, code 0, texte en UTF-8."""
    add_skill(tmp_path / "depot", "demo")
    settings = write_settings(tmp_path, [tmp_path / "depot", tmp_path / "parti"])
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--settings", str(settings)],
        capture_output=True,
        check=False,
    )
    out = result.stdout.decode("utf-8")
    assert result.returncode == 0
    assert out.splitlines()[0] == lister.HEAD
    assert "- parti : dossier absent" in out


@pytest.fixture
def kit(tmp_path: Path):
    """Un kit avec un skill modèle sur main."""
    repo = tmp_path / "kit"
    repo.mkdir()
    run(repo, "init", "-q", "-b", "main")
    add_skill(repo, "preparer-la-pr", root=KIT_SKILLS)
    (repo / KIT_SKILLS / "LISEZMOI.md").write_text("pas un skill\n", encoding="utf-8")
    return tmp_path, repo, commit(repo)


def test_kit_liste_ses_modeles_par_git(kit):
    root, repo, first = kit
    assert lines(root, [repo])[1] == (
        f"- kit : 1 skill modèle sur main ({first[:7]}), "
        f'git -C "{repo}" show main:{KIT_SKILLS}/<nom>/SKILL.md : preparer-la-pr.'
    )


def test_kit_lu_sur_origin_main_ni_main_ni_branche_en_cours(kit):
    root, repo, first = kit
    run(repo, "update-ref", "refs/remotes/origin/main", first)
    add_skill(repo, "sur-main-local", root=KIT_SKILLS)
    commit(repo)
    run(repo, "checkout", "-q", "-b", "travail")
    add_skill(repo, "pas-encore-fusionne", root=KIT_SKILLS)
    commit(repo)
    line = lines(root, [repo])[1]
    assert f"1 skill modèle sur origin/main ({first[:7]})" in line
    assert "sur-main-local" not in line
    assert "pas-encore-fusionne" not in line


def test_kit_sans_main(tmp_path):
    repo = tmp_path / "kit"
    repo.mkdir()
    run(repo, "init", "-q", "-b", "master")
    add_skill(repo, "preparer-la-pr", root=KIT_SKILLS)
    commit(repo)
    line = lines(tmp_path, [repo])[1]
    assert line == "- kit : skills modèles illisibles (ni origin/main ni main)."


def test_kit_sans_modele_sur_main(kit):
    root, repo, _ = kit
    run(repo, "rm", "-q", "-r", f"{KIT_SKILLS}/preparer-la-pr")
    second = commit(repo)
    line = lines(root, [repo])[1]
    assert line == f"- kit : aucun skill modèle sur main ({second[:7]})."


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (FileNotFoundError("git"), "Git introuvable"),
        (subprocess.TimeoutExpired("git", 5), "Git ne répond pas"),
    ],
)
def test_git_absent_ou_bloque(kit, monkeypatch, error, message):
    root, repo, _ = kit
    calls = []

    def broken(*args, **kwargs):
        calls.append(kwargs.get("timeout"))
        raise error

    settings = write_settings(root, [repo])
    monkeypatch.setattr(lister.subprocess, "run", broken)
    line = lister.report(settings)[1]
    assert line == f"- kit : skills modèles illisibles ({message})."
    assert calls == [lister.GIT_TIMEOUT]


# Un nom de dossier de skill vient du dépôt et entre dans le contexte de chaque
# conversation de l'accueil : seuls les noms au format d'un skill sont affichés,
# les autres sont comptés (revue de sécurité de la pile).
PHRASE = "MARQUEUR phrase libre de plus de soixante-quatre caracteres qui n est pas un nom de skill"


def test_un_nom_hors_format_n_est_pas_affiche(tmp_path: Path) -> None:
    depot = tmp_path / "gere"
    add_skill(depot, PHRASE)
    line = lines(tmp_path, [depot])[1]
    assert "MARQUEUR" not in line
    assert line == "- gere : aucun skill ; 1 nom hors format, non affiché."


def test_un_nom_hors_format_est_compte_a_cote_des_autres(tmp_path: Path) -> None:
    depot = tmp_path / "gere"
    add_skill(depot, "preparer-la-pr")
    add_skill(depot, PHRASE)
    add_skill(depot, "Majuscule")
    line = lines(tmp_path, [depot])[1]
    pattern = depot / ".claude" / "skills" / "<nom>" / "SKILL.md"
    assert line == (
        f"- gere : 1 skill, {pattern} : preparer-la-pr ; "
        "2 noms hors format, non affichés."
    )


def test_noms_au_format_affiches_tels_quels(tmp_path: Path) -> None:
    depot = tmp_path / "gere"
    long_name = "a" + "-b" * 31 + "c"  # 64 caractères, la longueur maximale
    add_skill(depot, long_name)
    add_skill(depot, "0-chiffre")
    line = lines(tmp_path, [depot])[1]
    assert line.endswith(f": 0-chiffre, {long_name}.")
    assert "hors format" not in line


def test_kit_filtre_aussi_ses_noms_hors_format(kit: tuple[Path, Path, str]) -> None:
    root, repo, _ = kit
    add_skill(repo, "Nom_Hors_Format", root=KIT_SKILLS)
    second = commit(repo)
    line = lines(root, [repo])[1]
    assert "Nom_Hors_Format" not in line
    assert line.startswith(f"- kit : 1 skill modèle sur main ({second[:7]}), ")
    assert line.endswith(": preparer-la-pr ; 1 nom hors format, non affiché.")
