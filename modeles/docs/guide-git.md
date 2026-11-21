# Guide Git — cycle de développement

Chaque changement suit le même chemin : une branche, une pull request relue, puis une
fusion dans `main`. Les commandes Git sont données à chaque étape ; l'équivalent en
boutons VS Code est indiqué quand il existe.

```mermaid
flowchart TD
    A[1. Partir de main à jour] --> B[2. Créer une branche]
    B --> C[3. Travailler avec Claude Code<br/>plan validé, code, tests, relecture]
    C --> D[4. Committer]
    D --> E[5. Publier la branche]
    E --> F[6. Ouvrir la pull request]
    F --> G{7. Relecture}
    G -- Changements demandés --> H[Corriger sur la même branche<br/>commit + push]
    H --> G
    G -- Approuvée --> I[8. Fusionner : Squash and merge]
    I --> J[9. Revenir sur main et faire le ménage]
    J --> A
```

La boucle de relecture se répète jusqu'à l'approbation ; seule une pull request
approuvée est fusionnée dans `main`.

## Règles d'or

- **On ne committe jamais directement sur `main`.** Aujourd'hui, c'est le hook local
  `no-commit-to-branch` qui l'empêche. Le plan GitHub Free ne permet pas de protéger
  `main` sur un dépôt privé ; la règle GitHub (Settings → Rules → Rulesets, « Require a
  pull request before merging ») sera activée au passage au plan Team. Ce hook
  n'empêche pas un envoi direct (`git push origin feat/x:main`) : un hook Git
  `pre-push` le refuse aux humains (`docs/securite.md`, « Risques connus des postes
  de travail »), et le module « garde-fous de Claude Code » le refuse à Claude,
  avec les fusions.
- **Une branche = un sujet.** Un nouveau besoin découvert en cours de route mérite sa
  propre branche.
- **Le `.env` ne part jamais sur GitHub.** S'il y part par erreur, le retirer ne suffit
  pas : il faut changer immédiatement tous les secrets qu'il contenait, car ils restent
  lisibles dans l'historique.
- **On relit ce que Claude Code a écrit** avant de le committer. Des tests qui passent
  ne remplacent pas une relecture.
- **`legacy/` ne se modifie jamais.** C'est la copie de référence du logiciel repris, s'il y en a un ; les hooks
  qui corrigent les fichiers l'ignorent.

## 1. Partir de `main` à jour

1. Vérifier qu'aucun travail n'est en cours : `git status` doit indiquer « nothing to
   commit ». Sinon, committer ou terminer ce travail d'abord : Git refuse de changer de
   branche, ou les modifications vous suivent sur l'autre branche.
2. Passer sur `main` : `git switch main`. Dans VS Code : clic sur le nom de la branche
   en bas à gauche, puis `main`.
3. Récupérer les dernières nouveautés : `git pull`. Dans VS Code : bouton **Sync**.
4. Si un collègue a ajouté une bibliothèque ou une variable, mettre à jour son
   environnement : réinstaller les dépendances (la commande sera précisée quand le
   backend sera initialisé), et comparer son `.env` avec `.env.example`.

## 2. Créer une branche

Commande : `git switch -c feat/export-pdf`. Dans VS Code : nom de la branche en bas à
gauche → *Create new branch*.

Deux conventions coexistent, à ne pas mélanger : la **branche** utilise une barre
oblique, le **message de commit** des parenthèses.

| Préfixe | Signification | Nom de branche | Message de commit |
| --- | --- | --- | --- |
| `feat` | Nouvelle fonctionnalité | `feat/export-pdf` | `feat(reports): ajoute l'export PDF` |
| `fix` | Correction de bug | `fix/calcul-performances` | `fix(market): corrige le calcul des performances` |
| `docs` | Documentation uniquement | `docs/claude-md` | `docs: ajoute CLAUDE.md` |
| `chore` | Maintenance et configuration, sans effet sur le comportement de l'application | `chore/gitignore` | `chore: complète le .gitignore` |
| `test` | Ajout ou modification de tests | `test/isolation-locataires` | `test(tenants): vérifie l'isolation entre locataires` |
| `refactor` | Réorganisation du code sans changer ce qu'il fait | `refactor/service-collecte` | `refactor(market): extrait le service de collecte` |
| `boost` | Module « mode boosté » : PR d'un plan du mode boosté, ouverte par Claude Code sans accord à chaque PR (« PR empilées », plus bas) | `boost/<nom>/<sujet>` | selon son contenu : `feat(...)`, `fix(...)`… |

