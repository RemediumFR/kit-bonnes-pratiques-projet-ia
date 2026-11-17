<!-- Une rubrique sans objet n'est pas supprimée : écrire « sans objet » et pourquoi. -->

## Pour relire cette PR avec Claude Code
1. Dans le terminal de VS Code : `git fetch`, puis `git switch <nom de la branche>`.
2. Ouvrir une nouvelle conversation avec Claude Code.
3. Lui demander : « Explique-moi la PR de la branche <nom de la branche> », en
   commençant par <le commit ou le fichier à lire en premier>.
4. À vérifier soi-même en priorité : <les scénarios que seul le relecteur peut vérifier>.
5. À la fin : `git switch main`.

## Pourquoi
Le besoin ou l'issue concernée (ex. #12).

## Ce qui change
Résumé des changements en quelques lignes.

## Ce qui est touché
Parties du code, tests, configuration et documentation concernées.

## Choix
Ce qui a été volontairement laissé de côté, et pourquoi. Pourquoi du code neuf ou une
nouvelle dépendance, quand l'existant ne suffisait pas (pour une dépendance : résultat
de la grille de `docs/outils.md`).

## Ce qui peut casser
Ce que la modification peut affecter au-delà des fichiers modifiés, et comment on s'en
est assuré.

## Scénarios de vérification
- [ ] Scénario : … — vérifié par : test automatique `…` / vérification manuelle —
      preuve : commande lancée et extrait du résultat

## Raccourcis
Marqueurs `RACCOURCI (avant <étape>)` ajoutés, ou « aucun ».

## Non vérifié / risques
Ce qui n'a pas pu être vérifié, et les risques à connaître.

## Points d'attention pour le relecteur
- [ ] Isolation des données respectée : entre locataires, entre utilisateurs (tests présents)
- [ ] Aucun secret ni donnée réelle
- [ ] Tests ajoutés et au vert
- [ ] Aucune vérification désactivée sans justification (`noqa`, `type: ignore`, `eslint-disable`)
- [ ] Nouvelle dépendance évaluée avec la grille de `docs/outils.md`, ou aucune
- [ ] `/security-review` lancé si la PR touche une zone sensible (connexion, droits,
      saisies, requêtes en base, fichiers, services extérieurs, montants, données personnelles)
- [ ] Si `CLAUDE.md` ou un skill est modifié, l'autre a été vérifié

<!-- Remarques de relecture : un cas concret par remarque, et sa gravité :
     à corriger avant fusion / à corriger de préférence / suggestion. -->
