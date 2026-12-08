---
name: archiver-les-conversations
description: "À suivre quand une PR s'ouvre (archive des conversations, comptage des jetons), quand un rappel demande de compter les jetons, quand un membre veut archiver ou relire une conversation (origine d'une décision), ou pour mesurer les lectures de Claude."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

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

Module « conversations et jetons ». Il suppose Git, avec le pilote de fusion des
archives déclaré dans `.gitattributes` et réglé sur chaque poste (section 2) :
sans lui, les scripts refusent d'écrire. Le coût par PR (`--by-branch`,
section 5) suppose aussi GitHub et son outil en ligne de commande (`gh`),
connecté sur le poste. Ce dossier contient aussi les scripts du module « PR
empilées » (`stack_check.py`, `stack_status.py`, `branch_copies.py`), que les
scripts d'archivage importent (le pilote de fusion lit le dépôt avec
`stack_check.py`) : ils sont rangés ici pour partager leurs tests, et ce module
ne se copie pas sans ce dossier.

Scripts en Python 3.12, bibliothèque standard seulement : ils tournent sans
environnement de projet (`uv run --no-project`), avec ou sans le module backend.
Leurs tests se servent en plus de pytest et de Faker (noms fictifs), en versions
figées (section 6).

## 1. Quand archiver

- **À chaque publication d'une PR**, même au milieu de la pile, juste après
  l'envoi et l'ouverture, **sous le même accord** que la publication (pour éviter
  un second échange ; avec le module « mode boosté », sous la validation du plan) :
  export, vérification, comptage des jetons, chacun dans son commit, puis l'entrée
  de `docs/bienvenue.md` et le second envoi. L'ordre complet, du contrôle de la pile
  au second envoi, est dans le skill `preparer-la-pr`, section 6. Arrêt et question
  au membre seulement si la vérification des données personnelles affiche une
  valeur inconnue (section 3), ou si le contrôle avant écriture refuse (section 2).
- À chaque complétude d'une PR empilée (module « PR empilées »), **sur la PR
  complétée elle-même**, avant son envoi (skill `completer-une-pr-empilee`,
  section 3), sous l'accord de l'envoi, de la même façon : la cascade porte ensuite
  l'archive vers les PR du dessus.
- Quand une entrée est ajoutée au journal des problèmes
  (`docs/journal-des-problemes.md`) : l'entrée cite le fichier de la conversation.
- À la demande du membre.

Une conversation encore en cours s'archive telle qu'elle est ; la suite arrivera avec
l'export suivant, qui met à jour le même fichier, sur la même branche ou sur une
autre : une conversation qui a reçu de nouveaux messages est actualisée à
l'archivage suivant. Le comptage global et celui de la PR (ses lignes, une par
branche) sont actualisés au même moment, par le même comptage.

## 2. Exporter

