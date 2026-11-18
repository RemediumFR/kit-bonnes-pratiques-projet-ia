# Questions ouvertes

Sujets en attente de décision. Une question tranchée est retirée d'ici et sa décision
inscrite dans le document concerné (index de `docs/plan-et-decisions.md`).

Les questions métier et réglementaires que seul le responsable métier peut trancher
sont dans `docs/points-a-valider.md`, pas ici. Ce tableau garde les autres sujets :
hébergement, outils, postes de travail, contrats.

Dernière mise à jour : JJ/MM/AAAA.

Chaque ligne dit avec qui la question se décide, et avant quelle étape. Les lignes
ci-dessous sont des exemples tirés du projet d'origine : garder celles qui se posent
au projet, retirer les autres.

| Sujet | Avec qui | Notes |
|---|---|---|
| Suivi des erreurs (Sentry ou équivalent) | <à adapter> | Aucune donnée personnelle dans les rapports d'erreur : filtrage vérifié par un test, ou outil hébergé par nous. |
| Durée de conservation du journal d'audit | <à adapter> | À décider avant le pilote ; purge par le compte propriétaire de la base. |
| Interdire à Claude Code de lire les `.env` | Équipe | Règle `deny` sur `Read(./.env)` dans `.claude/settings.json` : évite que des secrets entrent dans les conversations enregistrées (`docs/securite.md`). Vérifier d'abord que Claude n'en a pas besoin pour diagnostiquer. |
| Chiffrement des disques des postes | Équipe | Protège le code, les `.env` et les conversations enregistrées en cas de vol du poste. Avant toute donnée réelle. |
| Seuil minimal de couverture des tests | Équipe | À décider au MVP stress-testé. |
| Durée des tests | Équipe | Causes probables et pistes : `docs/outils.md`, « Durée des tests ». Première action : mesurer. |
