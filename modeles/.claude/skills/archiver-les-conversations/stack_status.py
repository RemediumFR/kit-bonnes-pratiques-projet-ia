"""État de la pile de PR, à lancer avant de demander l'accord d'envoyer une branche.

L'équipe empile ses PR : chacune vise la branche de la précédente. Une branche
préparée ailleurs qu'en haut de la pile se voyait trop tard, quand l'archive des
conversations était refusée après l'ouverture de la PR (stack_check.py) ; il
fallait alors la reposer, forcer l'envoi et résoudre un conflit dans
`docs/bienvenue.md` (constaté plusieurs fois dans le projet d'origine).

Ce script ne fait que lire. Il dit :

- où est le haut de la pile sur GitHub : la PR qui ne sert de base à aucune
  autre (`main` s'il n'y a aucune PR ouverte) ;
- si la branche est posée dessus, et sinon la commande pour la reposer ;
- quelles autres branches locales non envoyées partent du même point (la
  seconde ouverte serait à reposer).

Codes de sortie : 0 rien à reposer, 1 branche à reposer ou à compléter, 2
GitHub ou Git n'a pas permis de vérifier. Rangé ici, et non dans le skill
`preparer-la-pr` qui l'utilise, pour réutiliser la lecture des PR ouvertes de
stack_check.py et ses tests (job CI `skills`).

Ce script et stack_check.py n'importent que la bibliothèque standard, et doivent
le rester : ils tournent avec Python seul, sans environnement de projet. Le hook
de démarrage du module « garde-fous » (`.claude/hooks/stack_guard.py`, s'il est
installé) le lance aussi au début de chaque session, après un `git fetch`.

Usage, depuis le dépôt (branche ouverte par défaut) :
    uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/stack_status.py [--branch <branche>]
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from stack_check import (
    OpenPullRequest,
    Repository,
    StackCheckError,
    archives_missing_from,
    check_commits_present,
    missing_archives_message,
    open_pull_requests,
)

EXIT_OK = 0
EXIT_RESTACK = 1
EXIT_ERROR = 2

# Nom du dépôt GitHub sur les postes de l'équipe, et branche principale.
REMOTE = "origin"
MAIN_BRANCH = "main"

# Noms admis dans la commande de repose affichée. Elle est faite pour être
# lancée (par Claude, après accord), et Git accepte `;`, `$` ou `&` dans un nom
# de branche : un nom piégé y ferait exécuter autre chose (relevé par une
# revue de sécurité). Pas de guillemets à la place : la commande peut être collée dans
# Git Bash comme dans PowerShell, qui ne les lisent pas de la même façon.
SAFE_NAME = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._/-]*")


def restack_lines(onto: str, upstream: str, branch: str) -> list[str]:
    """La commande qui repose `branch` sur `onto`, ou, si un nom n'est pas sûr
    à afficher, de quoi le faire à la main."""
    if all(SAFE_NAME.fullmatch(name) for name in (onto, upstream, branch)):
        return [
            "À reposer avant l'envoi :",
            f"  git rebase --onto {onto} {upstream} {branch}",
        ]
    manual = (
        "À reposer avant l'envoi, à la main : un nom de branche contient des "
        "caractères qu'un terminal interpréterait, la commande n'est donc pas "
        "affichée (docs/guide-git.md, « PR empilées »)."
    )
    return [manual]


@dataclass(frozen=True)
class StartPoint:
    """Endroit de la pile d'où part une branche : une PR ouverte, ou `main`
    (`pull` vide)."""

    commit: str
    # Étage dans la pile (0 pour `main`) : le plus haut contenu l'emporte.
    height: int
    pull: OpenPullRequest | None

    @property
    def remote_ref(self) -> str:
        """Copie GitHub de sa branche, pour la commande de repose."""
        return f"{REMOTE}/{self.pull.branch if self.pull else MAIN_BRANCH}"

    @property
    def short_name(self) -> str:
        """« PR #60 » ou « main »."""
        return self.pull.short_name if self.pull else MAIN_BRANCH

    @property
    def phrase(self) -> str:
        """« la PR #60 (branche) » ou « main », après « posée sur »."""
        return f"la {self.pull.name}" if self.pull else MAIN_BRANCH


