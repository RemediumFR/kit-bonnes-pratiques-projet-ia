---
name: relire-une-pr
description: "À suivre quand on relit une pull request ou une branche. Grille de relecture, trois niveaux de gravité, un cas concret par remarque, revue de sécurité sur les zones sensibles. Prépare la relecture humaine, ne la remplace pas."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Relire une PR

De préférence dans une **nouvelle conversation**, pas dans celle qui a écrit le code.
Le rapport est rédigé en français et remis à l'humain : ne rien publier sur GitHub
(commentaire, approbation) sans son accord.

## 1. Lire

- La description de la PR, en commençant par « Pour relire cette PR avec Claude
  Code » : suivre l'ordre de lecture et les priorités indiqués par l'auteur.
- Le diff complet par rapport à la branche de base.
- Le code autour : appelants, fonctions appelées, tests, documents concernés.
- Les règles de `CLAUDE.md` et la liste de contrôle de l'étape en cours.

## 2. Lancer les outils

- `/code-review` pour les bugs.
- `/security-review` : l'auteur l'a lancé si la PR touche une zone sensible ;
  vérifier que c'est le cas, et le relancer ici en cas de doute.
- Relecture structurelle : si la PR crée un module, refond une partie existante ou
  modifie plus d'environ 300 lignes hors tests et migrations, et qu'elle n'a pas
  déjà été faite, la proposer à l'humain avec ces éléments ; ne lancer le skill
  `relecture-structurelle` qu'après accord.

## 3. Vérifier

- Chaque case « Points d'attention pour le relecteur » de la PR (liste du modèle
  `.github/pull_request_template.md`) : cochée **et** vraie.
- En plus :
  - aucune donnée personnelle dans les logs ;
  - les tests testent le comportement, sur PostgreSQL ;
  - chaque scénario de vérification est prouvé ;
  - les raccourcis sont marqués `RACCOURCI` et aucun ne porte sur ce qu'on ne retire
    jamais ;
  - **cohérence métier** (premier filtre avant le responsable métier,
    `docs/guide-git.md`, « Faire relire ») : ce que fait le code correspond aux
    pratiques du métier, au logiciel repris s'il y en a un, et aux points déjà
    tranchés de `docs/points-a-valider.md`. Un doute qu'on ne peut pas trancher
    n'est pas une remarque : le rapport propose une nouvelle question pour le
    responsable métier (numéro suivant, avec le nom de qui la signale).

## 4. Rédiger le rapport

- **Une remarque = un cas concret** : la situation précise qui déclenche le problème
  (par exemple « si le montant est vide, la page plante ligne 42 »), et la correction
  la plus simple.
- **Trois niveaux** :
  - **À corriger avant fusion** : bug, faille, perte de données, fuite entre locataires
    ou entre utilisateurs, règle de `CLAUDE.md` non respectée ;
  - **À corriger de préférence** : code risqué sans test, copier-coller, vraie lenteur ;
  - **Suggestion** : le reste.
- Pas d'avis de goût (la mise en forme relève de ruff et prettier), pas de « il
  faudrait peut-être » sans cas concret.
- Une relecture sans remarque est un résultat valable : ne pas en inventer.
- Terminer par ce qui n'a pas été relu en détail, s'il y en a.
- Les corrections retenues vont dans la branche de la PR relue, même si d'autres PR
  sont empilées au-dessus (skill `completer-une-pr-empilee`, module « PR empilées »).

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- Ponytail (`DietrichGebert/ponytail`, licence MIT) : un cas concret par remarque, trois
  niveaux de gravité, pas d'avis de goût.
- everything-claude-code d'affaan-m (licence MIT) : ne signaler que le certain, une relecture
  sans remarque est valable, relire avec un regard neuf.
