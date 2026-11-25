---
name: archiver-les-conversations
description: À suivre pour archiver dans le dépôt les conversations d'un membre avec Claude Code (version lisible), à l'ouverture de chaque PR pour les membres qui l'ont choisi, ou à leur demande. Aussi pour lire une conversation archivée quand un membre veut vérifier l'origine d'une décision, et pour compter, à l'ouverture de chaque PR, au moins une fois par semaine et pour tous les membres, les jetons Claude Code utilisés pour le dépôt.
---

# Archiver les conversations avec Claude Code

Les conversations avec Claude Code sont la source des documents du dépôt : décisions,
règles, diagnostics. Une version lisible est archivée dans
`docs/archives/conversations/`, pour qu'un membre puisse vérifier d'où vient une
décision. Ce n'est jamais une référence : la référence reste les documents du dépôt.

Archivage au choix de chaque membre : le skill `accueillir-un-membre` pose la
question, et la réponse est gardée dans la mémoire de Claude sur le poste de la
personne. Sans réponse connue, demander avant d'archiver.

Le comptage des jetons (section 5) lit les mêmes conversations, mais il concerne
**tous les membres**, qu'ils archivent ou non leurs conversations.

Module « conversations et jetons ». Il suppose GitHub et son outil en ligne de
commande (`gh`), connecté sur le poste : les scripts refusent d'écrire sans lui
(section 2). Ce dossier contient aussi les deux scripts du module « PR empilées »
(`stack_check.py`, `stack_status.py`), que les scripts d'archivage importent : ils
sont rangés ici pour partager leurs tests, et ce module ne se copie pas sans ce
dossier.

Scripts en Python 3.12, bibliothèque standard seulement : ils tournent sans
environnement de projet (`uv run --no-project`), avec ou sans le module backend.

## 1. Quand archiver

- **À l'ouverture de chaque PR**, juste après l'envoi et l'ouverture, **sous le
  même accord** que la publication (pour éviter un second échange ; avec le module
  « mode boosté », sous la validation du plan) : export, vérification, comptage des
  jetons, chacun dans son commit, puis l'entrée de `docs/bienvenue.md` et le second
  envoi. L'ordre complet, du contrôle de la pile au second envoi, est dans le skill
  `preparer-la-pr`, section 6. Arrêt et question au membre seulement si la
  vérification des données personnelles affiche une valeur inconnue (section 3), ou
  si le contrôle des autres PR refuse (section 2).
- À la fin d'une complétude de PR empilée (module « PR empilées », skill
  `completer-une-pr-empilee`, section 5), sous l'accord de l'envoi, de la même
  façon.
- Quand une entrée est ajoutée au journal des problèmes
  (`docs/journal-des-problemes.md`) : l'entrée cite le fichier de la conversation.
- À la demande du membre.

Une conversation encore en cours s'archive telle qu'elle est ; la suite arrivera avec
l'export suivant, qui remplace le précédent.

## 2. Exporter

