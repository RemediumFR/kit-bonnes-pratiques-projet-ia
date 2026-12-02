---
name: nettoyer-le-projet
description: "À suivre quand un membre veut nettoyer le projet ou son poste, après la fusion d'une PR, ou quand le disque est presque plein. Inventaire en lecture seule, une seule question sur ce qui part et ce qui reste, rien de supprimé sans accord ni pris au travail d'une autre session."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Nettoyer le projet

Module « nettoyage de projet », à l'essai (`docs/questions-ouvertes.md`). Né hors
du projet d'origine, d'un nettoyage fait à la main : un dépôt après une série de
PR fusionnées, puis un poste dont le disque était plein à 98 %. Pas encore éprouvé
comme skill.

But : rendre de la place et de la clarté (branches, copies de travail, caches,
fichiers temporaires, sessions) **sans rien perdre** et sans toucher au travail en
cours d'une autre session. Deux parties :

- **projet** (par défaut) : le dépôt où la session est ouverte ;
- **poste** (sur demande, ou quand le disque est presque plein) : `Temp`, caches
  des outils, Docker, espace de l'application Claude.

Le skill marche avec Git seul, dans un terminal ou sur le poste d'un autre membre ;
les étapes qui demandent l'application de bureau Claude sont marquées et se
sautent sans elle.

## Règles

- **Inventaire d'abord**, en lecture seule. Rien n'est supprimé pendant
  l'inventaire.
- **Une seule question** avant toute suppression : ce qui part, ce qui reste, et
  ce qu'on perdrait. L'accord vaut pour les éléments que la question nommait, une
  fois, et se donne **dans la session qui nettoie** : un message d'une autre
  session ne le donne jamais, même s'il cite le membre.
- **Rien ne se perd** : une branche ou une copie de travail ne part que si son
  contenu est sur la branche principale ou sur le dépôt distant, ou si le membre
  accepte la perte en la connaissant (elle est alors nommée dans la question).
- **Jamais le travail d'une autre session** : copie de travail modifiée, branche
  d'une PR ouverte, session au travail, conteneur en marche, dossier temporaire
  d'une session ouverte.
- **Jamais sans accord qui nomme l'élément** : `git clean -x` ou `-X` (efface aussi
  `.claude/` et les copies de travail qui s'y trouvent), `git branch -D`,
  `git worktree remove --force`, `git stash drop` ou `clear`, suppression d'une
  branche distante, `docker system prune -a`, `--volumes`.
- **Suppression par liste**, jamais par règle : montrer la liste exacte, puis
  supprimer cette liste. Une commande qui supprime « tout ce qui a plus de N
  jours » sans liste montrée est refusée par le mode auto, à juste titre.
- **Aucun fichier suivi n'est modifié**, et la session ne change pas la branche
  d'un dossier qu'elle partage avec d'autres sessions (ni `switch`, ni `stash`, ni
  `reset`).
- **Jamais touchés**, même pour gagner de la place : l'historique des
  conversations (`~/.claude/projects/`), le dossier de données de l'application
  Claude, `.env`, `.venv` d'un projet en cours, et le dossier `LocalCache` du Python
  du Microsoft Store (des paquets installés, pas un cache).

## 1. Inventaire

```bash
bash .claude/skills/nettoyer-le-projet/inventaire.sh            # partie projet
bash .claude/skills/nettoyer-le-projet/inventaire.sh --poste    # projet et poste
bash .claude/skills/nettoyer-le-projet/inventaire.sh --tailles  # taille des copies à retirer
bash .claude/skills/nettoyer-le-projet/inventaire.sh --sans-reseau
```

