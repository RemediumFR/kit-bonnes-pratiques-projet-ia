"""Branches locales en retard sur leur copie GitHub, et la commande sûre pour
les récupérer (module de stack_status.py).

Une branche envoyée ne se réécrit plus (docs/guide-git.md, « Mettre à jour une
PR empilée ») : chaque membre met à jour, par des fusions, des branches que les
autres ont aussi sur leur poste. Le contrôle de la pile ne
vérifiait que la branche examinée ; ce module sait aussi les vérifier toutes,
pour que le hook de démarrage (`.claude/hooks/stack_guard.py`) signale celles à
récupérer. Il ne fait que lire : rien n'est récupéré sans l'accord d'un humain.

Coût : chaque appel à Git coûte environ 0,17 s sous Windows. Dans le projet
d'origine, sur un poste, vérifier une par une les 33 branches qui différaient de
leur copie prenait 16,7 s, et lire l'historique de chaque branche locale, une
par une, 16,5 s de plus. L'historique de toutes les branches est donc lu en un
seul appel (`CommitGraph` : 0,33 s pour 988 commits), et `git merge-base
--fork-point`, seul appel restant par branche, n'est lancé que pour les
branches affichées.

Bibliothèque standard seulement : le hook le lance sans l'environnement du
backend (voir stack_status.py).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from stack_check import (
    REMOTE,
    Repository,
    StackCheckError,
    manual_line,
    safe_names,
)

# Début de la section des autres branches, que le hook de démarrage repère dans
# la sortie de stack_status.py (un test du hook vérifie qu'il est le même).
OTHER_BRANCHES_HEADER = "Autres branches de PR à récupérer"

# Commande qui donne la liste complète, quand la section est tronquée.
FULL_LIST_COMMAND = (
    "python .claude/skills/archiver-les-conversations/stack_status.py "
    "--other-branches --limit 0"
)


class CommitGraph:
    """Parents de chaque commit des branches locales et de leurs copies
    GitHub, lus en un seul appel à Git. Répond ensuite sans Git à « ce commit
    est-il dans cette branche ? »."""

    def __init__(self, parents: Mapping[str, tuple[str, ...]]) -> None:
        self._parents = parents
        # Ancêtres déjà calculés, par commit de départ.
        self._ancestors: dict[str, frozenset[str]] = {}

    @classmethod
    def read(cls, repo: Repository) -> CommitGraph:
        """Lit l'historique de toutes les branches locales et des copies
        `origin/...`. Un objet manquant fait échouer Git : `StackCheckError`,
        plutôt qu'un verdict tiré d'un historique incomplet."""
        output = repo.output(
            "rev-list", "--parents", "--branches", f"--remotes={REMOTE}"
        )
        parents: dict[str, tuple[str, ...]] = {}
        for line in output.splitlines():
            commit, *rest = line.split()
            parents[commit] = tuple(rest)
        return cls(parents)

    def ancestors(self, commit: str) -> frozenset[str]:
        """`commit` et tous ses ancêtres : ce que rendrait `git rev-list
        <commit>`."""
        if commit not in self._ancestors:
            if commit not in self._parents:
                raise StackCheckError(
                    f"Le commit {commit[:7]} est absent de l'historique lu : "
                    "relancer le contrôle."
                )
            seen = {commit}
            todo = [commit]
            while todo:
                # Un parent absent du graphe (dépôt partiel) n'a pas d'ancêtre lu.
                for parent in self._parents.get(todo.pop(), ()):
                    if parent not in seen:
                        seen.add(parent)
                        todo.append(parent)
            self._ancestors[commit] = frozenset(seen)
        return self._ancestors[commit]

    def is_ancestor(self, older: str, newer: str) -> bool:
        """Le commit `older` est-il contenu dans `newer` ?"""
        return older in self.ancestors(newer)


class CopyState(Enum):
    """Pourquoi une branche locale est à récupérer."""

    # En retard : un autre poste a envoyé des commits, la branche locale n'a
    # rien de plus ; une fusion « fast-forward » suffit.
    BEHIND = "behind"
    # Des commits de chaque côté, copie seulement allongée : une fusion les
    # réunit, sans doublon.
    DIVERGED = "diverged"
    # Copie réécrite (repose puis envoi forcé, ailleurs) : l'ancienne position
    # notée par `git fetch` n'est plus dans la copie. Jamais `git pull`, qui
    # mêlerait l'ancien et le nouvel historique (commits en double).
    REWRITTEN = "rewritten"


@dataclass(frozen=True)
class StaleCopy:
    """Une branche locale à récupérer depuis sa copie GitHub."""

    branch: str
    state: CopyState
    # Copie réécrite seulement : ancienne position de la copie d'où part la
    # branche, à partir de laquelle rejouer les commits non envoyés (None si
    # introuvable sur ce poste).
    old: str | None = None

    @property
    def copy(self) -> str:
        """« origin/<branche> »."""
        return f"{REMOTE}/{self.branch}"


class BranchCopies:
    """Les branches locales comparées à leur copie GitHub."""

    def __init__(
        self,
        repo: Repository,
        graph: CommitGraph,
        local_tips: Mapping[str, str],
        remote_tips: Mapping[str, str],
    ) -> None:
        self.repo = repo
        self.graph = graph
        self.local_tips = local_tips
        self.remote_tips = remote_tips

    def lagging(self, branch: str) -> bool:
        """La copie GitHub de `branch` a-t-elle des commits que la branche
        locale n'a pas ? Faux sans copie, ou si la branche a seulement du
        travail non envoyé (rien à récupérer)."""
        local = self.local_tips.get(branch)
        remote = self.remote_tips.get(branch)
        if local is None or remote is None or local == remote:
            return False
        return not self.graph.is_ancestor(remote, local)

    def stale_copy(self, branch: str) -> StaleCopy | None:
        """Ce qu'il faut faire pour récupérer `branch`, ou None si elle est à
        jour de sa copie."""
        if not self.lagging(branch):
            return None
        return self._classify(branch)

    def stale_copies(
        self, branches: Iterable[str], limit: int | None
    ) -> tuple[list[StaleCopy], int]:
        """Les branches de `branches` à récupérer, les plus simples d'abord
        (en retard), puis par nom ; au plus `limit` (toutes si None), et le
        nombre de celles laissées de côté. Seules les branches gardées coûtent
        un appel à Git (ancienne position de leur copie)."""
        lagging = sorted(
            (branch for branch in set(branches) if self.lagging(branch)),
            key=lambda branch: (not self._behind(branch), branch),
        )
        shown = lagging if limit is None else lagging[:limit]
        return [self._classify(branch) for branch in shown], len(lagging) - len(shown)

    def _behind(self, branch: str) -> bool:
        """La copie contient-elle toute la branche locale ?"""
        return self.graph.is_ancestor(self.local_tips[branch], self.remote_tips[branch])

    def _classify(self, branch: str) -> StaleCopy:
        """État d'une branche dont la copie a des commits en plus."""
        if self._behind(branch):
            return StaleCopy(branch, CopyState.BEHIND)
        old = self.repo.fork_point(f"{REMOTE}/{branch}", branch)
        if old is not None and self.graph.is_ancestor(old, self.remote_tips[branch]):
            return StaleCopy(branch, CopyState.DIVERGED)
        return StaleCopy(branch, CopyState.REWRITTEN, old)