**Sur quelle branche** : les conversations et les comptages sont partagés par
toutes les PR, et les scripts ne connaissent que la branche ouverte. Écrire sur une
branche à laquelle manquent des archives déjà commitées sur une autre PR ouverte
les réécrirait en arrière, avec des conflits à la fusion (par exemple une branche
partie de `main` tant que la pile n'y est pas fusionnée). Avant toute écriture, les
deux scripts demandent donc à GitHub (`gh pr list`) les PR ouvertes, et
**refusent** si l'une d'elles a des commits sur `docs/archives/conversations/` ou
`docs/consommation-ia/` absents de la branche ouverte (`stack_check.py`), sauf si
leur contenu y est déjà : même fichier, même contenu, dans la branche ou dans son
historique. Une fusion « Squash and merge » puis la reposition des PR du dessus
recopient en effet des archives déjà présentes dans des commits nouveaux. Le
message nomme ces PR : archiver sur une branche qui les contient, en pratique celle
du haut de la pile (la PR qui ne sert de base à aucune autre). Sans réponse de
GitHub (`gh` absent ou non connecté), refus aussi, avec ce qu'il faut faire ; un
commit d'une autre PR absent du poste : `git fetch`. Aucune option ne permet de
passer outre.

Ce refus arrive après l'ouverture de la PR. Pour le prévoir avant de demander
l'accord d'envoyer, `stack_status.py` (même dossier, module « PR empilées ») dit si
la branche est posée sur le haut de la pile et fait le même contrôle des archives
(skill `preparer-la-pr`, section 6).

Depuis la racine du dépôt, ou d'une copie de travail (worktree) :

```bash
uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/export_conversations.py --member <Prénom> --dest docs/archives/conversations
```

- Par défaut : toutes les conversations de ce dépôt sur ce poste, dossier principal
  et copies de travail (worktrees) comprises, même lancé depuis une copie de travail.
  `--session <début d'identifiant>` pour n'en exporter qu'une ; `--source <dossier>`
  pour lire un dossier de conversations précis.
- Le script affiche d'abord les dossiers lus et leur nombre de conversations :
  vérifier que le dossier principal du dépôt y figure et que tous les dossiers
  affichés sont ceux du dépôt. Le dossier d'un autre projet au nom voisin
  (`projet-clients`) n'est pas lu ; celui d'une conversation lancée depuis un
  sous-dossier du dépôt (`projet/frontend`) l'est.
- Une copie de travail rangée hors de `.claude/worktrees/` est lue tant que Git
  la connaît (`git worktree list`), plus après sa suppression : archiver avant
  de la supprimer.
- Une conversation passée du dossier principal à une copie de travail existe en
  deux fichiers du même nom (la copie garde un état partiel, arrêté au passage) :
  le script n'exporte que le plus complet (dernier message le plus tardif) et le
  signale par une ligne « Session … présente dans plusieurs dossiers ».
- Un fichier par conversation : `AAAA-MM-JJ_<titre>_<identifiant>.md`, découpé en
  parties au-delà de 400 Ko (limite des hooks : 500 Ko).
- Gardé : les messages du membre, les réponses de Claude, les commandes résumées.
  Écarté : rappels automatiques, raisonnement interne, résultats des commandes,
  contenu des fichiers. Le fichier brut reste sur le poste
  (`~/.claude/projects/`, voir `docs/outils.md`).
- Sous-agents : le travail de chacun va dans un fichier à part,
  `<nom de la conversation>_sous-agent-<identifiant>.md`, qui se range juste après
  sa conversation : consignes de Claude, réponses et commandes du sous-agent, avec
  les mêmes règles et le même nettoyage (section 3). À l'endroit du lancement, la
  conversation donne le nom de ce fichier, ou « trace absente du poste ». Le script
  affiche le nombre de sous-agents exportés. La consigne reçue par le sous-agent est
  gardée en entier (c'est elle qui permet de juger son travail), et le début de son
  rapport final apparaît dans l'appel qui le rend (300 caractères) : les
  vérifications de la section 3 s'appliquent à ces fichiers comme aux autres.
- Une trace effacée du poste depuis l'export précédent fait disparaître le fichier
  de son sous-agent au nouvel export : la suppression se voit dans `git status`, à
  regarder avant de committer.
- **Bilan** : à la fin, le script compare chaque fichier à ce que contenait le
  dossier, et ne nomme que les changements (nouveaux, mis à jour, retirés après un
  changement de titre) : ce sont eux qui partiront au commit, y compris ceux
  d'autres sessions du poste.
- **Conversations peut-être encore en cours** : celles dont le dernier message a
  moins de 30 minutes sont signalées (simple avertissement). Leur export n'en a que
  le début ; la suite partira à l'archivage suivant. La conversation qui lance
  l'export en fait toujours partie.

## 3. Vérifier avant de committer

Les conversations ne doivent contenir ni secret ni donnée client (`CLAUDE.md`).

Un nouvel export remplace le fichier précédent : une correction faite à la main dans
un fichier exporté disparaîtrait au suivant. Le script retire donc lui-même, à chaque
export :

- les liens signés (Amazon S3 et CloudFront, Google Cloud Storage, Azure), qui
  donnent un accès temporaire à un fichier : remplacés par
  `lien-signe-retire-de-l-archive`. Non reconnus : un jeton donné sans lien (par
  exemple `--sas-token "sv=…&sig=…"`) et un lien écrit `HTTPS://` en majuscules ;
- les mots de la liste du membre, sur son poste et hors du dépôt :
  `~/.claude/projet-mots-a-masquer.txt` (nom réglé par `MASK_FILE_NAME` dans
  `redaction.py`), un mot ou une expression par ligne (`#` pour un commentaire).
  Remplacés par `[retiré]`, sans tenir compte des majuscules, partout, même au
  milieu d'un mot (« Lyon » masque aussi « Lyonnais ») : éviter les mots trop
  courts. Les accents comptent : écrire aussi la variante sans accent (« Hélène »
  et « Helene »). Le script affiche la liste lue et le nombre de liens et de mots
  retirés.

Un mot à cacher découvert pendant la vérification s'ajoute à cette liste, puis on
relance l'export : jamais de correction à la main dans le fichier exporté.

Avant le commit, sur les fichiers exportés :

- secrets : le hook gitleaks les bloque au commit ; s'il alerte, ne pas forcer :
  retirer le passage (liste de mots, ou correction du script pour un nouveau type
  de lien signé), relancer l'export et le signaler dans la PR ;
- données personnelles, par script :
  `uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/check_personal_data.py <fichiers exportés>`.
  Il cherche e-mails, téléphones, IBAN et civilités suivies d'un nom, et n'affiche
  que les valeurs absentes de `valeurs-ignorees.txt` (même dossier) ; les adresses
  réservées aux exemples (`example.com`, `.test`…) sont ignorées d'office. Montrer
  au membre chaque valeur affichée, et les autres noms propres repérés en relisant
  (hors équipe et auteurs de ressources publiques), puis attendre son accord :
  - fictive : l'ajouter à `valeurs-ignorees.txt` avec sa source (« validé par
    <prénom> le <date> »), dans le même commit que l'archive ;
  - pseudonyme public d'un auteur de ressource (compte de réseau social, GitHub),
    que le script prend pour un e-mail : l'ajouter de même, avec la source
    « pseudonyme public, validé par <prénom> le <date> » ;
  - réelle : l'ajouter à sa liste de mots à masquer, puis relancer l'export.
  Une valeur ne va dans `valeurs-ignorees.txt` que si elle vient des données de
  test du dépôt, ou si un membre l'a confirmée fictive ou publique : un nom réel
  identique à une valeur de la liste ne serait plus signalé ;
- taille : aucun fichier au-dessus de 500 Ko.

Commit à part : `docs: archive les conversations de <Prénom> jusqu'au <date>`.

## 4. Lire une conversation archivée

Claude ne lit `docs/archives/conversations/` que lorsqu'un membre le demande : le
réglage de projet (`.claude/settings.json`) fait demander l'autorisation à chaque
lecture, et `.rgignore` écarte les archives des recherches ordinaires
(`docs/outils.md`, « Conversations avec Claude Code »). Chercher d'abord le bon
fichier par son nom (date, titre), puis lire le passage utile. Dire ce que la
conversation montre, et si un document du dépôt s'en écarte, le signaler : la
correction se fait dans le document, jamais dans l'archive.

## 5. Compter les jetons (tous les membres)

À l'ouverture de chaque PR (section 1), pour tous les membres : les jetons Claude
Code utilisés pour ce dépôt sur le poste sont comptés et enregistrés dans
`docs/consommation-ia/<prénom>.csv`. Décision et raisons : `docs/outils.md`,
« Comptage des jetons Claude Code ».

**Au moins une fois par semaine**, même sans PR à ouvrir : dans la PR en cours, ou
dans une petite PR dédiée `docs: compte les jetons de <Prénom>` en haut de la pile
(mêmes contrôle de la pile et accord d'envoi que toute PR, skill `preparer-la-pr`).
Au premier message d'une conversation, le hook `conversation_guard.py` rappelle le
comptage quand le dernier comptage complet du poste a plus de 7 jours, ou quand
rien n'a jamais été compté. Claude le propose alors au membre, sans rien lancer
sans son accord.

Depuis la racine du dépôt, ou d'une copie de travail :

```bash
uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/count_tokens.py --member <Prénom>
```

- Même contrôle des autres PR ouvertes que l'export (section 2), avant d'écrire.
- Mêmes conversations que l'export (dossier principal et copies de travail),
  sous-agents compris. Vérifier la liste des dossiers lus, comme pour l'export. Une
  réponse écrite plusieurs fois, ou recopiée dans une conversation copiée (« fork »),
  n'est comptée qu'une fois, dans sa conversation d'origine.
- Une ligne par conversation, branche Git, jour (UTC), modèle, vitesse et palier de
  prix : le nombre de requêtes, les jetons de chaque type, le prix de chaque type en
  vigueur ce jour-là (dollars par million de jetons) et le coût. Aucun contenu de
  conversation. La branche est celle où chaque requête a eu lieu : une conversation
  qui change de branche répartit son coût entre elles.
- Prix : `docs/consommation-ia/tarifs.csv`. Un modèle sans tarif fait refuser le
  comptage : ajouter sa ligne d'après la page officielle des tarifs d'Anthropic, avec
  la date de relevé et la source. Un changement de prix s'ajoute en nouvelle ligne
  (`valable_depuis`), sans modifier les anciennes : les jours passés gardent leur
  prix. `valable_depuis` vide : depuis le début.
- Une conversation absente du poste (historique effacé, ou autre poste) garde ses
  lignes ; une conversation dont l'historique a diminué garde son ancien comptage,
  et le script le signale.
- Le coût est hypothétique : <à adapter : l'abonnement Claude de l'équipe, par
  exemple un forfait Claude Team, qui n'est pas facturé au jeton>.
- Vue d'ensemble de l'équipe (totaux par membre et par mois), sans rien écrire :
  `--summary` à la place de `--member`.
- Coût par branche, donc par PR, tous membres, sans rien écrire : `--by-branch` à la
  place de `--member`. Le script demande à GitHub (`gh`) toutes les PR (ouvertes,
  fusionnées, fermées) : une branche qui a une PR garde son nom, toute autre va
  sous « hors PR », avec une ligne par branche en dessous. Sans réponse de GitHub,
  la première ligne le dit, et seuls `HEAD`, les copies de travail `claude/...` et
  les dossiers hors dépôt vont sous « hors PR » : relancer une fois GitHub joignable
  avant de citer un chiffre. Le numéro de la PR de chaque branche :
  `gh pr list --state all --json number,headRefName`. « Branche inconnue » : lignes
  écrites par une version du script antérieure à la répartition par
  branche, réécrites au format actuel au comptage suivant ; celles d'une
  conversation absente du poste le restent).
- Copie de travail de Claude Code : aucune PR ne part d'une branche `claude/...`.
  Dès le début de la tâche, renommer la branche au nom de la future PR
  (`git branch -m feat/...`), pour que son coût soit compté sur cette PR. Une
  discussion qui ne donnera pas de PR : `git branch -m discussion/...`
  (`docs/guide-git.md`, « Créer une branche »), pour que son coût apparaisse sous
  son nom dans « hors PR ».
- Dossiers hors dépôt : pour compter des conversations sur le projet tenues hors du
  dossier du dépôt, le membre liste leurs dossiers dans
  `~/.claude/projet-dossiers-de-conversations.txt` (nom fixé dans `count_tokens.py`),
  sur son poste et hors du dépôt : un dossier par ligne, `#` pour un commentaire ;
  un nom sans chemin désigne un dossier de `~/.claude/projects`. Le comptage la lit
  d'office (pas avec `--source`, pas l'export) ; un dossier introuvable est signalé
  et le comptage continue. Leurs requêtes sont écrites avec « (hors dépôt) » à la
  place de la branche : ni branche d'un autre projet ni chemin n'entrent dans le
  dépôt. Une conversation de ces dossiers sans identifiant reconnaissable fait
  refuser le comptage. Dans la réponse au membre, ne pas recopier ces chemins :
  dire « N dossier(s) hors dépôt » (les réponses entrent dans l'archive) ; à
  défaut, ajouter leur nom à la liste des mots à masquer (section 3).
- Non comptées, et sans estimation : les conversations en ligne (claude.ai) et les
  sessions dans le cloud. Toute discussion sur le projet passe donc par Claude Code,
  dans le dossier du dépôt.
- Chaque comptage complet (sans `--source`) note sur le poste, hors du dépôt, sa
  date et rien d'autre (`~/.cache/projet-comptage-jetons/dernier-comptage.json`,
  nom fixé dans `count_tokens.py`) : le rappel hebdomadaire repart de là.
