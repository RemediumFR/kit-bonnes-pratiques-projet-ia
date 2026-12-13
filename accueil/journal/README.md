# Journal de l'accueil

Ce que l'accueil note au fil de l'eau, par poste : les sessions qu'il lance, et
le comptage des jetons du poste. Rien de ce dossier ne sort de l'accueil, sauf
les nombres des fichiers de passage des coûts (plus bas). À l'essai
(`INVENTAIRE.md` du kit, section 8).

Dernière mise à jour : JJ/MM/AAAA.

## Registre des lancements

`lancements.csv`, une ligne par session lancée depuis l'accueil dans un dépôt,
écrite **avant** le lancement : il ne se reconstruit pas après coup. Séparateur :
point-virgule. Le modèle livre l'en-tête seul.

| Colonne | Contenu |
|---|---|
| `repere` | numéro du lancement (`L001`, `L002`…), jamais réutilisé |
| `date`, `heure` | heure locale du lancement |
| `conversation_accueil` | identifiant de la conversation de l'accueil qui lance (nom de son fichier de trace, sans `.jsonl`) |
| `depot` | dépôt où la session travaille : nom du dossier de son dépôt principal, tel que le comptage l'affiche |
| `session` | identifiant rendu par l'application au lancement (`local_…`), ou identifiant de trace pour `claude -p` ; « refusé » si le lancement a été refusé |
| `modele`, `effort` | ceux demandés au lancement (`docs/choix-des-modeles.md` du kit, section 3, si ce module est repris) |
| `branche` | branche visée |
| `demande` | fichier de la demande, dans `journal/demandes/` |
| `moyen` | `application` (session lancée, visible dans l'application) ou `claude -p` |
| `etat` | où en est la session : lancée, rapport reçu, vérifiée, arrêtée |

Un lancement refusé puis relancé prend un nouveau repère, écrit par la
conversation qui relance. La ligne refusée reste au registre.

## Ligne repère

Chaque demande commence par une ligne, seule, que la collecte des jetons
retrouve dans le premier message de la session :

```text
ACCUEIL-LANCEMENT L001 | dépôt <nom> | conversation <8 premiers caractères> | branche <branche>
```

Elle rattache la session à son lancement : l'application et le fichier de trace
d'une session portent deux identifiants différents. La collecte ne la cherche
que dans les 400 premiers caractères du premier message.

## Comptage des jetons du poste

`<projet>/jetons.csv`, un dossier par dépôt géré et un pour l'accueil, écrit par
`python -I outils/compter_jetons.py` (`outils/README.md`). Même format que le
comptage d'un dépôt équipé du kit (`docs/consommation-ia/<prénom>.csv`) ; ici,
il couvre tout le poste, sessions de l'accueil comprises. Une conversation
absente du poste garde ses lignes d'un comptage à l'autre.

`reperes.csv` : repère, projet, conversation, pour chaque session dont le
premier message porte une ligne repère. Joint à `lancements.csv` (colonne
`repere`) et à `<projet>/jetons.csv` (colonne `session`), il donne le coût de
chaque lancement, par modèle.

## Coûts de l'accueil recopiés dans les dépôts (à l'essai)

Une conversation de l'accueil prépare ou lance le travail d'un dépôt : son coût
appartient aussi à ce dépôt. À chaque collecte, une conversation de l'accueil
que le registre rattache à **un seul** dépôt géré est déposée dans
`~/.claude/accueil-couts/<dossier>.csv`, hors de tout dépôt. `<dossier>` est le
nom, en minuscules, que Claude Code donne au dossier de conversations du dépôt
principal : chaque dépôt a le sien, sans réglage.

- Le comptage complet du dépôt (`count_tokens.py` du kit) lit ce fichier et
  ajoute ses lignes sous la mention « (accueil) » à la place de la branche.
- Seuls des nombres, des jours, des modèles et des identifiants de conversation
  y sont écrits ; la branche y vaut déjà « (accueil) ».
- Une conversation rattachée à deux dépôts reste comptée dans l'accueil
  seulement. Les sessions lancées n'ont rien à recopier : elles tournent dans le
  dossier du dépôt, et son comptage les lit déjà.
- Registre absent, vide, sans en-tête ou mal formé : rien n'est déposé, la
  collecte le dit en une ligne, et les fichiers déjà déposés restent tels quels.

## Demandes

`demandes/<repère>.md` : la demande en trois parties, telle qu'elle a été
envoyée. Ni donnée personnelle ni secret.

## Comptes rendus

`rapports/<repère>-<objet>.md` (dossier à créer au besoin) : le compte rendu
d'une session lancée par `claude -p`, recopié tel quel quand une autre session
doit le lire (reprise par une nouvelle session, relecture).