Nom de branche, et plus généralement nom de tout fichier ajouté (captures, documents) :
minuscules, mots séparés par des tirets, sans accents, espaces ni caractères spéciaux.
Un nom de branche ne contient jamais de donnée personnelle ni de donnée d'un client
(nom, entreprise, montant) : il reste dans l'historique du dépôt, et dans le
comptage des jetons si l'équipe le tient (`docs/consommation-ia/`). Une branche au
nom automatique (créée par un outil) est renommée avant toute PR.

## 3. Travailler avec Claude Code

1. Rédiger la demande en trois parties : la tâche, le contexte utile, les scénarios
   de vérification (méthode et exemple dans `docs/guide-prompting.md`).
2. Demander d'abord un **plan**, le relire et le valider avant de laisser Claude Code
   écrire le code. Claude Code ne crée ni ne modifie aucun fichier tant que le plan n'a
   pas été validé explicitement. Une question posée à Claude Code appelle une
   explication, pas une modification. Si c'est arrivé quand même, voir « En cas de
   problème ».
3. Lui faire lancer les **tests**.
4. **Relire soi-même les changements** : `git diff`, ou l'onglet *Source Control* de VS
   Code, fichier par fichier.
5. **Lancer l'application et tester à la main** ce qui a changé.
6. Tenir à jour les fichiers partagés : `.env.example` si une variable a été ajoutée au
   `.env`, le fichier des dépendances si une bibliothèque a été installée.
7. Committer souvent, à chaque étape qui fonctionne, plutôt qu'un seul gros commit à la
   fin.

## 4. Committer

1. Voir ce qui a changé : `git status`. Repérer tout fichier inattendu, et surtout un
   `.env` ou une archive (zip).
2. Ajouter les fichiers **un par un** : `git add chemin/du/fichier`. `git add .` ajoute
   tout ce que `git status` montre, y compris des fichiers créés par erreur ; si vous
   l'utilisez, relancez `git status` juste après pour vérifier.
3. Committer avec un message préfixé : `git commit -m "feat(reports): ajoute l'export PDF"`.
4. Les **hooks pre-commit** vérifient automatiquement le code :
    - s'ils échouent, **rien n'est committé** : corriger, refaire `git add`, puis
      relancer le commit ;
    - s'ils corrigent eux-mêmes des fichiers (« files were modified by this hook »),
      relire les corrections, refaire `git add` sur ces fichiers et relancer le commit ;
    - « Passed » : contrôle réussi ; « Skipped » : contrôle sans objet pour ces
      fichiers ; « Failed » : contrôle en échec.

Pour corriger le dernier commit (message ou fichier oublié), voir « Corriger un
commit ». Ce n'est pas une étape du parcours normal.

## 5. Publier la branche

| Situation | Commande | VS Code |
| --- | --- | --- |
| Premier envoi de la branche | `git push -u origin feat/export-pdf` | **Publish Branch** |
| Envois suivants | `git push` | **Sync** |
| Après un `--amend` d'un commit déjà publié | `git push --force-with-lease` | — (ne pas utiliser **Sync**) |

`--force-with-lease` réécrit l'historique en ligne : **uniquement sur sa propre branche,
jamais sur `main`**, et seulement si personne d'autre ne l'a récupérée.

## 6. Ouvrir la pull request

1. Sur GitHub, bouton **Compare & pull request** (affiché après le premier envoi), ou
   onglet *Pull requests* → *New pull request*.
