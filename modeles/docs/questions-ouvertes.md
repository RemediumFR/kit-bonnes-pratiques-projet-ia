# Questions ouvertes

Sujets en attente de décision. Une question tranchée est retirée d'ici et sa décision
inscrite dans le document concerné (voir l'index, `docs/index-des-documents.md`).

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
| Sauvegarde des conversations brutes hors du poste (module conversations et jetons) | Équipe | Seule la version lisible est dans le dépôt ; le fichier brut est perdu avec le poste. Utile ou non, et où (chiffré), à décider. |
| Seuil minimal de couverture des tests | Équipe | À décider au MVP stress-testé. |
| Durée des tests | Équipe | Causes probables et pistes : `docs/outils.md`, « Durée des tests ». Première action : mesurer. |
| Mode boosté : une session par PR, à l'essai (module mode boosté) | Équipe | Chaque PR d'un plan est préparée dans sa propre session, qui n'envoie rien ; la conversation validée publie (skill `travailler-en-mode-booste`, section 8). À juger après la première chaîne : lancement des sessions sur chaque poste, sessions qui attendent une autorisation, archivage, coût réel ; garder, corriger ou retirer. `docs/outils.md`, « Mode boosté ». Bilan dans le projet d'origine, après deux chaînes : petits contextes, aucun fichier hors du plan, arrêts remontés correctement ; la relecture du diff par la conversation validée a trouvé des imprécisions avant l'envoi. Limite : l'application ne lance une session que dans un tour ouvert par l'utilisateur (skill, section 8). Avis : à garder. |
| Avancée express, à l'essai (module mode boosté) | Équipe | Claude décide seul ce que la grille du skill `avancer-en-express` lui laisse, consigne ces décisions au journal et présente le reste dans un seul message de fin ; en mode boosté, il peut aussi ajouter seul une leçon à un skill (skill `travailler-en-mode-booste`, section 9). À juger après les premiers usages : nombre de décisions prises seul et part annulée par le membre, cas de la grille manquants ou mal classés, longueur du message de fin ; garder, corriger ou retirer. `docs/outils.md`, « Avancée express ». Bilan dans le projet d'origine, après une chaîne de 5 PR : 26 décisions prises seul, aucune annulée. |
| Sessions lancées du mode boosté et modèle de réponse (module mode boosté) | Équipe | Le hook de fin de tour exige à chaque tour le modèle de réponse, et `CLAUDE.md` demande d'y proposer la prochaine étape. Une session lancée par la conversation validée n'a rien à demander à l'utilisateur : une question en fin de tour la met « en attente » et réveille la conversation validée. En attendant : une seule question, `Q1 (suite)`, remplie par « la conversation validée relit et publie la PR N » (skill `travailler-en-mode-booste`, section 8). Faut-il dispenser les sessions lancées de ces règles, dans `CLAUDE.md` et le hook ? |
| Pause avant la limite d'usage, à l'essai (module pause avant la limite d'usage) | Équipe | Claude lit l'usage du forfait avant chaque étape lourde ; à 95 % ou plus, il s'arrête à un point stable et programme son réveil après la remise à zéro (skill `pause-avant-limite`). Né hors du projet d'origine, pas encore essayé comme skill. À juger après les premiers usages : coupures évitées ou non, pauses inutiles, réveils manqués (application fermée), justesse de l'estimation du coût ; garder, corriger ou retirer. |
| Choix du modèle et de l'effort, à l'essai (module choix du modèle et de l'effort) | Équipe | Opus orchestre et implémente, Fable conçoit en effort Élevé, chaque branche est relue par un autre modèle que celui qui l'a écrite (`docs/choix-des-modeles.md`). Né hors du projet d'origine, d'un seul essai comparé. À juger par le second essai (section 8 du document) : Fable en Élevé garde-t-il son avantage de conception pour bien moins de quota ? Cet avantage tient-il quand le membre fait les mêmes réponses aux deux sessions ? Garder, corriger ou retirer. |
| Nettoyage de projet, à l'essai (module nettoyage de projet) | Équipe | Inventaire en lecture seule (`inventaire.sh`), une seule question, suppression par liste nommée, partie poste sur demande (skill `nettoyer-le-projet`). Né hors du projet d'origine, d'un nettoyage fait à la main. À juger après les premiers usages, sur plusieurs postes : justesse du classement des branches et des copies, durée de l'inventaire, éléments oubliés ou proposés à tort, place réellement rendue ; garder, corriger ou retirer. |