def recovery_commands(stale: StaleCopy) -> list[str] | None:
    """Les commandes qui récupèrent la branche, une par élément, écrites une
    seule fois pour les deux présentations ci-dessous. None pour une copie
    réécrite dont l'ancienne position est introuvable : rien à deviner.

    Le nom de la branche doit avoir été vérifié par l'appelant (`safe_names`),
    qui affiche sinon une phrase « à la main » à la place."""
    branch, copy = stale.branch, stale.copy
    if stale.state is CopyState.BEHIND:
        return [f"git switch {branch}", f"git merge --ff-only {copy}"]
    if stale.state is CopyState.DIVERGED:
        return [f"git switch {branch}", f"git merge --no-edit {copy}"]
    if stale.old is None:
        return None
    return [f"git rebase --onto {copy} {stale.old} {branch}"]


def own_copy_lines(stale: StaleCopy) -> list[str]:
    """Lignes, pour la branche examinée, qui disent comment la récupérer."""
    branch, copy = stale.branch, stale.copy
    if stale.state is CopyState.BEHIND:
        intro = (
            f"Branche {branch} : en retard sur sa copie GitHub (commits "
            "envoyés depuis un autre poste). La mettre à jour avant tout "
            "travail :"
        )
        manual = "Mise à jour"
    elif stale.state is CopyState.DIVERGED:
        intro = (
            f"Branche {branch} : des commits envoyés depuis un autre poste et "
            "des commits locaux pas encore envoyés. Les réunir par une "
            "fusion, puis relancer les tests :"
        )
        manual = "Fusion"
    else:
        intro = (
            f"Branche {branch} : sa copie GitHub a été réécrite (repose et envoi "
            "forcé) depuis la dernière récupération. Jamais `git pull` (commits "
            "en double)."
        )
        manual = "Récupération"
    if not safe_names(branch):
        return [intro, manual_line(manual)]
    commands = recovery_commands(stale)
    if commands is None:
        return [
            intro,
            (
                "Ancienne position introuvable sur ce poste : comparer à la main "
                f"`git log --oneline {copy}..{branch}` et rapporter les commits "
                "non envoyés un par un (`git cherry-pick`), sur une branche "
                f"partie de {copy}."
            ),
        ]
    indented = [f"  {command}" for command in commands]
    if stale.state is not CopyState.REWRITTEN:
        return [intro, *indented]
    return [
        intro,
        "Rejouer seulement les commits locaux non envoyés sur la nouvelle version :",
        *indented,
    ]


