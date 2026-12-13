# Modèles : compte rendu et message à l'orchestration

Tirés des comptes rendus de plusieurs lots de sous-sessions (28/11/2026), dans le
projet où ce skill est né. Les rubriques sans objet sont omises ; aucune n'est
remplie pour la forme.

## Compte rendu

Fichier `<nom>-compte-rendu.md` du dossier de notes partagé, en français.

```markdown
# <Chantier> (<nom>) : compte rendu (<date>)

Branche `refs/heads/<…>`, commit(s) `<hash>` « <titre> », copie de travail `<chemin>`. Fichiers touchés : <dossiers> (rien d'autre). Ni fusion ni envoi.

## Validé par le membre

Ce que le membre a validé, avec ses mots quand ils comptent.

## Fait

Les modifications du chantier, fichier par fichier ou par thème.

## Contrôles

- Lint : résultat.
- Tests : nombre, résultat.
- Vérification dans l'application ou le navigateur : faite (comment, résultat), ou « non faite » et ce qui reste à essayer.

## À regarder en priorité à la vérification

Points fragiles, comportements nouveaux, cas limites.

## À reporter dans les fichiers communs

Lignes prêtes à coller, une par fichier :

- Un fichier commun par ligne (valeur du dépôt « fichiers-communs », dans le `DEPOT.md` du skill `cloturer-session`), avec ce qu'on y reporte d'ordinaire (tableau du README.md, ligne de la feuille de route…)
- Autre fichier commun touché par le chantier : la modification, si elle est sur la branche, ou la ligne à ajouter.

## Remarques de méthode

Limites rencontrées, contournements, pistes ; leçons sur les sous-agents et leur coût.

## Pièges rencontrés

Outils, commandes, environnement : ce qui a coûté du temps et comment l'éviter.

## Points à soumettre au membre

Décisions ouvertes, informations à confirmer.

## Clôture

Serveurs arrêtés, configurations temporaires retirées, dossiers d'essai supprimés ; archivage de la session : proposé, fait, refusé (raison) ou non proposé (raison).
```

## Message à l'orchestration

Un seul message, `SendMessage` avec `to` égal à l'identifiant `local_…` de la
session d'orchestration. La première ligne se lit seule (aperçu) :

```text
Clôture de <nom> : commit <hash> sur refs/heads/<…>, compte rendu <nom>-compte-rendu.md dans le dossier de notes partagé.
Fichiers touchés : <dossiers> (rien d'autre).
À reporter : <fichiers communs> : lignes prêtes dans le compte rendu.
Contrôles : lint <résultat>, <n> tests réussis ; vérification dans l'application <faite | non faite>.
Pour le membre : <décisions ouvertes, ou « rien »>.
Archivage : <proposé au membre | non proposé : raison>.
```

## Dernier message de la session

Ses 400 premiers caractères sont relayés à la session d'orchestration avec le
récapitulatif de fin de tour : commencer par le commit, la branche et le chemin du
compte rendu, puis ce qui attend le membre.