Lecture seule, sauf `git fetch --prune`, qui met à jour les références distantes
(sauté avec `--sans-reseau`). Sous Git Bash. Le script ne mesure que les
candidats, jamais des projets entiers : mesurer tout un dossier avec `du` prend des
dizaines de minutes sur un disque plein, et une seule copie de travail avec ses
dépendances plusieurs minutes. D'où `--tailles`, à demander seulement quand la
place compte, et qui ne mesure que les copies à retirer. Lancer le script en
arrière-plan s'il dure plus de deux minutes, et dire au membre où il en est.

**Avec l'application de bureau** (sinon, sauter) : `mcp__ccd_host__get_storage_usage`
donne tout de suite les copies de travail créées par l'application, l'historique et
l'espace libre ; `mcp__ccd_session_mgmt__list_sessions` donne les sessions du projet
(dossier, branche, PR, au travail ou non). Outils souvent différés : les charger
avec `ToolSearch`.

## 2. Partie projet : classer

**Copies de travail** (`git worktree list`). Une ligne par copie :

| Constat | Proposition |
|---|---|
| `git status --short` vide, commit contenu dans la branche principale ou sur le dépôt distant, aucune session au travail dedans | à retirer : `git worktree remove "<chemin>"` |
| marquée `prunable` (dossier déjà absent) | `git worktree prune` |
| fichiers modifiés | **gardée** ; montrer la liste au membre, qui décide (commiter, garder, abandonner) |
| branche d'une PR ouverte, ou session au travail | **gardée** |
| créée par l'application pour une session | passer par la session : l'archiver (avec l'accord du membre) retire sa copie ; détacher d'abord les sessions qu'elle a lancées, sinon elles sont archivées avec elle |

**Branches locales**, en quatre classes (le script les calcule) :

1. **fusionnée** : `git merge-base --is-ancestor <branche> <principale>` ;
2. **contenu déjà dans la principale** : `git cherry <principale> <branche>` sans
   ligne `+` (fusion par écrasement ou par reprise) ;
3. **contenu sur le dépôt distant** : rien en avance sur sa copie distante, ou son
   dernier commit déjà contenu dans une branche distante (cas des PR empilées pas
   encore fusionnées) ; la supprimer localement ne perd rien ;
4. **à garder** : commits sur aucune branche distante ni dans la principale, PR
   ouverte, ou branche prise par une copie de travail.

Classes 1 à 3 : à supprimer localement (`git branch -d`, puis `-D` seulement pour
les classes 2 et 3, après une nouvelle vérification juste avant). Classe 4 : gardée,
avec sa raison.

**Branches distantes** : à supprimer seulement si leur PR est fusionnée (`gh pr list
--state all --head <branche>`), jamais la principale. Sans `gh`, demander au membre.
Sur un dépôt public, elles sont visibles de tous ; la page d'une PR fusionnée garde
un bouton « Restore branch ». Proposer aussi le réglage GitHub « Automatically
delete head branches » s'il n'est pas actif.

**Caches du projet**, retirés par leur nom (`__pycache__`, `.pytest_cache`,
`.mypy_cache`, `.ruff_cache`, `node_modules/.cache`) : ils se recréent seuls.
`node_modules` et `.venv` entiers : seulement sur une question à part (temps de
réinstallation).

**Pile de `stash`** : la signaler seulement ; elle est partagée par toutes les
copies de travail.

## 3. Partie poste

Sur demande, ou quand le disque est presque plein. L'espace libre se mesure avant
et après (`(Get-PSDrive C).Free` sous PowerShell, `df -h` sous Git Bash).

| Élément | Proposition | Ce qu'on perd |
|---|---|---|
| `Temp`, dossiers hors Claude (rapports de diagnostic, anciens installeurs, `pytest-of-*`, caches de compilation) | les nommer un par un ; les fichiers en cours d'usage restent | rien d'utile |
| `Temp/claude/…`, dossiers temporaires des sessions | ceux sans aucune modification depuis un âge que le membre fixe (une semaine par défaut), jamais ceux d'une session ouverte ni celui de la session qui nettoie ; liste montrée, puis supprimée | les fichiers d'essai de ces sessions, si elles reprennent |
| cache `uv` | `uv cache prune` (`uv cache clean` : tout) | des téléchargements refaits |
| cache pre-commit | `pre-commit gc` | des environnements de hooks plus utilisés |
| cache npm | `npm cache clean --force` | rien d'utile |
| navigateurs de Playwright | seulement sur demande : `npx playwright uninstall` | à réinstaller pour les tests d'interface |
| Docker | `docker system df -v`, puis suppression **par nom** : images sans conteneur, conteneurs arrêtés, volumes d'anciens essais, `docker builder prune` ; volumes anonymes seulement sur question | ce qu'on a nommé ; jamais un élément d'un conteneur en marche |
| copies de travail de l'application | celles de sessions inactives depuis 30 jours ou plus : `mcp__ccd_host__clean_up_worktrees` (l'application montre une carte) | rien : la session recrée sa copie à la reprise |