**Sur quelle branche** (décision dans `docs/outils.md`, « Branche d'archivage et
moment ») : **sur la branche de la PR publiée**, où qu'elle soit dans la pile. Les
conversations et les comptages sont partagés par toutes les PR : une PR du milieu
de la pile et une PR du dessus peuvent archiver la même conversation à deux
moments. Quand la PR du dessus intègre celle du dessous par une fusion, Git confie
ces fichiers au **pilote de fusion des archives** (`merge_archives.py`, même
dossier, déclaré dans `.gitattributes`), qui garde **la version la plus
complète** : pour une conversation, celle dont le dernier message est le plus
tardif ; pour un comptage, par conversation, le côté qui a le plus de jetons. Il
n'écrit aucun texte nouveau. À la même dernière date, la plus longue l'emporte (un
titre changé entre deux exports, repris dans l'en-tête des sous-agents). Seule
exception : deux versions d'une conversation finie qui ne comptent pas autant de
mots masqués, un mot masqué d'un seul côté. Le pilote ne choisit pas, la longueur
favoriserait le nom en clair, et laisse le conflit (ci-dessous ; relevé par une
revue de sécurité). Sinon, pas de conflit, et pas de doublon : une conversation
garde son nom de fichier (liste ci-dessous).

Avant ce pilote, les scripts refusaient d'écrire sur une branche à laquelle
manquaient des archives d'une autre PR ouverte, pour éviter ces conflits :
l'archive d'une PR du milieu de la pile était reportée sur le haut de la pile.

**Réglage du pilote, une fois par poste**, après accord du membre (Git exige que
chaque copie du dépôt sache quelle commande lancer ; le réglage vaut pour le dépôt
et toutes ses copies de travail). Le pilote s'appelle `<prefixe>-archives`,
nom repris à la main dans `.gitattributes` : `<prefixe>` est `projet.prefixe` de
`.claude/kit.toml`, ou `projet` sans ce fichier ; le remplacer dans les deux
commandes :

```bash
git config merge.<prefixe>-archives.name "archives : garder la version la plus complète"
git config merge.<prefixe>-archives.driver "UV_PYTHON_DOWNLOADS=never uv run --no-project --python 3.12 python -I .claude/skills/archiver-les-conversations/merge_archives.py %O %A %B %P"
```

Avec les modules « garde-fous de Claude Code » et « PR empilées », le hook de
démarrage (`stack_guard.py`) signale un poste où il manque. Sans ce réglage, Git
revient à sa fusion ligne à ligne et signale un conflit sur ces fichiers.

**Contrôle avant écriture** (`merge_archives.py`, sans GitHub, trois appels à Git
quel que soit le nombre de PR) : les deux scripts **refusent** d'écrire, avec ce
qu'il faut faire, si :

- la branche ne déclare pas le pilote : une branche plus ancienne que la PR qui
  l'a ajouté (projet passé au pilote en cours de route). Les PR de ces branches
  gardent l'ancienne règle : leur archive est reportée sur une PR au-dessus de celle-là (case
  « Reporté » de la description, remplacée une fois l'archive faite par la case
  cochée « - [x] Archivé — sur la PR #N », et pour les jetons par « - [x] Jetons —
  comptés sur la PR #N » : skill `preparer-la-pr`, section 6) ; toute archive
  exporte de toute façon toutes les conversations du poste ;
- le poste n'a pas réglé le pilote : le message donne les deux commandes
  ci-dessus.

Hors d'un dépôt Git, rien ne sera fusionné : l'écriture est permise. Aucune option
ne permet de passer outre.

Si une fusion signale malgré tout un conflit sur une archive ou un comptage :

- pilote non réglé : `git merge --abort`, régler le pilote (après accord), puis
  relancer la fusion ;
- deux versions d'une conversation finie, à la même dernière date, qui ne
  comptent pas autant de mots masqués (le pilote le dit), ou fichier illisible :
  sans quitter la fusion, relancer l'export de cette conversation (`--session
  <identifiant>`, lu dans le nom du fichier) ou le comptage, qui réécrivent le
  fichier avec la liste de mots à jour ; vérifier les données personnelles
  (section 3), `git add`, puis finir la fusion. Si la suite de l'ouverture de la
  PR attend encore son archive, la refaire ensuite dans un commit séparé : le
  hook de suite d'une PR ne compte pas une archive écrite dans le commit de
  fusion lui-même. La conversation d'un autre membre ne se réexporte pas d'un
  autre poste : `git merge --abort`, et le lui demander.

Jamais de résolution à la main.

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
- Un fichier par conversation, au **nom stable** : une nouvelle conversation
  s'appelle `AAAA-MM-JJ_<identifiant>.md`, son titre en première ligne du
  fichier ; une conversation déjà archivée garde son nom, même si son titre change
  (les anciens noms `AAAA-MM-JJ_<titre>_<identifiant>.md`, écrits avant les noms
  stables, restent). Deux branches qui archivent la même conversation écrivent
  donc le même fichier, et leur fusion n'en garde qu'un. Pour retrouver une
  conversation par son titre : la première ligne de chaque fichier (`# <titre>`).
- Découpé en parties au-delà de 400 Ko (limite des hooks : 500 Ko) : la première
  partie garde le nom du fichier, les suivantes s'appellent `…_partie-2.md`,
  `…_partie-3.md` (une conversation découpée avant les noms stables garde ses noms
  `…_partie-1.md`, `…_partie-2.md`).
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
- L'export n'efface aucun fichier : le fichier d'un sous-agent dont la trace a
  disparu du poste, ou une partie en trop, reste tel quel. Une suppression ferait
  un conflit avec une branche qui a modifié ce fichier. Ces fichiers sont nommés
  au bilan (« Non réécrit ») : ils se vérifient comme les autres (section 3), et
  celui qui contient un mot de la liste à masquer est signalé, à retirer avec
  `git rm` après accord du membre, dans un commit séparé (relevé par une revue de
  sécurité).
- **Ancien nom qui contient un mot masqué** : une conversation archivée avant les
  noms stables garde son ancien nom, qui contient son titre. Si un mot de la liste
  à masquer y figure, même coupé en fin de titre (les anciens titres s'arrêtaient
  à 60 caractères), l'export refuse, sans rien écrire ni afficher le mot : renommer
  ses fichiers au format `<date>_<identifiant>` avec `git mv`, dans un commit
  séparé, puis relancer l'export.
- **Bilan** : à la fin, le script compare chaque fichier à ce que contenait le
  dossier, et ne nomme que les changements (nouveaux, mis à jour, et retirés, ce
  qui ne devrait plus arriver : à vérifier avant le commit) : ce sont eux qui
  partiront au commit, y compris ceux d'autres sessions du poste.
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
  `~/.claude/projet-mots-a-masquer.txt` (`projet` : `projet.prefixe` de `.claude/kit.toml`),
  un mot ou une expression par ligne (`#` pour un commentaire).
  Remplacés par `[retiré]`, sans tenir compte des majuscules, partout, même au
  milieu d'un mot (« Lyon » masque aussi « Lyonnais ») : éviter les mots trop
  courts. Chaque mot est aussi cherché sous la forme des anciens noms de fichier,
  en minuscules, sans accent et avec des tirets (« Hélène Dupré » masque aussi
  « helene-dupre »). Les accents comptent pour le reste : écrire aussi la variante
  sans accent (« Helene Dupre »). Le script affiche la liste lue et le nombre de
  liens et de mots retirés. Si cette liste manque alors qu'une autre
  `~/.claude/*-mots-a-masquer.txt` existe (préfixe changé), l'export refuse sans
  rien écrire : renommer la liste, ou créer à ce nom un fichier vide s'il n'y a
  rien à masquer.

Un mot à cacher découvert pendant la vérification s'ajoute à cette liste, puis on
relance l'export : jamais de correction à la main dans le fichier exporté.

Avant le commit, sur les fichiers exportés :

- secrets : le hook gitleaks les bloque au commit ; s'il alerte, ne pas forcer :
  retirer le passage (liste de mots, ou correction du script pour un nouveau type
  de lien signé), relancer l'export et le signaler dans la PR ;
- données personnelles, par script :
  `uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/check_personal_data.py <fichiers exportés>`,
  fichiers « Non réécrit » du bilan compris.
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
  - faux positif connu : `\n@pytest.mark.parametrize` (code Python cité dans une
    commande), lu comme l'e-mail `n@pytest.mark.parametrize`. Il est déjà dans
    `valeurs-ignorees.txt`, livré avec le skill ; le script n'est pas corrigé
    (décision du projet d'origine). Un autre faux positif du même genre (code
    cité, aucune donnée personnelle) s'y ajoute de même, avec sa source ;
  - réelle : l'ajouter à sa liste de mots à masquer, puis relancer l'export.
  Une valeur ne va dans `valeurs-ignorees.txt` que si elle vient des données de
  test du dépôt, si c'est un faux positif connu (code cité), ou si un membre l'a
  confirmée fictive ou publique : un nom réel identique à une valeur de la liste
  ne serait plus signalé ;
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

À chaque publication d'une PR (section 1), pour tous les membres : les jetons Claude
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

- Même contrôle avant écriture que l'export (section 2) ; le comptage se fait sur
  la même branche que l'archive, celle de la PR publiée.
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
- Le coût est hypothétique : l'abonnement Claude de l'équipe (valeur du dépôt « abonnement », dans
  `DEPOT.md` : par exemple un forfait Claude Team) n'est pas facturé au jeton.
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
  conversation absente du poste le restent.
- Copie de travail de Claude Code : aucune PR ne part d'une branche `claude/...`.
  Dès le début de la tâche, renommer la branche au nom de la future PR
  (`git branch -m feat/...`), pour que son coût soit compté sur cette PR. Une
  discussion qui ne donnera pas de PR : `git branch -m discussion/...`
  (`docs/guide-git.md`, « Créer une branche »), pour que son coût apparaisse sous
  son nom dans « hors PR ».
- Dossiers hors dépôt : pour compter des conversations sur le projet tenues hors du
  dossier du dépôt, le membre liste leurs dossiers dans
  `~/.claude/projet-dossiers-de-conversations.txt` (`projet` : `projet.prefixe` de `.claude/kit.toml`),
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
  `projet` : `projet.prefixe` de `.claude/kit.toml`) : le rappel hebdomadaire repart de là.
