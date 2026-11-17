---
name: archiver-les-conversations
description: À suivre pour archiver dans le dépôt les conversations d'un membre avec Claude Code (version lisible), à chaque préparation de PR pour les membres qui l'ont choisi, ou à leur demande. Aussi pour lire une conversation archivée quand un membre veut vérifier l'origine d'une décision, et pour compter, à chaque préparation de PR et pour tous les membres, les jetons Claude Code utilisés pour le dépôt.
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

## 1. Quand archiver

- À chaque préparation de PR (skill `preparer-la-pr`) : les conversations de la
  branche arrivent dans la même PR que les documents qu'elles ont produits.
- Quand une entrée est ajoutée au journal des problèmes
  (`docs/journal-des-problemes.md`) : l'entrée cite le fichier de la conversation.
- À la demande du membre.

Une conversation encore en cours s'archive telle qu'elle est ; la suite arrivera avec
l'export suivant, qui remplace le précédent.

## 2. Exporter

Depuis la racine du dépôt, ou d'une copie de travail (worktree) :

```bash
uv run --project backend python .claude/skills/archiver-les-conversations/export_conversations.py --member <Prénom> --dest docs/archives/conversations
```

- Par défaut : toutes les conversations de ce dépôt sur ce poste, dossier principal
  et copies de travail (worktrees) comprises, même lancé depuis une copie de travail.
  `--session <début d'identifiant>` pour n'en exporter qu'une ; `--source <dossier>`
  pour lire un dossier de conversations précis.
- Le script affiche d'abord les dossiers lus et leur nombre de conversations :
  vérifier que le dossier principal du dépôt y figure, et qu'aucun dossier d'un
  autre projet (au nom qui commence pareil) ne s'y est glissé.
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
  `~/.claude/projet-mots-a-masquer.txt` (nom réglé par `MASK_FILE_NAME` dans `export_conversations.py`), un mot ou une expression par ligne
  (`#` pour un commentaire). Remplacés par `[retiré]`, sans tenir compte des
  majuscules, partout, même au milieu d'un mot (« Lyon » masque aussi « Lyonnais ») :
  éviter les mots trop courts. Les accents comptent : écrire aussi la variante sans
  accent (« Hélène » et « Helene »). Le script affiche la liste lue et le nombre de
  liens et de mots retirés.

Un mot à cacher découvert pendant la vérification s'ajoute à cette liste, puis on
relance l'export : jamais de correction à la main dans le fichier exporté.

Avant le commit, sur les fichiers exportés :

- secrets : le hook gitleaks les bloque au commit ; s'il alerte, ne pas forcer :
  retirer le passage (liste de mots, ou correction du script pour un nouveau type
  de lien signé), relancer l'export et le signaler dans la PR ;
- données personnelles : chercher e-mails, téléphones, IBAN, civilités suivies d'un
  nom, puis montrer au membre les noms propres trouvés (hors équipe et auteurs de
  ressources publiques) et attendre son accord ; à masquer : les ajouter à sa liste ;
- taille : aucun fichier au-dessus de 500 Ko.

Commit à part : `docs: archive les conversations de <Prénom> jusqu'au <date>`.

## 4. Lire une conversation archivée

Claude ne lit `docs/archives/conversations/` que lorsqu'un membre le demande : le
réglage de projet (`.claude/settings.json`) fait demander l'autorisation à chaque
lecture. Chercher d'abord le bon fichier par son nom (date, titre), puis lire le
passage utile. Dire ce que la conversation montre, et si un document du dépôt s'en
écarte, le signaler : la correction se fait dans le document, jamais dans l'archive.

## 5. Compter les jetons (tous les membres)

À chaque préparation de PR, pour tous les membres : les jetons Claude Code utilisés
pour ce dépôt sur le poste sont comptés et enregistrés dans
`docs/consommation-ia/<prénom>.csv`. Décision et raisons : `docs/outils.md`,
« Comptage des jetons Claude Code ».

Depuis la racine du dépôt, ou d'une copie de travail :

```bash
uv run --project backend python .claude/skills/archiver-les-conversations/count_tokens.py --member <Prénom>
```

- Mêmes conversations que l'export (dossier principal et copies de travail),
  sous-agents compris. Vérifier la liste des dossiers lus, comme pour l'export. Une
  réponse écrite plusieurs fois, ou recopiée dans une conversation copiée (« fork »),
  n'est comptée qu'une fois, dans sa conversation d'origine.
- Une ligne par conversation, jour (UTC), modèle, vitesse et palier de prix : le
  nombre de requêtes, les jetons de chaque type, le prix de chaque type en vigueur ce
  jour-là (dollars par million de jetons) et le coût. Aucun contenu de conversation.
- Prix : `docs/consommation-ia/tarifs.csv`. Un modèle sans tarif fait refuser le
  comptage : ajouter sa ligne d'après la page officielle des tarifs d'Anthropic, avec
  la date de relevé et la source. Un changement de prix s'ajoute en nouvelle ligne
  (`valable_depuis`), sans modifier les anciennes : les jours passés gardent leur
  prix. `valable_depuis` vide : depuis le début.
- Une conversation absente du poste (historique effacé, ou autre poste) garde ses
  lignes ; une conversation dont l'historique a diminué garde son ancien comptage,
  et le script le signale.
- Le coût est hypothétique : l'abonnement Claude Team est un forfait, il n'est pas
  facturé au jeton.
- Vue d'ensemble de l'équipe (totaux par membre et par mois), sans rien écrire :
  `--summary` à la place de `--member`.
- Branches empilées : après la mise à jour d'une branche, relancer le comptage
  plutôt que de résoudre à la main un conflit dans le fichier.
- Prérequis : réglage `cleanupPeriodDays` dans `~/.claude/settings.json`, pour que
  les conversations restent sur le poste (`docs/outils.md`).
- Tests et types des scripts, vérifiés par la CI (job `skills`) ; à lancer aussi sur
  son poste après toute modification, avant de pousser :
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --project backend pytest -p no:cacheprovider -q .claude/skills/archiver-les-conversations/tests`
  et `uv run --project backend mypy --strict --python-version 3.12 --explicit-package-bases .claude/skills/archiver-les-conversations`.

Commit à part : `docs: compte les jetons de <Prénom> jusqu'au <date>`.
