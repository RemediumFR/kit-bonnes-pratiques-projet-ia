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
- **Une branche envoyée sur GitHub ne se réécrit plus.** Pour la mettre à jour, on y
  intègre sa base par une fusion (`git merge`), puis on l'envoie normalement ; seule
  une branche jamais envoyée se repose (`git rebase`). Ainsi, n'importe quel membre
  peut mettre à jour une PR à tout moment, même celle d'un autre, et `git pull`
  reste sûr pour tous. Seule exception : retirer un secret de l'historique, décidé
  avec chaque membre concerné (`docs/securite.md`, « En cas d'incident »). Avec le
  module « PR empilées », la règle compte encore plus : une autre PR peut être
  posée sur la branche (« PR empilées », « Mettre à jour une PR empilée »).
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

Une discussion avec Claude Code qui ne donnera pas de PR (une question, une idée à
explorer) se tient sur une branche `discussion/...`, par exemple
`discussion/idee-export` : sans commit, jamais envoyée, elle n'aura jamais de PR.
Avec le module « conversations et jetons », son coût apparaît ainsi sous son nom
dans « hors PR » du comptage, au lieu de se mêler à celui d'une PR. Si la discussion
débouche sur un travail, celui-ci part d'une vraie branche (`feat/...`, `docs/...`).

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

Une branche envoyée ne se réécrit plus (« Règles d'or ») : pas d'envoi forcé, même
sur sa propre branche, car un autre membre l'a peut-être récupérée, ou posé une PR
dessus. Un commit envoyé se corrige par un nouveau commit (« Corriger un commit »).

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
5. Travail pas encore prêt à être relu : « [WIP] » en tête du titre. Avec le module
   « PR empilées », s'y ajoute l'étiquette `en-preparation` : c'est la forme d'une
   place réservée dans la pile (« PR empilées », « Réserver sa place dans la pile ») ;
   **ne jamais fusionner une PR qui porte cette étiquette**. Les pull requests en
   brouillon (*Create draft pull request*) ne sont disponibles sur un dépôt privé
   qu'avec une offre payante de GitHub (Team) : vérifier l'offre avant d'en dépendre
   (`gh api orgs/<organisation> --jq .plan.name` pour une organisation,
   `gh api user --jq .plan.name` pour un compte personnel).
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

**Règle provisoire tant que la CI est indisponible** (panne de GitHub, quota ou
facturation épuisés : les jobs sont refusés avant de tourner ; cause dans
`docs/outils.md`, « Limites connues de la CI » ; à valider par l'équipe). Une PR ne
se fusionne que si l'une de ces deux
preuves est écrite dans la PR (description ou relecture) :

- **Contenu déjà vérifié** : son arbre (`git rev-parse <branche>^{tree}`) est
  identique à celui d'une version qui avait la CI verte, par exemple une PR remise
  sur `main` sans conflit.
- **Vérifications faites sur un poste** : lint, types et tests des parties touchées
  (`pre-commit run --all-files`, mypy, pytest ; eslint, build et tests pour
  l'interface), avec la commande et un extrait du résultat. Ce qu'un poste ne
  refait pas (gitleaks sur tout l'historique, Semgrep, selon la CI du projet) est
  déclaré non vérifié dans « Non vérifié / risques ».

La cause de l'indisponibilité et sa date de fin vont dans `docs/outils.md`
(« Limites connues de la CI »).

**Avant de cliquer sur *Squash and merge*, vérifier en haut de la PR qu'elle vise
`main`** (« … into main »). Supprimer la branche fusionnée (*Delete branch*) ne
redirige la PR suivante que vers la base de la PR fusionnée : si celle-ci ne visait
pas `main`, corriger la base d'abord (*Edit*, ou `gh pr edit <n> --base main`). Sans
cette vérification, des PR empilées partent chacune dans la branche du dessous au
lieu de `main` (constaté dans le projet d'origine).

1. **Si `main` a avancé** depuis la création de la branche (un collègue a fusionné
   entre-temps), mettre la branche à jour : bouton **Update branch** sur la pull
   request, ou en local `git pull origin main` puis `git push`. Relancer ensuite les
   tests. Avec le module « PR empilées », pour une PR qui était empilée sur celle
   qu'on vient de fusionner, le bouton échoue presque toujours sur
   `docs/bienvenue.md` : suivre plutôt « PR empilées », « Après chaque fusion ».
2. **En cas de conflit** (deux personnes ont modifié les mêmes lignes) : le résoudre en
   local dans VS Code, avec l'aide de Claude Code si besoin, tester, committer, puis
   `git push`.
3. Fusionner avec **Squash and merge** : toute la branche devient un seul commit sur
   `main`, avec le titre de la pull request pour message, modifiable à ce moment-là.
   L'historique de `main` reste lisible.
   **Attention** : GitHub coche par défaut « Create a merge commit ». Ouvrir le menu
   du bouton vert, choisir **« Squash and merge »**, puis valider.
4. Supprimer la branche fusionnée sur GitHub : bouton **Delete branch**, ou d'office
   avec le réglage du dépôt **« Automatically delete head branches »** (*Settings*,
   *General*, rubrique *Pull Requests*), actif dans le projet d'origine : GitHub
   supprime alors lui-même la branche d'une PR fusionnée. Avec des PR empilées,
   c'est cette suppression qui fait passer la PR suivante sur la base de la PR
   fusionnée (`main`) ; si la branche reste, la PR suivante vise encore la branche
   fusionnée, et sa propre fusion n'arriverait pas dans `main`. <à adapter :
   activer ce réglage une fois, avec les droits d'administration du dépôt.>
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
de base à aucune autre, place réservée comprise), s'il y a plusieurs hauts, si la
branche est posée dessus (sinon, il affiche la commande pour l'y mettre : une
repose pour une branche jamais envoyée, une fusion pour une branche déjà sur
GitHub), si la branche locale a pris du retard sur sa copie GitHub ou si cette
copie a été réécrite (avec la commande sûre pour la récupérer), si une PR qui vise
`main` doit l'intégrer, et quelles autres branches locales non envoyées partent du
même point ; avec `--other-branches`, les autres branches de PR à récupérer
(« Récupérer les branches mises à jour par un autre membre », ci-dessous). Codes
de sortie : 0 rien à faire, 1 branche à mettre à jour ou à compléter, 2 GitHub ou
Git n'a pas permis de vérifier.

- **Créer** : `git switch -c chore/suite chore/precedente`. La PR vise la branche
  précédente (champ *base*), pas `main` ; sa description le signale et donne l'ordre
  de fusion. Claude Code lance le contrôle de la pile dès le plan, avant de proposer
  la branche de départ (skill `preparer-une-modification`, section 2), et au début
  de chaque conversation de travail (`CLAUDE.md`, « Git »).
- **Mettre à jour une PR empilée : intégrer, ne pas reposer.**
  - **Pourquoi.** Reposer (`git rebase`) une branche envoyée oblige à un envoi
    forcé : les commits changent d'identifiant, les PR posées dessus doivent être
    reposées à leur tour, et un membre qui a la branche sur son poste récupère des
    doublons à son prochain `git pull`, avec son travail non envoyé à replacer à la
    main. Si deux membres reposent la même pile au même moment, l'un écrase
    l'autre. Le projet d'origine a frôlé ce cas : des commits ajoutés à une PR du
    bas, pendant qu'un autre membre reposait toute la pile au-dessus.
  - **Règle.** Une branche qui est sur GitHub ne se réécrit plus : on y intègre sa
    base par une fusion, puis on l'envoie normalement. Une branche jamais envoyée
    se repose, comme avant. Toute PR réservée étant envoyée dès sa création (commit
    vide, « Réserver sa place dans la pile » ci-dessous), presque toutes les mises
    à jour se font donc par fusion.
  - **Pourquoi c'est sûr à tout moment.** Une fusion ne fait qu'ajouter un commit :
    rien n'est réécrit. N'importe quel membre peut mettre à jour la PR d'un autre.
    Si deux membres envoient en même temps, Git refuse le second envoi
    (« non-fast-forward ») : celui-là récupère d'abord (`git merge --no-edit
    origin/<branche>`, ou `git pull`), puis renvoie, sans rien perdre. Pour
    récupérer le travail d'un autre, `git pull` suffit : pas de doublon, et le
    travail non envoyé reste en place. Vérifié dans le projet d'origine sur un
    dépôt jetable (deux postes, pile de trois branches) : ces trois cas, sans perte
    ni doublon.
  - **Ce que ça coûte.** Des commits de fusion dans l'onglet *Commits* des PR ; ils
    disparaissent au « Squash and merge ». Sur GitHub, la PR du dessus reste juste
    sans être mise à jour : elle ne montre que ses propres changements.
  - **Corriger une PR du milieu** (skill `completer-une-pr-empilee`) : le commit va
    sur sa branche (envoi normal), puis chaque PR du dessus, de bas en haut, intègre
    la PR juste en dessous (`git switch <branche>`, `git merge --no-edit
    origin/<branche du dessous>`, envoi normal), jusqu'au haut de la pile. On
    s'arrête au premier conflit dans le code d'un autre membre : on lui laisse la
    suite, par un commentaire sur sa PR. Ordre de grandeur mesuré dans le projet
    d'origine : 60 fusions en cascade en un peu plus d'une minute en local, envois
    non compris.
  - **Conflits** : dans les documents communs (`bienvenue.md`, listes de contrôle,
    dates), garder les deux apports, sans doublon ; fichiers de jetons ou de
    conversations (module « conversations et jetons ») : fusionnés seuls par le
    pilote de fusion des archives (réglé une fois par poste, skill
    `archiver-les-conversations`, section 2) ; un conflit sur ces fichiers veut
    dire que le pilote n'est pas réglé : jamais de résolution à la main ; dans le
    code : résoudre, relancer les tests, ou `git merge --abort` et demander.
  - **Exception : une réécriture obligatoire**, par exemple pour retirer un secret
    de l'historique (`docs/securite.md`, « En cas d'incident »). Elle se décide avec
    chaque membre concerné, qui récupère ensuite avec la commande que le contrôle
    affiche pour une copie réécrite (elle ne rejoue que les commits non envoyés) ;
    jamais `git pull` dans ce cas.
  - **Récupérer les branches mises à jour par un autre membre.** Chacun met à jour
    des branches que les autres ont sur leur poste : au démarrage de chaque
    session, le hook `stack_guard.py` (module « garde-fous de Claude Code ») liste
    les autres branches locales ayant une PR ouverte dont la copie GitHub a des
    commits en plus (sans ce module : lancer soi-même `stack_status.py
    --other-branches` après un `git fetch`), une ligne par branche avec sa
    commande :
    `git merge --ff-only` si la branche est seulement en retard, une fusion s'il y
    a aussi du travail non envoyé, `git rebase --onto` qui ne rejoue que les
    commits non envoyés si la copie a été réécrite. Au plus cinq branches
    (`--limit`, `0` pour toutes), les plus simples d'abord, puis le nombre restant
    et la commande de la liste complète. Rien n'est récupéré seul : Claude propose,
    l'humain valide. La commande se lance dans la copie de travail où la branche
    est ouverte (`git worktree list`) ; `git switch`, en tête, échoue sans rien
    changer ailleurs. Toutes les branches sont lues en un seul appel à Git, pour
    que la liste reste rapide avec beaucoup de branches.
- **Réserver sa place dans la pile.** Deux membres qui préparent chacun une PR sur
  le même haut, sans se voir, créent deux hauts de pile, à remettre en une ligne
  (cas constaté dans le projet d'origine). Le contrôle avant l'envoi arrive trop
  tard : le travail est déjà fait sur la même base. GitHub sert donc de **mémoire
  commune de l'ordre des PR**, la même pour tous les postes :
  - dès que le plan d'une PR est validé, avant d'écrire le code, on ouvre sa PR sur
    le haut de la pile, avec un commit vide, « [WIP] » dans le titre et l'étiquette
    `en-preparation` (marche à suivre : skill `preparer-une-modification`,
    section 7). Elle devient le haut de la pile : le membre suivant pose sa branche
    dessus, et le contrôle l'affiche (« Haut de la pile : PR #N (…)
    [en préparation] ») ;
  - la validation du plan vaut accord pour cette seule réservation ; le passage en
    « prête à relire » (étiquette retirée, titre sans « [WIP] ») demande l'accord
    habituel ;
  - **une PR `en-preparation` ne se relit ni ne se fusionne** : sur un dépôt privé
    en offre gratuite, GitHub ne sait pas l'empêcher, seuls l'étiquette et le titre
    le signalent ;
  - **une seconde pile voulue** (deux sujets indépendants développés en parallèle)
    porte l'étiquette `pile-parallele` sur la PR qui l'ouvre ; elle vaut pour toutes
    les PR posées au-dessus. Décision humaine, notée dans le plan ;
  - **plusieurs hauts sans cette étiquette** sont une anomalie : le contrôle refuse
    alors tout envoi (code 1), même d'une branche posée sur l'un des hauts, et le
    hook de démarrage l'affiche (module « garde-fous de Claude Code »). On remet
    la pile en une seule ligne (ci-dessous) ou on pose l'étiquette ;
  - **ce qui reste à faire après l'ouverture** (par exemple l'archive et les
    jetons, avec le module « conversations et jetons », ou `bienvenue.md`) est une
    case à cocher dans la description de la PR, visible de tous ;
  - les deux étiquettes se créent une fois sur GitHub (écriture, avec l'accord d'un
    membre) ;
  - **limites** : deux réservations à quelques secondes d'écart donnent encore deux
    hauts (le contrôle le détecte ensuite, il ne l'empêche pas) ; une réservation
    abandonnée se ferme, et la PR posée dessus intègre la PR du dessous, puis change
    de base ; plus les PR du bas restent longtemps en préparation, plus une
    correction déclenche de fusions en cascade (skill `completer-une-pr-empilee`).
- **Partir du haut de la pile.** Une nouvelle branche part du haut de la pile, pas
  d'une PR plus basse. Sinon il faut mettre la PR à jour après l'ouverture et
  résoudre un conflit dans `docs/bienvenue.md` (constaté plusieurs fois dans le
  projet d'origine, quand l'archive des conversations était refusée hors du haut
  de la pile ; avec le pilote de fusion des archives, module « conversations et
  jetons », l'archive se fait sur toute PR de la pile). Claude Code le vérifie de
  lui-même avant de demander l'accord d'envoyer (skill `preparer-la-pr`, section 6, qui donne aussi l'ordre complet de
  la publication).
- **Remettre en une seule ligne une pile à deux hauts.** Deux PR ouvertes depuis la
  même PR (B et C posées sur A) donnent deux hauts ; le contrôle l'annonce par
  « Hauts de la pile (plusieurs piles) » et, sans étiquette `pile-parallele`,
  refuse tout envoi jusqu'à ce que ce soit réglé. Une nouvelle branche ne peut
  alors pas se poser sur les deux : sur C seule, elle perdrait les commits de B
  (dont son archive, avec le module « conversations et jetons »). On intègre donc l'une
  des deux PR dans l'autre, puis la nouvelle branche se pose sur le haut obtenu.
  Marche à suivre (Claude Code la suit si on lui demande « Remets la pile en une
  seule ligne ») ; rien n'est réécrit, mais changer la base de la PR d'un autre se
  fait avec son accord :
  1. **Voir l'état** : `git fetch`, puis le contrôle ci-dessus. Arbre de travail
     propre (`git status`) ; le contrôle signale une branche locale qui n'est pas à
     jour de GitHub.
  2. **Choisir la PR à déplacer.** `git log --oneline origin/A..origin/B` et
     `git log --oneline origin/A..origin/C` montrent ce que chacune apporte ; les
     fichiers qu'elles ont en commun annoncent les conflits. Déplacer de préférence
     la sienne. Ici, B va sur C.
  3. **Intégrer C dans B** : `git switch B`, puis `git merge --no-edit origin/C`.
  4. **Conflits** : dans les documents communs (`bienvenue.md`, listes de contrôle,
     dates), garder les deux apports, dans l'ordre de la nouvelle pile (celui de C
     d'abord) ; `git add`, puis `git merge --continue`. Fichiers de jetons ou de
     conversations : fusionnés seuls par le pilote de fusion des archives ; un
     conflit sur eux veut dire que le pilote n'est pas réglé : `git merge
     --abort`, le régler, relancer la fusion (skill `archiver-les-conversations`,
     section 2), jamais de résolution à la main.
  5. **Vérifier que B apporte toujours la même chose** : comparer ses changements
     avant et après, `diff <(git diff origin/A origin/B) <(git diff origin/C B)`.
     Ne doivent rester que des différences attendues (ce que C avait déjà fait).
  6. **Corriger ce que le déplacement rend faux**, dans un commit sur B : par
     exemple une phrase qui décrit l'ordre de la pile.
  7. **Envoyer B et changer sa base** : `git push` (normal), puis
     `gh pr edit <n° de B> --base C`, et une ligne dans la description de B
     (« posée sur la #… le … », nouvel ordre de fusion).
  8. **Branches posées sur B** : rien à faire tout de suite, leur PR reste juste.
     Elles intègrent B (fusion) quand leur auteur en a besoin.
  9. **Contrôler** : relancer le contrôle, qui doit répondre 0 et un seul haut.
  10. **Prévenir** ceux qui ont B sur leur poste : `git pull` suffit. L'auteur de C
      pose sa prochaine PR sur le nouveau haut.

  > **Exemple du projet d'origine, pour illustrer** (ce n'est pas une règle : chaque
  > cas se décide avec les personnes concernées). Deux membres avaient ouvert chacun
  > une PR depuis la même PR : la pile avait deux hauts, ce que le contrôle a montré
  > au moment de préparer la PR suivante. La poser sur un seul des deux hauts lui
  > aurait fait perdre les commits de l'autre, dont son archive. Choix fait : placer
  > l'une des deux PR sur l'autre (conflit dans `bienvenue.md`, les deux entrées
  > gardées), puis la nouvelle PR sur le haut obtenu. C'était alors par repose ; la
  > même opération se fait aujourd'hui par une fusion.

- **Rattraper la PR du dessous : fusionner, ne pas reposer.** La PR du dessous (A) a
  reçu des commits après l'envoi de la sienne (B) : `git switch B`, puis
  `git merge --no-edit origin/A`, tests relancés si A a changé du code, puis
  `git push` (normal). Si B a été reposée en local entre-temps, la remettre d'abord
  sur la version envoyée (`git reset --hard origin/B`, après avoir noté les commits
  locaux à garder), puis rapporter ces commits un par un (`git cherry-pick
  <commit>`).

  > **Exemple du projet d'origine.** Une PR B était posée sur une PR A. Après l'envoi
  > de B, l'auteur de A y a ajouté puis retiré des commits, et un troisième membre a
  > ouvert une PR C sur B telle qu'envoyée. Entre-temps, B avait été reposée deux
  > fois en local sur A : l'envoyer aurait demandé un envoi forcé et cassé la base
  > de C. Choix fait : B locale remise sur sa version envoyée, A intégrée par une
  > fusion (sans effet sur les fichiers), le commit local à garder rapporté par
  > `git cherry-pick`, puis un envoi normal.

- **Relire et fusionner dans l'ordre**, de la plus ancienne à la plus récente ; jamais
  une PR avant celle qu'elle vise, et chaque fois après avoir vérifié qu'elle vise
  `main` (« 8. Fusionner »).
- **Après chaque fusion** (Squash and merge, puis suppression de la branche :
  *Delete branch*, ou d'office par le réglage « Automatically delete head
  branches », « 8. Fusionner ») : GitHub redirige la PR suivante vers `main`, mais
  elle contient encore les commits d'origine de la
  branche fusionnée, que le squash a remplacés par un seul. Elle intègre donc
  `main`, et elle seule : les PR du dessus restent justes sans y toucher.
  1. `git fetch`, puis, sur la branche de la PR suivante, le contrôle ci-dessus.
  2. Il affiche la commande. Le plus souvent, `main` a exactement le contenu d'un
     commit de la branche (celui de la PR fusionnée) : la branche contient déjà
     tout, et `git merge -s ours --no-edit origin/main` l'intègre sans conflit, sans
     changer son contenu. Une fusion normale, elle, échoue presque toujours sur
     `docs/bienvenue.md`, où la branche et le commit « squash » ont ajouté les
     mêmes lignes (constaté sur un dépôt jetable). Si `main` a reçu autre chose, le
     contrôle propose une fusion normale : résoudre les conflits, relancer les
     tests.
  3. Vérifier : après `-s ours`, `git diff origin/<branche> <branche>` est vide (le
     contenu déjà vérifié reste valable, « 8. Fusionner ») ; puis `git push`
     (normal) et vérifier que la PR vise bien `main`.

  Le plus simple : demander à Claude Code « La PR #N vient d'être fusionnée, mets à
  jour la PR suivante ».
- **Une correction issue de la relecture d'une PR va dans cette PR**, même si
  d'autres PR sont empilées au-dessus : chaque PR se relit et se valide en entier,
  elle doit contenir tout son sujet. Les PR du dessus intègrent ensuite la nouvelle
  version par des fusions en cascade (« Mettre à jour une PR empilée »). Le plus
  simple : demander à Claude Code « Ajoute cette correction à la PR #N » (skill
  `completer-une-pr-empilee`).
- **Récupérer sur son poste une PR mise à jour par un autre** : `git pull` sur
  cette branche. Seule exception, une copie réécrite (retrait d'un secret) : la
  commande qu'affiche le contrôle, jamais `git pull`.
- **Mode boosté : enchaîner les PR d'un plan sans donner son accord à chaque PR**
  (module « mode boosté », à l'essai, skill `travailler-en-mode-booste`). On demande
  à Claude Code « prépare un plan en mode boosté pour … » : il écrit le plan dans
  `docs/plans-boost/<nom>.md` (les PR, leur ordre, leur base, leurs scénarios, les
  revues prévues) et le présente. Pour le valider, on envoie, seul dans son
  message : `mode boosté : go <nom>`. Claude Code prépare alors chaque PR sur une
  branche `boost/<nom>/<sujet>`, posée sur la précédente, l'envoie et l'ouvre
  lui-même, avec l'étiquette « mode boosté », en suivant toutes les autres règles.
  À l'essai : chaque PR est préparée dans sa propre session, qui n'envoie rien ; la
  conversation où le plan a été validé envoie et ouvre. Il tranche seul les problèmes
  rencontrés (option la plus prudente, ligne « à valider » au bilan), sauf les cas
  de la liste des arrêts du skill, où il s'arrête et prévient, et à la pause fixée
  par le plan (toutes les 5 PR par défaut) ;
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
| have diverged | Historiques local et distant différents : des commits de chaque côté (`git pull` les réunit), ou une copie réécrite (avec le module « PR empilées », le contrôle de la pile le dit et affiche la commande sûre ; « Corriger un commit », « En cas de problème ») |
| Changes to be committed | Fichiers sélectionnés pour le prochain commit |
| Changes not staged for commit | Fichiers modifiés mais pas sélectionnés (les hooks peuvent en produire) |
| Untracked files | Nouveaux fichiers que Git ne suit pas encore |

## Corriger un commit

Règle générale : une fois un commit envoyé sur GitHub, on corrige par un **nouveau
commit**, sans exception (« Règles d'or » : une branche envoyée ne se réécrit plus).

| Situation | Commandes |
| --- | --- |
| Changer le message du dernier commit, pas encore envoyé | `git commit --amend -m "nouveau message"` |
| Ajouter des fichiers oubliés au dernier commit, pas encore envoyé | `git add <fichiers>` puis `git commit --amend -m "..."` |
| Ajouter des fichiers oubliés à un commit déjà envoyé | Un nouveau commit, puis `git push` |
| Plusieurs corrections avant l'envoi | Tout regrouper : `git add <fichiers>`, `git commit --amend -m "..."`, puis un seul `git push` |
| Annuler le dernier commit en gardant les fichiers, pas encore envoyé | `git reset --soft HEAD~1` |
| Changer le message d'un commit déjà envoyé, sans réécrire l'historique | Le réécrire au moment du **Squash and merge** |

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
| `git push` refusé (« non-fast-forward ») **après un `--amend` d'un commit déjà envoyé** | L'historique a été réécrit, ce que la règle exclut. Ne pas forcer, et pas de `git pull` ni de **Sync** (doublon du commit) : `git reset --soft origin/<branche>` garde les fichiers corrigés et revient sur la version envoyée ; committer alors la correction comme un nouveau commit, puis `git push`. |
| Le contrôle de la pile (module « PR empilées ») dit que la copie GitHub de la branche a été réécrite | Quelqu'un a forcé un envoi (exception : retrait d'un secret). Jamais `git pull` : lancer la commande qu'il affiche, qui ne rejoue que les commits non envoyés. |
| Conflit après un `git pull` | VS Code surligne les zones en conflit : choisir *Accept Current*, *Accept Incoming* ou *Accept Both*, tester, puis `git add` et `git commit`. |
| La CI est rouge sur ma PR | Onglet *Checks* de la PR, cliquer sur le job en échec et lire le message. Un hook a corrigé un fichier : `pre-commit run --all-files` sur son poste, committer, pousser. Alerte sans rapport apparent avec la modification : voir « Limites connues de la CI » dans `docs/outils.md`. Ne pas fusionner tant que la CI est rouge, sauf CI indisponible (jobs refusés avant de tourner : « 8. Fusionner »). |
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
| Corriger le dernier commit (non envoyé) | `git commit --amend -m "nouveau message"` |
| Annuler le dernier commit (non envoyé) | `git reset --soft HEAD~1` |
| Mettre son travail de côté | `git stash` · `git stash pop --index` |
| Retrouver le commit fautif | `git bisect start` · `git bisect bad` · `git bisect good <commit>` · … · `git bisect reset` |
| 5. Publier (première fois) | `git push -u origin feat/nom-court` |
| 5. Publier (ensuite) | `git push` (jamais d'envoi forcé : « Règles d'or ») |
| 8. Mettre la branche à jour | `git pull origin main` · `git push` ; PR empilée : `git merge --no-edit origin/<branche du dessous>` · `git push` |
| 9. Faire le ménage | `git switch main` · `git pull` · `git branch -d feat/nom-court` · `git fetch --prune` |