- Coûts du dépôt d'accueil (à l'essai) : un membre qui prépare ou lance ses
  travaux depuis un dépôt d'accueil (modèle `accueil/` du kit) y chiffre les
  conversations qui visent ce dépôt et les dépose, hors de tout dépôt, dans
  `~/.claude/accueil-couts/<dossier>.csv`. Le comptage complet (sans `--source`)
  les vérifie puis les ajoute sous la mention « (accueil) » à la place de la
  branche, et l'affiche (« Coûts de l'accueil recopiés : … »). Sans ce fichier,
  rien ne change ; un fichier mal formé fait refuser le comptage, sans rien
  écrire, avec le numéro de la ligne fautive.
- Destination sans pilote de fusion (dépôt d'accueil, dossier qui ne sera
  jamais fusionné) : `--dir <dossier> --no-merge-driver` saute le contrôle du
  pilote. Refusé si la destination déclare le pilote : l'option ne sert pas à
  contourner le contrôle dans un dépôt d'équipe.
- `.claude/kit.toml` invalide : le comptage, la mesure et l'export refusent avant
  toute écriture (`kit_values.py` ; `docs/outils.md`, « Paramètres du dépôt
  (kit.toml) »).
- Mesure des lectures : `measure_reads.py`, dans ce dossier, dit ce que les
  conversations chargent et lisent, à quel moment, et si le skill attendu a été
  ouvert (méthode de l'audit : `docs/consommation-ia/modele-audit.md`). Il n'écrit
  rien et n'affiche que des chemins du dépôt et des nombres :
  `uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/measure_reads.py --since <AAAA-MM-JJ>`
  (`--report lectures`, `contexte` ou `skills` pour un seul rapport). Le rapport
  `skills` finit par « DEPOT.md lu après l'ouverture de son skill » : pour chaque
  skill qui a un `DEPOT.md`, les conversations qui l'ont ouvert, celles qui ont lu
  ensuite son `DEPOT.md`, et celles qui l'ont lu aussitôt. Les `DEPOT.md` sont
  ceux du dossier au moment de la mesure : une conversation plus ancienne qu'eux
  compte comme un oubli, d'où `--since`.
- Branches empilées : la fusion d'un comptage se fait seule (pilote de fusion,
  section 2). Si un conflit apparaît malgré tout, suivre la section 2 (pilote non
  réglé, ou pilote réglé qui échoue), jamais de résolution à la main.