# État de chaque branche, tel qu'affiché dans la liste des autres branches.
OTHER_LABELS = {
    CopyState.BEHIND: "en retard",
    CopyState.DIVERGED: "commits des deux côtés",
    CopyState.REWRITTEN: "copie GitHub réécrite, jamais git pull",
}


def other_copy_line(stale: StaleCopy) -> str:
    """Une ligne, pour une autre branche que celle examinée : son état et sa
    commande. `git switch` en tête : il échoue, sans rien changer, si la
    branche est ouverte dans une autre copie de travail, et évite de
    récupérer une branche dans celle qui est ouverte ici."""
    branch = stale.branch
    if not safe_names(branch):
        return f"- {branch} : " + manual_line("Récupération")
    commands = recovery_commands(stale)
    if commands is None:
        return (
            f"- {branch} (copie GitHub réécrite, ancienne position introuvable, "
            "jamais git pull) : à comparer à la main, "
            f"stack_status.py --branch {branch}"
        )
    line = f"- {branch} ({OTHER_LABELS[stale.state]}) : " + ", puis ".join(commands)
    if stale.state is CopyState.DIVERGED:
        line += ", puis relancer les tests"
    return line


def other_branches_lines(stales: list[StaleCopy], hidden: int) -> list[str]:
    """Section des autres branches à récupérer ; vide s'il n'y en a aucune."""
    if not stales and not hidden:
        return []
    lines = [
        (
            f"{OTHER_BRANCHES_HEADER} (envoyées depuis un autre poste). Chaque "
            "commande se lance dans la copie de travail où la branche est "
            "ouverte, s'il y en a une (git worktree list), et après accord :"
        ),
        *(other_copy_line(stale) for stale in stales),
    ]
    if hidden:
        lines.append(f"- et {hidden} autres : {FULL_LIST_COMMAND}")
    return lines