- Branches empilées : après la mise à jour d'une branche, relancer le comptage
  plutôt que de résoudre à la main un conflit dans le fichier.
- Prérequis : réglage `cleanupPeriodDays` dans `~/.claude/settings.json`, pour que
  les conversations restent sur le poste (`docs/outils.md`).
- Trois fichiers, un par sujet : `count_tokens.py` compte et écrit,
  `usage_report.py` affiche `--summary` et `--by-branch`, `usage_files.py` fixe le
  format des fichiers de comptage. Seul `count_tokens.py` se lance ; `--dir` change
  le dossier des comptages, `--source` (répétable) celui des conversations.
- Audit ponctuel des jetons (où part le coût, quels leviers) : méthode dans
  `docs/consommation-ia/modele-audit.md`.

Commit à part : `docs: compte les jetons de <Prénom> jusqu'au <date>`.

## 6. Tests des scripts

Tests et types des scripts de ce dossier, vérifiés par la CI
(`.github/workflows/ci-skills.yml`) ; à lancer aussi sur son poste après toute
modification, avant de pousser, avec les versions figées de ce fichier :

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --no-project --python 3.12 --with pytest==9.2.0 pytest -p no:cacheprovider -q .claude/skills/archiver-les-conversations/tests
```

```bash
uv run --no-project --python 3.12 --with mypy==2.4.1 --with pytest==9.2.0 mypy --strict --python-version 3.12 --explicit-package-bases .claude/skills/archiver-les-conversations
```