- Prérequis : réglage `cleanupPeriodDays` dans `~/.claude/settings.json`, pour que
  les conversations restent sur le poste (`docs/outils.md`).
- Trois fichiers, un par sujet : `count_tokens.py` compte et écrit,
  `usage_report.py` affiche `--summary` et `--by-branch`, `usage_files.py` fixe le
  format des fichiers de comptage. Seul `count_tokens.py` se lance ; `--dir` change
  le dossier des comptages, `--source` (répétable) celui des conversations.
- `merge_archives.py` : le pilote de fusion des archives et des comptages
  (section 2). Git le lance pendant une fusion, jamais à la main ; il reprend la
  règle de fusion du comptage (`usage_files.merge_usage`).
- Audit ponctuel des jetons (où part le coût, quels leviers) : méthode dans
  `docs/consommation-ia/modele-audit.md`.

Commit à part : `docs: compte les jetons de <Prénom> jusqu'au <date>`.

## 6. Tests des scripts

Tests et types des scripts de ce dossier, vérifiés par la CI
(`.github/workflows/ci-skills.yml`) ; à lancer aussi sur son poste après toute
modification, avant de pousser, avec les versions figées de ce fichier :

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --no-project --python 3.12 --with pytest==9.2.0 --with faker==40.43.0 pytest -p no:cacheprovider -q .claude/skills/archiver-les-conversations/tests
```

```bash
uv run --no-project --python 3.12 --with mypy==2.4.1 --with pytest==9.2.0 --with faker==40.43.0 mypy --strict --python-version 3.12 --explicit-package-bases .claude/skills/archiver-les-conversations
```

Faker donne aux tests des noms fictifs (masquage, pilote de fusion), jamais un nom
réel : les scripts eux-mêmes ne s'en servent pas.