class LocalRepository(Repository):
    """Le dépôt du poste, avec les lectures propres au contrôle de la pile."""

    def commit_of(self, ref: str) -> str | None:
        """Commit désigné par `ref`, ou None s'il n'existe pas sur ce poste."""
        return self.optional_output(
            "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"
        )

    def current_branch(self) -> str:
        """Branche ouverte (`StackCheckError` si aucune : HEAD détaché)."""
        branch = self.optional_output("symbolic-ref", "--quiet", "--short", "HEAD")
        if branch is None:
            raise StackCheckError(
                "Aucune branche ouverte (HEAD détaché) : préciser la branche avec "
                "--branch <branche>."
            )
        return branch

    def branch_tips(self) -> tuple[dict[str, str], set[str]]:
        """Dernier commit de chaque branche locale, et noms des branches qui ont
        une copie sur GitHub (`origin/<nom>`), en une seule commande."""
        heads, remotes = "refs/heads/", f"refs/remotes/{REMOTE}/"
        output = self.output(
            "for-each-ref", "--format=%(objectname) %(refname)", heads, remotes
        )
        tips: dict[str, str] = {}
        pushed: set[str] = set()
        for line in output.splitlines():
            commit, _, ref = line.partition(" ")
            if ref.startswith(heads):
                tips[ref.removeprefix(heads)] = commit
            elif ref.startswith(remotes):
                pushed.add(ref.removeprefix(remotes))
        return tips, pushed

    def history(self, branch: str) -> set[str]:
        """Tous les commits de la branche locale `branch`."""
        return set(self.output("rev-list", f"refs/heads/{branch}").splitlines())

    def distance(self, commit: str, branch: str) -> int:
        """Nombre de commits de `branch` au-dessus de `commit`."""
        return int(self.output("rev-list", "--count", f"{commit}..refs/heads/{branch}"))

    def fork_point(self, remote_ref: str, branch: str) -> str | None:
        """Ancienne position de `remote_ref` d'où part `branch`, d'après les
        positions successives notées par `git fetch` (reflog). None si aucune :
        Git le dit en échouant."""
        return self.optional_output(
            "merge-base",
            "--fork-point",
            f"refs/remotes/{remote_ref}",
            f"refs/heads/{branch}",
        )


class PullStack:
    """Arbre des PR ouvertes : quelle PR est posée sur quelle autre."""

    def __init__(self, pulls: list[OpenPullRequest]) -> None:
        self.pulls = pulls
        self._by_branch = {pull.branch: pull for pull in pulls}
        bases = {pull.base for pull in pulls}
        # Hauts de pile : les PR qui ne servent de base à aucune autre.
        self.tops = sorted(
            (p for p in pulls if p.branch not in bases), key=lambda p: p.number
        )

    def chain(self, pull: OpenPullRequest) -> list[OpenPullRequest]:
        """`pull`, puis les PR sous elle jusqu'à celle qui vise `main` (ou une
        branche sans PR). Une boucle de bases, impossible sur GitHub, s'arrête."""
        found: list[OpenPullRequest] = []
        current: OpenPullRequest | None = pull
        while current is not None and current not in found:
            found.append(current)
            current = self._by_branch.get(current.base)
        return found

    def height(self, pull: OpenPullRequest) -> int:
        """1 pour la PR qui vise `main`, puis +1 à chaque étage."""
        return len(self.chain(pull))

    def tops_above(self, pull: OpenPullRequest) -> list[OpenPullRequest]:
        """Hauts de pile posés, directement ou non, sur `pull`."""
        return [top for top in self.tops if top != pull and pull in self.chain(top)]