2. Vérifier que la pull request vise **`main`** (champ *base*).
3. **Titre** au même format qu'un commit : `feat(reports): ajoute l'export PDF`.
4. **Description** : le modèle du dépôt (`.github/pull_request_template.md`) la
   pré-remplit (Pourquoi, Ce qui change, Ce qui
   est touché, Choix, Ce qui peut casser, Scénarios de vérification, Raccourcis, Non
   vérifié / risques, Points d'attention). Claude Code la prépare avec le skill
   `preparer-la-pr` : « Prépare la pull request de cette branche par rapport à main ».
5. Travail pas encore prêt à être relu : l'indiquer dans le titre (« [WIP] ») ou la
   description. Les pull requests en brouillon (*Create draft pull request*) ne sont
   disponibles sur un dépôt privé qu'avec le plan Team.
6. Si des vérifications automatiques tournent sur GitHub (CI), attendre qu'elles soient
   vertes avant de demander une relecture.

## 7. Faire relire

Qui relit quoi : <à adapter : pour chaque membre, qui relit ses PR, et ce que cette
relecture couvre>. Deux repères tirés du projet d'origine :

- **Une relecture par un autre membre est la règle par défaut.** Le relecteur relit
  la cohérence d'ensemble de la PR, code compris, et son approbation autorise la
  fusion. Il fait aussi un **premier filtre métier** avant le responsable métier :
  un doute qu'il ne peut pas trancher va dans `docs/points-a-valider.md`, au numéro
  suivant, avec le nom de qui le signale.
- **Une équipe peut décider qu'un membre relit lui-même ses PR**, s'il en a les
  compétences : il les relit alors dans leur ensemble (la cohérence, pas ligne par
  ligne) avant de les fusionner, et demande une relecture au cas par cas. Cette
  décision s'écrit ici, datée, avec son décideur.

1. Demander la relecture : champ **Reviewers** de la pull request.
2. Le relecteur commente, puis choisit *Approve* ou *Request changes*. Chaque
   remarque montre un cas concret et indique sa gravité : à corriger avant fusion, à
   corriger de préférence, ou suggestion. Claude Code peut préparer une relecture avec
   le skill `relire-une-pr`, de préférence dans une nouvelle conversation ; elle
   complète la relecture humaine, elle ne la remplace pas.
3. Pour traiter une remarque : corriger **sur la même branche**, committer, puis
   `git push`. La pull request se met à jour toute seule : inutile d'en ouvrir une
   nouvelle.
4. Marquer chaque remarque traitée avec **Resolve conversation**.
5. On ne fusionne qu'après une **approbation**, sauf une PR qu'un membre relit
   lui-même selon la règle ci-dessus.

### Corrections du relecteur

Ces allers-retours servent aussi à trouver des bugs. Quand le relecteur trouve un
problème :

- **PR pas encore fusionnée** : la correction va dans la branche de cette PR, qui
  garde ainsi tout son sujet (une PR = un sujet). Si d'autres PR sont empilées
  dessus : skill `completer-une-pr-empilee` (module « PR empilées »).
- **Code déjà fusionné dans `main`** : une nouvelle PR partie de `main` (`fix/...`
  pour un bug, en suivant le skill `corriger-un-bug` : le test qui échoue d'abord).

## 8. Fusionner

**Qui fusionne** : <à adapter : par exemple le relecteur, juste après avoir
approuvé>. Dans tous les cas, la CI doit être verte.

1. **Si `main` a avancé** depuis la création de la branche (un collègue a fusionné
   entre-temps), mettre la branche à jour : bouton **Update branch** sur la pull
   request, ou en local `git pull origin main` puis `git push`. Relancer ensuite les
   tests.
2. **En cas de conflit** (deux personnes ont modifié les mêmes lignes) : le résoudre en
   local dans VS Code, avec l'aide de Claude Code si besoin, tester, committer, puis
   `git push`.
3. Fusionner avec **Squash and merge** : toute la branche devient un seul commit sur
   `main`, avec le titre de la pull request pour message, modifiable à ce moment-là.
   L'historique de `main` reste lisible.
   **Attention** : GitHub coche par défaut « Create a merge commit ». Ouvrir le menu
   du bouton vert, choisir **« Squash and merge »**, puis valider.
4. Cliquer sur **Delete branch** sur GitHub.
5. **Prévenir l'équipe** si la fusion demande une action de leur part :
    - nouvelle variable dans `.env` → la reporter dans son `.env` ;
    - nouvelle bibliothèque → réinstaller les dépendances ;
    - modification de la base de données → lancer la migration.

## 9. Revenir sur `main` et faire le ménage

1. `git switch main` puis `git pull` (ou **Sync** dans VS Code) : `main` contient
   maintenant votre travail.
2. Supprimer la branche locale, que *Delete branch* sur GitHub ne supprime pas :
   `git branch -d feat/export-pdf`.
3. Nettoyer les références aux branches supprimées sur GitHub : `git fetch --prune`.
4. Retour à l'étape 1 pour le sujet suivant.

## PR empilées

Une branche peut partir d'une autre branche pas encore fusionnée, pour avancer sans
attendre une relecture : c'est une **PR empilée**. <à adapter : dire si l'équipe retient
cette pratique, et depuis quand.>

Module « PR empilées » : skill `completer-une-pr-empilee` et contrôle de la pile
(`stack_status.py`, rangé dans le dossier du skill `archiver-les-conversations`,
avec lequel il se copie). Commande du contrôle, depuis la racine du dépôt, après un
`git fetch` :

```bash
uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/stack_status.py
```

Il ne fait que lire. Il dit où est le haut de la pile sur GitHub (la PR qui ne sert
de base à aucune autre), si la branche est posée dessus (sinon, il affiche la
commande pour la reposer) et quelles autres branches locales non envoyées partent du
même point. Codes de sortie : 0 rien à reposer, 1 branche à reposer ou à compléter,
2 GitHub ou Git n'a pas permis de vérifier.

- **Créer** : `git switch -c chore/suite chore/precedente`. La PR vise la branche
  précédente (champ *base*), pas `main` ; sa description le signale et donne l'ordre
  de fusion. Claude Code lance le contrôle de la pile dès le plan, avant de proposer
  la branche de départ (skill `preparer-une-modification`, section 2), et au début
  de chaque conversation de travail (`CLAUDE.md`, « Git »).
- **Partir du haut de la pile.** Une nouvelle branche part du haut de la pile, pas
  d'une PR plus basse. Sinon l'archive des conversations est refusée après
  l'ouverture (module « conversations et jetons ») et il faut reposer la PR, forcer
  l'envoi et résoudre un conflit dans `docs/bienvenue.md` (constaté plusieurs fois
  dans le projet d'origine). Claude Code le vérifie de lui-même avant de demander
  l'accord d'envoyer (skill `preparer-la-pr`, section 6, qui donne aussi l'ordre
  complet de la publication).
- **Remettre en une seule ligne une pile à deux hauts.** Deux PR ouvertes depuis la
  même PR (B et C posées sur A) donnent deux hauts ; le contrôle l'annonce par
  « Hauts de la pile (plusieurs piles) ». Une nouvelle branche ne peut alors pas se
  poser sur les deux : sur C seule, elle perdrait les commits de B, et son archive
  serait refusée (elle n'aurait pas celle de B). On repose donc l'une des deux PR
  sur l'autre, puis la nouvelle branche sur le haut obtenu. Marche à suivre (Claude
  Code la suit si on lui demande « Remets la pile en une seule ligne »), chaque
  envoi avec l'accord de l'auteur de la PR :
  1. **Voir l'état** : `git fetch`, puis le contrôle ci-dessus. Arbre de travail
     propre (`git status`), branche locale à déplacer identique à GitHub
     (`git rev-parse B origin/B`).
  2. **Choisir la PR à déplacer.** `git log --oneline origin/A..origin/B` et
     `git log --oneline origin/A..origin/C` montrent ce que chacune apporte ; les
     fichiers qu'elles ont en commun annoncent les conflits. Déplacer de préférence
     la sienne : réécrire la PR d'un autre se décide avec lui. Ici, B va sur C.
  3. **Noter l'ancienne pointe** de B : `git rev-parse B` (elle protège l'envoi
     forcé, étape 8).
  4. **Reposer B** : `git rebase --onto origin/C origin/A B`. Seuls les commits
     propres à B sont rejoués (`--onto` : voir le skill `completer-une-pr-empilee`,
     section 4). Un commit déjà présent dans C est sauté de lui-même (« patch
     contents already upstream »).
  5. **Conflits** : dans les documents communs (`bienvenue.md`, listes de contrôle,
     dates), garder les deux apports, dans l'ordre de la nouvelle pile (celui de C
     d'abord) ; `git add`, puis `git rebase --continue`. Fichiers de jetons ou de
     conversations : ne pas résoudre à la main, relancer le comptage ou l'export.
  6. **Vérifier que B apporte toujours la même chose** : comparer ses changements
     avant et après, `diff <(git diff origin/A origin/B) <(git diff origin/C B)`.
     Ne doivent rester que des différences attendues (ce que C avait déjà fait).
  7. **Corriger ce que la repose rend faux**, dans un commit sur B : par exemple une
     phrase qui décrit l'ordre de la pile.
  8. **Envoyer B et changer sa base** :
     `git push --force-with-lease=B:<ancienne pointe> origin B` (refusé si
     quelqu'un a poussé entre-temps : s'arrêter et demander), puis
     `gh pr edit <n° de B> --base C`, et une ligne dans la description de B (« reposée
     sur la #… le … », nouvel ordre de fusion).
  9. **Reposer les branches posées sur B**, s'il y en a, de bas en haut :
     `git rebase --onto B <ancienne pointe de B> <branche>`.
  10. **Contrôler** : relancer le contrôle, qui doit répondre 0 et un seul haut.
  11. **Prévenir** ceux qui ont B sur leur poste : `git fetch`, puis
      `git reset --hard origin/B` (seulement sans travail non envoyé dessus), jamais
      `git pull`. L'auteur de C pose sa prochaine PR sur le nouveau haut.

  > **Exemple du projet d'origine, pour illustrer** (ce n'est pas une règle : chaque
  > cas se décide avec les personnes concernées). Deux membres avaient ouvert chacun
  > une PR depuis la même PR : la pile avait deux hauts, ce que le contrôle a montré
  > au moment de préparer la PR suivante. La poser sur un seul des deux hauts lui
  > aurait fait perdre les commits de l'autre, dont son archive. Choix fait :
  > reposer l'une des deux PR sur l'autre (conflit dans `bienvenue.md`, les deux
  > entrées gardées), puis la nouvelle PR sur le haut obtenu.

- **Relire et fusionner dans l'ordre**, de la plus ancienne à la plus récente ; jamais
  une PR avant celle qu'elle vise.
- **Après chaque fusion** (Squash and merge, puis *Delete branch*) : GitHub redirige
  la PR suivante vers `main`, mais elle contient encore les commits d'origine de la
  branche fusionnée, que le squash a remplacés par un seul. Il faut donc la reposer
  sur `main` :
  1. garder la branche fusionnée en local jusqu'à la fin de l'opération ;
  2. `git fetch`, puis
     `git rebase --onto origin/main chore/precedente chore/suite` ;
  3. résoudre les conflits éventuels (souvent dans les documents communs : page
     d'accueil, `docs/outils.md`), relancer les tests ;
  4. `git push --force-with-lease`, puis vérifier que la PR vise bien `main`.

  Le plus simple : demander à Claude Code « La PR #N vient d'être fusionnée, repose la
  PR suivante sur main ».
- **Une correction issue de la relecture d'une PR va dans cette PR**, même si
  d'autres PR sont empilées au-dessus : chaque PR se relit et se valide en entier,
  elle doit contenir tout son sujet. Les PR du dessus sont ensuite reposées sur la
  nouvelle version, chacune à son tour : plus la pile est haute, plus cela coûte. Le
  plus simple : demander à Claude Code « Ajoute cette correction à la PR #N » (skill
  `completer-une-pr-empilee`).
- **Récupérer une PR reposée** sur son poste : `git fetch`, puis `git reset --hard
  origin/<branche>` sur cette branche (seulement sans travail non envoyé dessus),
  jamais `git pull`, qui mélangerait l'ancien et le nouvel historique.
- **Mode boosté : enchaîner les PR d'un plan sans donner son accord à chaque PR**
  (module « mode boosté », à l'essai, skill `travailler-en-mode-booste`). On demande
  à Claude Code « prépare un plan en mode boosté pour … » : il écrit le plan dans
  `docs/plans-boost/<nom>.md` (les PR, leur ordre, leur base, leurs scénarios, les
  revues prévues) et le présente. Pour le valider, on envoie, seul dans son
  message : `mode boosté : go <nom>`. Claude Code prépare alors chaque PR sur une
  branche `boost/<nom>/<sujet>`, posée sur la précédente, l'envoie et l'ouvre
  lui-même, avec l'étiquette « mode boosté », en suivant toutes les autres règles.
  À l'essai : chaque PR est préparée dans sa propre session, qui n'envoie rien ; la
  conversation où le plan a été validé envoie et ouvre. Il s'arrête et prévient au
  moindre écart (test rouge, conflit, tâche hors du plan…) et toutes les 5 PR ;
  `mode boosté : stop` l'arrête. La relecture et la fusion ne changent pas : une PR
  boostée se relit et se fusionne comme les autres, dans l'ordre de la pile. Le hook
  `push_guard.py` refuse à Claude tout envoi hors du plan, et `main` dans tous les
  cas.

## Lire `git status`

| Message | Signification |
| --- | --- |
| up to date | Identique à GitHub |
| ahead by N commits | Commits locaux pas encore envoyés : `git push` |
| behind by N commits | Nouveautés sur GitHub : `git pull` |
| have diverged | Historiques local et distant différents, souvent après un `--amend` d'un commit déjà publié : voir « Corriger un commit » |
| Changes to be committed | Fichiers sélectionnés pour le prochain commit |
| Changes not staged for commit | Fichiers modifiés mais pas sélectionnés (les hooks peuvent en produire) |
| Untracked files | Nouveaux fichiers que Git ne suit pas encore |

## Corriger un commit

Règle générale : une fois un commit envoyé sur GitHub, on corrige par un **nouveau
commit**. Exception : le dernier commit de sa propre branche, que personne d'autre n'a
récupérée.

| Situation | Commandes |
| --- | --- |
| Changer le message du dernier commit, pas encore envoyé | `git commit --amend -m "nouveau message"` |
| Changer le message du dernier commit, déjà envoyé | `git commit --amend -m "nouveau message"` puis `git push --force-with-lease` |
| Ajouter des fichiers oubliés au dernier commit | `git add <fichiers>` puis `git commit --amend -m "..."` (puis `git push --force-with-lease` s'il était déjà envoyé) |
| Plusieurs corrections après un `--amend` pas encore envoyé | Tout regrouper : `git add <fichiers>`, `git commit --amend -m "..."`, puis un seul `git push --force-with-lease` |
| Annuler le dernier commit en gardant les fichiers, pas encore envoyé | `git reset --soft HEAD~1` |
| Corriger le message sans réécrire l'historique | Le réécrire au moment du **Squash and merge** |

Avant un `--amend`, vérifier avec `git status` qu'aucun fichier non voulu n'est
sélectionné : il serait intégré au commit.

## ⚠️ En cas de problème

| Situation | Que faire |
| --- | --- |
| J'ai commencé à travailler sur `main`, rien n'est committé | `git switch -c feat/nom-court` : les modifications partent sur la nouvelle branche. |
| J'ai committé sur `main` sans pousser | `git switch -c feat/nom-court` (le commit part avec la branche), puis `git switch main` et `git reset --hard origin/main`. À faire seulement si `git status` est propre : `--hard` efface les modifications non committées. |
| Claude Code a créé ou modifié des fichiers sans que le plan ait été validé (rien n'est committé) | 1. Voir ce qui a changé : `git status`, puis `git diff`. 2. Décider : garder, ou annuler. 3. Pour annuler une modification : `git restore chemin/du/fichier`. 4. Pour supprimer un fichier créé (marqué *untracked*) : le supprimer à la main. 5. Rappeler à Claude Code la règle : présenter la logique et attendre la validation avant de créer ou modifier quoi que ce soit. |
| Git refuse de changer de branche (« local changes would be overwritten ») | Committer le travail en cours, ou le mettre de côté : `git stash`, changer de branche, puis `git stash pop --index` (`--index` conserve les fichiers sélectionnés). |
| `git push` refusé (« rejected », « fetch first ») **sans avoir fait de `--amend`** | Quelqu'un a poussé sur la même branche : `git pull`, puis `git push`. |
| `git push` refusé (« non-fast-forward ») **après un `--amend`** | Normal : l'historique a été réécrit. `git push --force-with-lease`. **Surtout pas** de `git pull` ni de **Sync** : ils créeraient un doublon du commit. |
| `git push --force-with-lease` refusé avec le mot « stale » | Quelqu'un a envoyé des modifications sur la branche entre-temps. Ne pas forcer autrement : s'arrêter et demander. |
| Conflit après un `git pull` | VS Code surligne les zones en conflit : choisir *Accept Current*, *Accept Incoming* ou *Accept Both*, tester, puis `git add` et `git commit`. |
| La CI est rouge sur ma PR | Onglet *Checks* de la PR, cliquer sur le job en échec et lire le message. Un hook a corrigé un fichier : `pre-commit run --all-files` sur son poste, committer, pousser. Alerte sans rapport apparent avec la modification : voir « Limites connues de la CI » dans `docs/outils.md`. Ne pas fusionner tant que la CI est rouge. |
| Un hook a modifié des fichiers de `legacy/` | Ne pas committer ces modifications : `git restore chemin/du/fichier`, puis vérifier que `legacy/` est bien exclu des hooks dans `.pre-commit-config.yaml`. |
| Une archive ou un fichier personnel est sélectionné | `git restore --staged chemin/du/fichier`, puis le supprimer ou le déplacer hors du dépôt. |
| Un `.env` a été committé mais pas poussé | `git rm --cached .env`, vérifier que `.env` figure dans `.gitignore`, puis `git commit --amend`. |
| Un `.env` est parti sur GitHub | Changer **immédiatement** tous les secrets qu'il contient (clés, mots de passe, jetons), puis prévenir l'équipe et inscrire l'incident dans `docs/securite.md` (« En cas d'incident »). |
| Quelque chose qui marchait ne marche plus, sans savoir depuis quand | Voir « Retrouver le commit fautif » ci-dessous. |
| Le terminal s'arrête sur `:` ou `(END)` | Affichage page par page : Espace pour continuer, `q` pour quitter, ou `git --no-pager <commande>` pour tout afficher d'un coup. |

En cas de doute, demander à Claude Code d'expliquer la situation (`git status`, message
d'erreur) **avant** de lancer une commande qui efface ou réécrit.

## Retrouver le commit fautif

Quand quelque chose qui marchait ne marche plus (un calcul faux, un écran lent) et
qu'on ne sait pas depuis quand, `git bisect` retrouve le commit fautif en coupant
l'historique en deux à chaque essai : une cinquantaine de commits se vérifient en six
essais environ. Sur `main`, chaque commit correspond à une pull request (« Squash and
merge ») : le coupable trouvé est directement une pull request.

**À la main**

1. Vérifier que `git status` est propre (sinon committer, ou `git stash`).
2. `git bisect start`
3. `git bisect bad` : la version actuelle est fautive.
4. `git bisect good <commit>` : une version où ça marchait, repérée avec
   `git log --oneline`.
5. Git se place sur une version intermédiaire : tester, puis répondre
   `git bisect good` ou `git bisect bad`. Recommencer jusqu'au message
   « … is the first bad commit ».
6. **Toujours terminer** par `git bisect reset`, qui ramène sur la branche de départ.

**Automatiquement**, avec un test qui détecte le problème :

```bash
git bisect start
git bisect bad
git bisect good <commit>
git bisect run pytest chemin/du/test.py
git bisect reset
```

Pendant les sauts, la base de données locale de développement peut ne plus
correspondre au code. La version automatique évite ce problème : pytest crée sa propre
base de test à chaque essai.

## Aide-mémoire des commandes

| Étape | Commande |
| --- | --- |
| 1. Partir de `main` à jour | `git status` · `git switch main` · `git pull` |
| 2. Créer une branche | `git switch -c feat/nom-court` |
| 3. Relire les changements | `git diff` |
| 4. Committer | `git status` · `git add chemin/du/fichier` · `git commit -m "feat(scope): message"` |
| Corriger le dernier commit | `git commit --amend -m "nouveau message"` |
| Annuler le dernier commit (non envoyé) | `git reset --soft HEAD~1` |
| Mettre son travail de côté | `git stash` · `git stash pop --index` |
| Retrouver le commit fautif | `git bisect start` · `git bisect bad` · `git bisect good <commit>` · … · `git bisect reset` |
| 5. Publier (première fois) | `git push -u origin feat/nom-court` |
| 5. Publier (ensuite) | `git push` · après un amend : `git push --force-with-lease` |
| 8. Mettre la branche à jour | `git pull origin main` · `git push` |
| 9. Faire le ménage | `git switch main` · `git pull` · `git branch -d feat/nom-court` · `git fetch --prune` |
