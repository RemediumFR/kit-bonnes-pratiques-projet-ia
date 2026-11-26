# Index des documents

Tous les documents du projet, avec le moment où lire chacun et quand le mettre à
jour. Importé par `CLAUDE.md`, il est chargé dans chaque conversation : il reste
court, une ligne par document. Le projet et la feuille de route sont dans
`docs/plan-et-decisions.md`, lu au besoin. Ils ont été séparés dans le projet
d'origine après un audit des jetons : Claude relit à chaque message ce qui est
chargé dans la conversation, et plus c'est long, plus chaque échange coûte.

À mettre à jour quand un document est créé, renommé, supprimé ou change de rôle.
Dernière mise à jour : JJ/MM/AAAA.

| Document | Contenu | Quand le lire | Quand le mettre à jour |
|---|---|---|---|
| `docs/plan-et-decisions.md` | le projet, l'équipe et qui solliciter, le positionnement, les modules, la feuille de route et le statut des étapes, les règles non négociables | pour situer une tâche (étape en cours), avant de solliciter un membre, avant de proposer une fonctionnalité ou un module | quand le projet, le positionnement ou les modules changent, et pour tenir à jour le statut des étapes |
| `docs/bienvenue.md` | le projet en bref, où il en est, ce qui a changé depuis la dernière étape close (liens vers les PR), ce qui attend ; cinq minutes de lecture | en premier, en arrivant sur le projet ou après une absence | dans chaque PR, quel que soit son auteur : une ligne par PR, les lignes lues retirées, 1 000 mots au plus, résumée à la clôture de l'étape (mode d'emploi en tête du document) |
| `docs/decisions-produit.md` | décisions de détail, utilisateurs et rôles, connexion et comptes | avant de travailler sur une fonctionnalité | à chaque décision sur une fonctionnalité, les rôles, la connexion ou les comptes |
| `docs/architecture.md` | architecture, stack, principes de données, décisions de mise en œuvre (module backend) | avant de toucher à la structure ou aux données | à chaque décision de structure, de stack, de données ou de mise en œuvre (contexte, décision, conséquences, date) |
| `docs/outils.md` | environnement de travail, CI et ses limites connues, évaluation des outils, outils retenus et écartés | avant de configurer l'environnement, de proposer un outil ou une dépendance ; quand la CI échoue ; quand les tests sont trop lents (« Durée des tests ») | à chaque outil ou dépendance évalué, changement de la CI ou de l'environnement, nouvelle limite de la CI constatée |
| `docs/questions-ouvertes.md` | questions en attente de décision, hors points à valider par le responsable métier | avant de prendre une décision | quand une question apparaît ; la retirer une fois tranchée, sa décision allant dans le document concerné |
| `docs/points-a-valider.md` | décisions métier et réglementaires que seul le responsable métier peut trancher, avec constat, proposition et réponse | avant de travailler sur une fonctionnalité qui en dépend ; avant de faire le point avec le responsable métier | quand une question pour lui apparaît (numéro suivant, jamais réutilisé) ; quand il répond (réponse datée, décision reportée dans le document thématique) |
| `docs/conformite.md` | obligations légales et réglementaires (module « données personnelles ») | avant toute fonctionnalité qui collecte, conserve ou transmet des données personnelles ; avant tout engagement avec un client | à chaque obligation identifiée, couverte ou close |
| `docs/securite.md` | mesures techniques de sécurité, risques connus, incidents, conduite à tenir | avant de toucher une zone sensible (la liste qui impose `/security-review` dans `CLAUDE.md`) ; **tout de suite** en cas d'incident | à chaque mesure décidée ou mise en place, risque identifié, incident ouvert ou clos |
| `docs/journal-des-problemes.md` | problèmes techniques dont la cause a demandé un diagnostic poussé | quand un problème résiste, avant de le diagnostiquer | à la fin d'un diagnostic poussé, résolu ou non (critères en tête du document) |
| `docs/guide-git.md` | procédure Git de l'équipe, dont les PR empilées | au besoin | quand la procédure Git de l'équipe change |
| `docs/guide-prompting.md` | comment rédiger une demande à Claude Code, comment lui répondre (étiquettes Q1, Q2…, modèle de réponse, niveaux d'effort, sous-agents), et comment Claude Code confie une tâche | avant de rédiger une demande, de répondre à une réponse en plusieurs points ou de confier une tâche | quand la méthode de demande ou de réponse change |
| `docs/listes-de-controle.md` | ce qui doit être vrai à chaque étape, et ce qui y est remis | au début de chaque étape et avant de la déclarer terminée | quand une exigence ou une tâche remise à plus tard apparaît ; cases cochées seulement dans la PR de clôture de l'étape |
| `docs/consommation-ia/` | jetons Claude Code de chaque membre, tarifs datés (module « conversations et jetons ») | pour suivre la consommation de l'équipe | à chaque PR (skill `archiver-les-conversations`, section 5) |
| `docs/plans-boost/` | plans du mode boosté : un fichier par chaîne de PR enchaînées sans accord à chaque PR, et le mode d'emploi du format (`README.md`) (module « mode boosté ») | avant de valider un plan du mode boosté ; en relisant la première PR d'une chaîne, qui contient son plan | écrit par Claude à la demande d'un membre (skill `travailler-en-mode-booste`) ; jamais modifié après sa validation |
| `docs/archives/` | documents historiques, non normatifs | jamais comme référence | jamais : documents figés |
| `docs/archives/conversations/` | conversations avec Claude Code, en version lisible : la source des décisions et des documents (module « conversations et jetons ») | jamais comme référence ; à la demande d'un membre, pour vérifier l'origine d'une décision (Claude demande l'autorisation avant chaque lecture) | à chaque PR, pour les membres qui l'ont choisi (skill `archiver-les-conversations`) ; un nouvel export remplace le précédent |