class StackStatus:
    """État de la pile pour les branches locales du poste."""

    def __init__(self, repo: LocalRepository, pulls: list[OpenPullRequest]) -> None:
        self.repo = repo
        self.stack = PullStack(pulls)
        check_commits_present(repo, pulls)
        # Points de départ possibles : chaque PR ouverte, et `main`.
        self.points = [StartPoint(p.head, self.stack.height(p), p) for p in pulls]
        main_commit = repo.commit_of(f"refs/remotes/{REMOTE}/{MAIN_BRANCH}")
        if main_commit is not None:
            self.points.append(StartPoint(main_commit, 0, None))
        # Historique et point de départ de chaque branche examinée, calculés
        # une seule fois (chaque appel à Git coûte environ 0,1 s sous Windows).
        self._histories: dict[str, set[str]] = {}
        self._starts: dict[str, StartPoint | None] = {}

    def contains(self, branch: str, commit: str) -> bool:
        """La branche locale `branch` contient-elle `commit` ?"""
        if branch not in self._histories:
            self._histories[branch] = self.repo.history(branch)
        return commit in self._histories[branch]

    def start_point(self, branch: str) -> StartPoint | None:
        """Le point de départ le plus haut contenu dans `branch` (à hauteur
        égale, le plus proche en commits)."""
        if branch not in self._starts:
            candidates = [p for p in self.points if self.contains(branch, p.commit)]
            best: StartPoint | None = None
            if candidates:
                highest = max(p.height for p in candidates)
                tied = [p for p in candidates if p.height == highest]
                best = (
                    tied[0]
                    if len(tied) == 1
                    else min(tied, key=lambda p: self.repo.distance(p.commit, branch))
                )
            self._starts[branch] = best
        return self._starts[branch]

    def unpushed_neighbours(self, branch: str) -> list[str]:
        """Autres branches locales sans copie sur GitHub, parties du même point
        que `branch`, avec au moins un commit à elles (une branche vide, comme
        celle créée d'office pour une copie de travail, n'a rien à ouvrir)."""
        point = self.start_point(branch)
        if point is None:
            return []
        tips, pushed = self.repo.branch_tips()
        return sorted(
            other
            for other, tip in tips.items()
            if other != branch
            and other not in pushed
            and tip != point.commit
            and self.start_point(other) == point
        )

    def verdict(self, branch: str) -> tuple[int, list[str]]:
        """Code de sortie et lignes qui disent où est la branche. Une branche
        bien posée passe aussi le contrôle des archives : son refus se voit
        ainsi avant l'envoi, pas après l'ouverture."""
        code, lines = self._position(branch)
        if code == EXIT_OK:
            missing = archives_missing_from(
                self.repo, self.stack.pulls, f"refs/heads/{branch}"
            )
            if missing:
                code = EXIT_RESTACK
                lines.append(
                    f"{missing_archives_message(missing)} L'archive serait refusée "
                    "après l'ouverture : poser la branche sur une branche qui les "
                    "contient."
                )
        return code, lines

    def _position(self, branch: str) -> tuple[int, list[str]]:
        """Où est la branche par rapport au haut de la pile."""
        pulls, tops = self.stack.pulls, self.stack.tops
        own = next((p for p in pulls if p.branch == branch), None)
        if own is not None:
            if own not in tops:
                above = ", ".join(top.short_name for top in self.stack.tops_above(own))
                return EXIT_RESTACK, [
                    (
                        f"Branche {branch} : c'est la {own.short_name}, sous la "
                        f"{above}. Pour y ajouter un commit : skill "
                        "completer-une-pr-empilee (les PR du dessus seront à "
                        "reposer)."
                    )
                ]
            if not self.contains(branch, own.head):
                return EXIT_RESTACK, [
                    (
                        f"Branche {branch} : c'est la {own.short_name}, le haut de "
                        f"la pile, mais des commits de la {own.short_name} absents "
                        "de cette branche sont sur GitHub. La mettre à jour "
                        "(`git pull`) avant l'envoi."
                    )
                ]
            return EXIT_OK, [
                f"Branche {branch} : c'est la {own.short_name}, le haut de la pile."
            ]

        point = self.start_point(branch)
        if not pulls:
            # Sans PR ouverte, le seul point de départ possible est `main`.
            if point is not None:
                return EXIT_OK, [
                    f"Branche {branch} : posée sur {MAIN_BRANCH}, le haut de la pile."
                ]
            return EXIT_RESTACK, [
                (
                    f"Branche {branch} : ne contient pas {REMOTE}/{MAIN_BRANCH} à "
                    f"jour. La reposer sur {REMOTE}/{MAIN_BRANCH} avant l'envoi."
                )
            ]

        for top in tops:
            if self.contains(branch, top.head):
                return EXIT_OK, [
                    f"Branche {branch} : posée sur la {top.name}, le haut de la pile."
                ]

        for top in tops:
            old = self.repo.fork_point(f"{REMOTE}/{top.branch}", branch)
            if old is not None and old != top.head:
                return EXIT_RESTACK, [
                    (
                        f"Branche {branch} : posée sur une ancienne version de la "
                        f"{top.name}, renvoyée depuis."
                    ),
                    *restack_lines(f"{REMOTE}/{top.branch}", old, branch),
                ]

        where = point.phrase if point is not None else "aucune PR ouverte ni sur main"
        lines = [f"Branche {branch} : posée sur {where}, pas sur le haut de la pile."]
        if point is not None and len(tops) == 1:
            lines += restack_lines(
                f"{REMOTE}/{tops[0].branch}", point.remote_ref, branch
            )
        elif len(tops) > 1:
            lines.append(
                "Plusieurs piles : choisir celle sur laquelle poser la branche."
            )
        return EXIT_RESTACK, lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--branch", help="branche locale à vérifier (par défaut : la branche ouverte)"
    )
    args = parser.parse_args(argv)
    start = Path.cwd()
    try:
        repo = LocalRepository(start)
        branch = args.branch if args.branch is not None else repo.current_branch()
        # Le nom n'est passé à Git qu'en `refs/heads/<nom>`, après avoir vérifié
        # qu'il désigne bien une branche locale : jamais pris pour une option.
        if repo.commit_of(f"refs/heads/{branch}") is None:
            raise StackCheckError(f"« {branch} » n'est pas une branche locale.")
        status = StackStatus(repo, open_pull_requests(start))
        code, lines = status.verdict(branch)
        point = status.start_point(branch)
        neighbours = status.unpushed_neighbours(branch)
    except StackCheckError as error:
        print(error, file=sys.stderr)
        return EXIT_ERROR

    tops = status.stack.tops
    if tops:
        label = (
            "Haut de la pile"
            if len(tops) == 1
            else "Hauts de la pile (plusieurs piles)"
        )
        print(f"{label} : " + ", ".join(top.name for top in tops))
    else:
        print(f"Haut de la pile : {MAIN_BRANCH} (aucune PR ouverte)")
    for line in lines:
        print(line)
    where = f" ({point.short_name})" if point is not None else ""
    print(
        f"Autres branches locales non envoyées au même point{where} : "
        + (", ".join(neighbours) if neighbours else "aucune")
    )
    return code


if __name__ == "__main__":
    # Sous Windows, une sortie redirigée (outil de Claude Code, Git Bash)
    # n'est pas en UTF-8 par défaut : les accents s'afficheraient mal.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        code = main()
    except Exception as error:  # noqa: BLE001
        # Une panne imprévue n'est pas un verdict : sans cela, Python sortirait
        # avec 1, comme « à reposer » (le hook stack_guard.py s'appuie sur ces
        # codes). Toute exception devient le code 2, avec sa dernière ligne.
        print(f"Contrôle interrompu : {type(error).__name__}: {error}", file=sys.stderr)
        code = EXIT_ERROR
    sys.exit(code)