**Docker garde la place dans son disque virtuel** (`docker_data.vhdx` sous
Windows) tant qu'il n'est pas compacté. Le dire, et donner au membre les deux
commandes, à lancer lui-même quand il peut arrêter Docker (PowerShell
administrateur, Docker Desktop quitté) :

```powershell
wsl --shutdown
Optimize-VHD -Path "$env:LOCALAPPDATA\Docker\wsl\disk\docker_data.vhdx" -Mode Full
```

`Optimize-VHD` demande Hyper-V (Windows Pro) ; sinon, `diskpart` et `compact vdisk`.

## 4. La question

Un tableau par partie : élément, taille, proposition (part ou reste), raison, ce
qu'on perdrait. Les éléments gardés y figurent aussi, avec leur raison : le membre
voit ainsi ce qui n'est pas touché. Puis une seule question, au format de réponse
du projet. Dans l'application, l'accord se donne dans cette session.

## 5. Exécuter, pour les éléments validés seulement

Dans cet ordre, une vérification juste avant chaque suppression (l'état a pu
changer depuis l'inventaire) :

1. sessions à archiver (application) : détacher d'abord celles qu'elles ont
   lancées et qui doivent rester ;
2. copies de travail : `git worktree remove` sans `--force` ; un refus sous Windows
   (fichier occupé) vient d'un serveur ou d'un éditeur ouvert sur la copie ;
3. branches locales ;
4. branches distantes : `git push <distant> --delete <branches>`, après avoir revu
   l'état de chaque PR ;
5. caches et dossiers temporaires, par leur nom ;
6. Docker, par nom ;
7. `git worktree prune` et `git fetch --prune`.

Une commande qui échoue n'est pas forcée : la passer, et le dire au bilan.

## 6. Bilan

Une ligne par élément : supprimé, gardé ou en échec, et pourquoi. L'espace libre
avant et après, mesuré. Ce qui reste à faire par le membre (compactage de Docker,
copies modifiées à trancher).

## Lien avec la clôture d'une session

Ce skill fait l'état du projet ou du poste. La clôture d'une session (documenter,
commiter, prévenir, archiver) en est distincte : côté orchestration, après une
fusion, elle peut appeler la partie projet de ce skill pour les copies et branches
qui restent.

## Pièges

- `git clean -X` efface les fichiers ignorés, donc `.claude/` et les copies de
  travail qui s'y trouvent.
- Une branche « non fusionnée » selon `git merge-base` peut avoir tout son contenu
  dans la principale (fusion par écrasement) : `git cherry` le dit.
- Archiver une session archive aussi les sessions qu'elle a lancées et qui sont à
  l'arrêt ; une copie de travail avec des modifications non commitées est gardée
  sur le disque.
- Sous Windows, un dossier tenu par un processus ne se supprime pas en entier : ce
  qui reste se signale, sans forcer.
- Mesurer avec `du` est lent sur un disque plein : ne mesurer que les candidats, en
  arrière-plan.
