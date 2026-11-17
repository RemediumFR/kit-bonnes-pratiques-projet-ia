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
| Pause du mode boosté toutes les 5 PR (module mode boosté) | Équipe | Claude s'arrête et demande s'il faut continuer après 5 PR ouvertes d'affilée (`CONFIRM_EVERY` de `.claude/hooks/push_guard.py`). Pertinence à juger à l'usage : garder, changer le nombre, ou retirer. `docs/outils.md`, « Mode boosté ». |
| Mode boosté : une session par PR, à l'essai (module mode boosté) | Équipe | Chaque PR d'un plan est préparée dans sa propre session, qui n'envoie rien ; la conversation validée publie (skill `travailler-en-mode-booste`, section 8). À juger après la première chaîne : lancement des sessions sur chaque poste, sessions qui attendent une autorisation, archivage, coût réel ; garder, corriger ou retirer. `docs/outils.md`, « Mode boosté ». |
| Avancée express, à l'essai (module mode boosté) | Équipe | Claude décide seul ce que la grille du skill `avancer-en-express` lui laisse, consigne ces décisions au journal et présente le reste dans un seul message de fin ; en mode boosté, il peut aussi ajouter seul une leçon à un skill (skill `travailler-en-mode-booste`, section 9). À juger après les premiers usages : nombre de décisions prises seul et part annulée par le membre, cas de la grille manquants ou mal classés, longueur du message de fin ; garder, corriger ou retirer. `docs/outils.md`, « Avancée express ». |
