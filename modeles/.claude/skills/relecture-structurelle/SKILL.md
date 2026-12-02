---
name: relecture-structurelle
description: "À suivre quand un humain accepte ou demande la relecture structurelle d'une PR importante (nouveau module, refonte, plus d'environ 300 lignes hors tests et migrations). Avis sur la maintenabilité, les couches et la simplicité, sans modifier le code."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Relecture structurelle

Méthode inspirée du skill « thermo-nuclear-code-quality-review » publié par Cursor
(licence MIT), réécrite et adaptée au projet.

Objectif : vérifier qu'un changement qui fonctionne n'abîme pas la structure du code.
Un code qui marche n'est pas validé pour autant s'il complique inutilement le projet.
Le rapport est un avis pour le relecteur humain : rien n'est bloqué automatiquement
et le code n'est pas modifié.

## Ce qu'on cherche

1. **Simplifier en profondeur** : une couche, une branche ou un cas particulier
   entier pourrait-il disparaître ? Préférer supprimer de la complexité plutôt que la
   déplacer.
2. **Taille des fichiers** : un fichier qui dépasse environ 800 lignes (hors
   migrations, tests et `legacy/`) appelle une proposition de découpage par sujet
   métier. Ne jamais découper juste pour passer sous le seuil.
3. **Pas de rustines** : des « si tel cas particulier » ajoutés dans des endroits sans
   rapport signalent un modèle manquant (machine à états, table de correspondance,
   service dédié).
4. **Pas d'emballage inutile** : une fonction ou une classe qui ne fait que passer la
   main à une autre, sans rien clarifier.
5. **Types précis** : pas de `Any`, pas de conversion forcée, pas de paramètre
   optionnel qui brouille ce que la fonction attend vraiment.
6. **Chaque chose à sa place** : la logique métier dans `services/` ; `api.py` et
   `tasks.py` minces ; pas de logique d'une fonctionnalité dans le code partagé ;
   pas d'utilitaire maison quand un utilitaire du projet existe déjà.
7. **Pas d'état à moitié enregistré** : écritures en plusieurs étapes dans
   `transaction.atomic()`.
8. **Lisibilité** : « d'où vient cette valeur ? » doit trouver sa réponse vite ; pas
   d'astuce qu'il faut décoder.

## Le rapport

- En français, avec peu de remarques mais importantes, classées par gravité :
  1. régressions de structure ;
  2. simplifications importantes manquées ;
  3. rustines et cas particuliers ;
  4. couches, types et emplacement de la logique ;
  5. taille des fichiers ;
  6. lisibilité.
- Chaque remarque cite l'endroit précis et propose la restructuration, pas un simple
  renommage.
- Pas de micro-optimisation ni de remarque de pure forme.
