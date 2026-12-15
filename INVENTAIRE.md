# Inventaire et plan de mise à jour du kit

Ce document dit d'où vient chaque partie du kit, ce qui doit y entrer, ce qui n'y
entre pas et pourquoi. Il sert de feuille de route à la mise à jour en trois lots,
puis de preuve que rien ne s'est perdu en route. La mise à jour 4, sur ce que le
projet d'origine a appris après le 17/11/2026, a sa propre section (11) ; la mise
à jour 5, qui absorbe son lot 4C jamais écrit, aussi (12).

Dernière mise à jour : 15/12/2026.

## 1. Source

| Élément | Valeur |
|---|---|
| État du kit avant la mise à jour | projet d'origine au 12/11/2026 (commits `a8a1c31` et `e8aa37a` de ce dépôt) |
| État lu pour la mise à jour | arbre de travail du projet d'origine au 17/11/2026, commit `239c426` |
| Ce que cet état contient | les PR jusqu'à la #72 (nouveau format des réponses, commit `dfed983`), plus le skill de revue des ressources de veille, pas encore en PR |
| Repère « PR #71 » | commit `ce55236` |
| Statut | aucune de ces PR n'était fusionnée dans la branche principale du projet d'origine : base solide, pas encore éprouvée par une relecture d'équipe |

Inventaire fait par trois lectures séparées (skills et hooks ; documents et règles ;
contrôles automatiques et configuration), vérifiées par sondage. Limites : le code des
hooks et des scripts n'a été lu que par ses en-têtes ; aucun test n'a été lancé ; les
versions figées n'ont pas été contrôlées en ligne.

Depuis le 29/11/2026 (`CLAUDE.md` du kit), le kit rassemble aussi les
améliorations nées dans les autres dépôts qui l'utilisent, et celles écrites
directement dans le kit. Chaque entrée de la section 10 dit sa source : le projet
d'origine, un autre dépôt (jamais nommé), ou le kit lui-même. Ce qui est encore
à l'essai est listé en section 8.

## 2. Décisions du 16 et du 17/11/2026

1. Mettre à jour le kit existant, sans repartir de zéro.
2. Découper en un tronc commun et des modules à la carte (section 3).
3. Inclure le nouveau format des réponses et le skill de revue des ressources.
4. Ajouter deux modules : « garde-fous de Claude Code » et « mode boosté », ce dernier
   marqué « à l'essai ».
5. Découper la CI en un fichier par bloc : socle, backend, interface, scripts des skills.
6. Écrire en trois lots, chacun une PR de ce dépôt : (1) tronc commun et catalogue,
   (2) backend et interface, (3) modules à la carte et garde-fous.
7. Garder la page d'accueil courte : règle nouvelle, à écrire d'abord dans le projet
   d'origine, puis à importer ici (section 8).

## 3. Le tri par bloc

« Kit » : P = présent et à mettre à jour, A = absent et à créer, = : inchangé sur le fond.

### Tronc commun (lot 1)

| Élément | Kit | Ce qui change ou ce qu'il faut créer |
|---|---|---|
| `CLAUDE.md` : contexte, documentation, interdits, avant d'écrire du code, conventions, Git, façon de travailler, procédures | P | nouveau format des réponses ; « un nouveau sujet = une nouvelle conversation » ; archive, jetons et page d'accueil à l'ouverture de la PR ; marqueur `# EN ATTENTE <numéro>` ; acronymes du métier conservés ; tests de l'interface ; contrôle de la pile avant l'accord d'envoyer (renvoi au module) ; garder la mention `# nosemgrep` du kit |
| skill `accueillir-un-membre` | = | rien |
| skill `preparer-une-modification` | P | lecture obligatoire des questions ouvertes et des points à valider ; marqueur `# EN ATTENTE` ; rubrique « Points en attente » du plan ; base de la branche (renvoi au module PR empilées) ; vérification ciblée du logiciel repris (renvoi au module reprise) |
| skill `corriger-un-bug` | = | rien |
| skill `preparer-la-pr` | P | dire où l'on en est de l'ordre des revues avant d'en lancer une ; case sans objet cochée avec sa raison ; section « Publication » courte dans le tronc commun, que les modules complètent (pile, archive, jetons, garde-fou) ; règle de nommage des conversations « PR #N : sujet » |
| skill `relire-une-pr` | P | premier filtre métier avant le responsable métier ; correction dans la branche de la PR relue |
| skill `relecture-structurelle` | = | rien |
| `docs/guide-prompting.md` | P | passe de 54 à 274 lignes : une conversation par sujet ; sous-agent, session liée ou nouvelle conversation ; répondre à Claude (règles de Claude et du membre) ; niveaux d'effort ; sous-agents ; registre des erreurs constatées |
| `docs/guide-git.md` | P | « Faire relire » et « Fusionner » (qui relit, qui fusionne, corrections du relecteur) ; « [WIP] » et CI verte avant relecture ; nom de branche sans donnée personnelle |
| `docs/outils.md` | P | grille d'évaluation enrichie (mainteneurs, versions par an, dépendances entraînées, télémétrie) ; décision d'outil maison rédigée contexte / décision / conséquences ; limites connues de la CI ; durée des tests |
| `docs/securite.md` | P | tableau « risque / ce qui pourrait arriver / conduite à tenir » ; risque accepté daté, avec son décideur ; dire ce qu'un garde-fou ne couvre pas |
| `docs/journal-des-problemes.md` | P | mode d'emploi : explication contredite gardée, statut « cause incertaine », mise à jour datée ; un problème qui revient appelle un contrôle automatique |
| `docs/listes-de-controle.md` | P | suites non traitées d'une revue en cases datées, avec leur origine ; « factoriser au troisième usage » noté comme case |
| `docs/questions-ouvertes.md` | P | même forme ; exemples transposables (lecture des `.env` par Claude, chiffrement des disques, seuil de couverture) |
| `docs/bienvenue.md` | P | entrée écrite à l'ouverture de la PR, avec son vrai numéro ; règle « rester court » (section 8) |
| `docs/plan-et-decisions.md`, `docs/decisions-produit.md` | P | index complété ; squelettes |
| `docs/points-a-valider.md` | A | nouveau squelette : numéro jamais réutilisé, proposition appliquée en attendant sous trois conditions, arrêt si obligation réglementaire |
| `README.md` | A | squelette d'installation du poste, pas à pas |
| `.github/pull_request_template.md` | P | case sans objet cochée avec sa raison ; trois cases de revues dans l'ordre, sécurité en dernier |
| `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.semgrepignore` | P | lignes propres à un module déplacées vers ce module |
| `.github/workflows/ci-socle.yml` | P | jobs `pre-commit` et `semgrep` seulement (issu de l'actuel `ci.yml`) |
| `BONNES-PRATIQUES.md` | P | sections 5 et 6 de ce document |
| `LISEZMOI.md` | P | installation par type de projet ; repères recomptés ; « ce que le kit ne contient pas » refait |

### Backend : Python, Django, PostgreSQL (lot 2)

| Élément | Kit | Ce qui change ou ce qu'il faut créer |
|---|---|---|
| skill `modeliser-les-donnees` | = | rien |
| skill `ecrire-des-tests` | = | rien côté source ; garder la section du kit « Prouver que les tests détectent une erreur », absente de la source |
| `ruff.toml` | P | rien sur le fond |
| `.env.example` | P | l'aligner sur les variables que cite la CI (incohérence actuelle du kit) |
| `pyproject.toml` | A | Python figé, mypy strict, pytest strict, dates d'exclusion des paquets récents |
| `Dockerfile`, `.dockerignore` | A | image et outil figés, utilisateur non root |
| `docker-compose.yml` | A | description plus extrait : ports sur la machine locale seulement, variable absente refusée, code en lecture seule |
| fonctions `require_env` | A | modèle prêt à copier (une quarantaine de lignes) |
| script du compte de base aux droits limités | A | modèle prêt à copier, relançable |
| outils de test : rôle limité, pannes provoquées | A | deux fichiers prêts à copier ; le jeu de données fictif en squelette |
| `.github/workflows/ci-backend.yml` | P | étapes ajoutées : journal de la base sans valeurs des requêtes refusées ; schéma de l'API à jour (si le module interface est présent) |
| `docs/architecture.md` | P | une section datée par décision |

### Interface : React, TypeScript (lot 2)

| Élément | Kit | Ce qui change ou ce qu'il faut créer |
|---|---|---|
| skills `concevoir-un-ecran`, `ecrire-du-typescript`, `verifier-dans-l-application` | A | à généraliser : maquette de référence, système de design, noms de fichiers |
| `package.json` (scripts), `.npmrc`, `.node-version` | A | versions exactes, paquets publiés depuis 14 jours au moins, aucun script d'installation |
| `eslint.config.js`, `tsconfig.json`, `.prettierrc.json`, `.prettierignore` | A | règles strictes ; pas de `any`, pas de `as` |
| `playwright.config.ts`, outils `e2e/` (axe, fausse API, tailles d'écran) | A | trois tailles d'écran, accessibilité, captures |
| `vite.config.ts`, script de contrôle du CSS construit | A | serveur local seulement ; contrôle lié à Tailwind, à retirer sinon |
| `launch.json` | A | modèle réécrit sans chemin de poste |
| `.github/workflows/ci-frontend.yml` | A | tout le job |
| pont backend + interface | A | schéma de l'API committé, types générés, vérifiés des deux côtés ; seulement si les deux modules sont présents |

### Modules à la carte (lot 3)

| Module | Éléments | Kit |
|---|---|---|
| Plusieurs entreprises clientes | règles d'isolation ; modèle de base et manager filtrés (description et extrait) ; seconde barrière en base ; service unique de visibilité ; tests d'isolation | P pour les règles, A pour les extraits |
| Données personnelles | données fictives ; journal d'audit ; verrouillage optimiste ; journaux de la base sans valeurs ; réponses non mises en cache ; `check_personal_data.py` ; `docs/conformite.md` | P en partie |
| PR empilées | skill `completer-une-pr-empilee` ; `stack_status.py`, `stack_check.py` et leurs tests ; « PR empilées » du guide Git (partir du haut de la pile, pile à deux hauts) ; contrôle de la pile dès le plan | A |
| Conversations et jetons | skill `archiver-les-conversations` ; `export_conversations.py`, `count_tokens.py` et leurs tests ; jetons par branche ; `tarifs.csv` ; modèle d'audit des jetons ; `.rgignore` ; permissions de `settings.json` ; `.github/workflows/ci-skills.yml` | P, en retard |
| Reprise d'un logiciel existant | code d'origine en lecture seule ; tests de comparaison ; valeurs propres au premier client en réglages ; exclusions `legacy/` | P |
| Garde-fous de Claude Code | hook d'avertissement « une conversation par sujet » ; hook qui refuse à Claude l'envoi vers la branche principale et les fusions ; fichier d'outils communs ; leurs tests ; bloc `hooks` de `settings.json` ; règles d'écriture d'un hook | A |
| Mode boosté et avancée express (à l'essai) | skills `travailler-en-mode-booste` et `avancer-en-express` (ajouté par la source après l'inventaire) ; `docs/plans-boost/README.md` ; partie du hook qui lit le plan ; exige les modules PR empilées et garde-fous | A |
| Veille et évaluation d'outils | skill `revue-des-ressources` ; s'appuie sur la grille de `docs/outils.md` | A |

## 4. Non repris, et pourquoi

| Élément de la source | Raison |
|---|---|
| Métier, ligne rouge produit, feuille de route, étapes fonctionnelles | propres au projet d'origine ; le kit garde un repère `<à adapter>` |
| Entrées de la page d'accueil, du journal des problèmes, du document d'architecture | seuls leur forme et leur mode d'emploi sont transposables |
| Inventaire du logiciel repris, description des écrans de la maquette, questions posées au responsable métier | contenu propre au projet ; la forme est reprise |
| Liste des valeurs fictives connues | contient des adresses et des numéros de test ; le kit ne livre que l'en-tête |
| `launch.json` tel quel | contient un chemin de poste |
| Marqueurs de raccourci, correctifs npm du moment | état passager du projet |
| Chiffres de l'audit des jetons | propres au projet ; la méthode et les leçons sont reprises |
| Second projet Django de la source | le kit dit « copier le job backend » |
| Archives de conversations et documents historiques | non normatifs, et interdits de lecture |

## 5. Ce que le catalogue affirme et qui est devenu faux

À corriger dans `BONNES-PRATIQUES.md` au lot 1, sauf mention.

| Thème | Aujourd'hui dans le catalogue | À écrire |
|---|---|---|
| 1 | une seule décision demandée à la fois | modèle de réponse Q1, Q2… en blocs à copier |
| 1 | relire dans une nouvelle conversation | ou dans un sous-agent de relecture indépendante, à effort élevé |
| 2 et 4 | archive, jetons et page d'accueil avant la description, « à chaque PR » | à l'ouverture de la PR, après l'envoi, avec le vrai numéro, sous le même accord |
| 2 | archives protégées par les seules permissions | plus `.rgignore`, car une recherche y descendait |
| 2 | jetons : un fichier par membre | plus la répartition par branche (lot 3) |
| 2 | page d'accueil lisible en cinq minutes | règle non tenue dans la source : nouvelle règle (section 8) |
| 3 | toute fusion relue par un autre membre | qui relit et qui fusionne se décide par équipe ; un membre peut relire ses propres PR dans leur ensemble |
| 3 | PR empilées : une correction se répercute | elle va dans sa PR, puis la pile est reposée ; partir du haut de la pile (lot 3) |
| 3 et 9 | branche principale protégée par le seul hook de commit | plus un hook qui refuse à Claude les envois et les fusions (lot 3) |
| 4 | rien n'est poussé ni ouvert sans accord | exception du mode boosté (lot 3) |
| 4 | ordre des revues | inchangé ; ajouter « dire où l'on en est » et les trois cases du modèle de PR |
| 6 | tests avec pytest | plus Vitest et Playwright pour l'interface (lot 2) |
| mode d'emploi | les skills d'interface n'existent pas ; 49 repères | à refaire |

## 6. Pratiques à ajouter au catalogue

### Travailler avec Claude Code (lot 1)

- Ligne en italique en tête de réponse : comment le message a été lu.
- Modèle de réponse Q1, Q2… : vide en haut, rempli en bas, en blocs à copier, une
  ligne vide entre les questions ; les étiquettes repartent de Q1 à chaque réponse.
- Prochaine étape toujours proposée comme une question du modèle ; bouton « Go, tout
  le bloc ».
- Côté membre : répondre par étiquette, numéroter ses propres points, dire si c'est une
  question, une décision ou une instruction, donner l'ordre et les limites.
- Grille d'effort à quatre niveaux ; effort entre crochets seulement pour un travail
  confié ailleurs ; effort conseillé pour la session hors du bloc.
- Sous-agents : le critère est le volume de lecture ; jamais pour le code ni pour ce
  qui demande tout le contexte ; recherche pure sur un modèle moins cher ; relecture
  indépendante à effort élevé ; jamais deux sur les mêmes fichiers.
- Rapport d'un sous-agent vérifié avant usage et terminé par ses preuves ; sous-agents
  listés en fin de réponse ; consigne archivée, donc sans donnée ni secret.
- Une conversation par sujet ou par PR ; titre « PR #N : sujet » ; nouvelle
  conversation au-delà d'environ 200 000 jetons de contexte.
- Sous-agent, session liée ou nouvelle conversation : lequel choisir, et une session
  liée par dossier de travail.
- Registre des erreurs constatées : date, erreur, ce qu'il fallait faire ; à la
  deuxième, un contrôle automatique.
- Chiffre affirmé : lire la colonne qui répond, citer le fichier et la colonne ; une
  répartition couvre tout et sa somme égale le total.
- Session ouverte hors du dépôt : règles, skills et hooks ne sont pas chargés.
- Aucune PR depuis une branche au nom automatique : la renommer dès le début.

### Documentation et décisions (lot 1)

- Points à valider par le responsable métier : numéro jamais réutilisé ; proposition
  appliquée en attendant si le code est isolé et marqué, si un tableau dit ce qu'une
  autre réponse changerait, et si la PR le signale ; arrêt si obligation réglementaire.
- Décision d'outil maison : contexte, décision, évaluation avec la grille,
  conséquences, « écarté, pourquoi », « non vérifié à la date de la décision ».
- Journal des problèmes : explication contredite gardée avec sa contre-preuve.
- Un seul accord couvre l'envoi, l'ouverture, le renommage, l'archive, les jetons, la
  page d'accueil et le second envoi.
- Suites non traitées d'une revue : cases datées dans la liste de l'étape.

### Git et PR (lot 1, sauf mention)

- Qui relit quoi et qui fusionne ; le relecteur fait un premier filtre métier.
- Correction dans la PR tant qu'elle n'est pas fusionnée, sinon nouvelle PR `fix/`.
- PR pas prête : « [WIP] » ; CI verte avant de demander la relecture.
- Avant de lancer une revue, écrire la dernière étape faite et la prochaine.
- Hook Git `pre-push` pour les envois des humains vers la branche principale.
- Lot 3 : partir du haut de la pile ; pile à deux hauts remise en ligne ; récupérer une
  PR reposée par `git fetch` puis `git reset --hard`, jamais `git pull` ; contrôle de
  la pile dès le plan.

### Tests (lot 2)

- Interface : fonctions avec Vitest ; écrans dans un vrai navigateur, à trois tailles,
  avec contrôle d'accessibilité et captures jointes à la CI.
- Fausse API réaliste pour les écrans, puis bout en bout contre le vrai backend.
- Tests lents : mesurer d'abord ; tests ciblés sans couverture au quotidien.
- Contrat entre deux services surveillé par des exemples partagés comme données.

### Sécurité et données (lots 2 et 3)

- La base n'écrit pas le texte des requêtes refusées, et un test le vérifie.
- Texte recherché jamais dans l'adresse ; réponses non mises en cache.
- Message de refus qui ne reprend pas la valeur saisie ; jamais d'erreur 500 pour une saisie.
- Interface : accord entre onglets sur la personne connectée ; page masquée sous la
  reconnexion ; interdiction d'être affichée dans une autre page.
- Lien entre services : clé par installation, seule l'empreinte gardée, comparaison en
  temps constant, HTTPS exigé hors développement, délai et taille bornés.
- Textes libres échappés selon le format de sortie ; fichiers déposés : taille, vrai
  type, nom réécrit.
- Le travail de l'utilisateur n'est jamais perdu sur une erreur ou une session expirée.

### CI, outils et dépendances (lots 1 et 2)

- npm : fichier de verrou, installation exacte, paquets publiés depuis 14 jours au
  moins, aucun script d'installation, signatures vérifiées ; exception datée pour un
  correctif de sécurité, avec sa condition de retrait.
- Scripts des skills et des hooks vérifiés par la CI : types stricts et tests.
- Fausse alerte du détecteur de secrets : son empreinte dans un fichier d'exceptions.
- Action GitHub mise à jour avec une empreinte vérifiée.
- Recopier quelques éléments avec leur licence plutôt qu'installer un paquet entier.
- Le navigateur intégré sert à explorer ; la preuve reste l'outil rejoué par la CI.

### Garde-fous et mode boosté (lot 3)

- Un hook de message avertit sans jamais bloquer ; un hook de garde bloque, y compris
  quand il est en panne.
- État du hook hors du dépôt, par conversation ; aucun réseau ; coût mesuré ;
  déclenchement filtré.
- « Forme simple » : exiger une seule forme de commande et refuser le reste, plutôt
  que chasser les contournements un par un.
- Dire ce qu'un garde-fou ne couvre pas : il protège des erreurs, pas d'une fraude.
- Mode boosté : plan écrit, phrase de validation seule dans son message, branches
  réservées, causes d'arrêt, pause toutes les N PR, plan figé par empreinte, une
  session par PR.

### Leçons tirées des problèmes et de l'audit des jetons (lots 1 et 3)

- Un hook qui bloque en cas de panne bloque aussi des commandes sans rapport quand la
  session est ouverte ailleurs que dans le dépôt.
- Un script qui réécrit des fichiers partagés par toutes les PR doit savoir ce que
  portent les autres branches, et refuser sinon.
- Une contre-preuve peut être fausse : vérifier que le contrôle visé a bien été atteint.
- Le coût vient d'abord du contexte relu et réécrit dans le cache, loin devant la
  sortie : des conversations courtes sont le premier levier.
- Reprendre une conversation après une pause réécrit tout le cache.
- Raccourcir les instructions n'est pas un levier : la part fixe pèse bien plus.
- Ce que Claude écrit ou lit reste dans le contexte et se repaie à chaque requête.
- Les discussions de règles dans de longues conversations coûtent cher.

## 7. Points d'attention pour l'écriture

- **Modules liés.** Les deux scripts de contrôle de la pile sont rangés dans le dossier
  du skill d'archivage, et les scripts d'archivage les importent. Le module « PR
  empilées » ne se copie donc pas sans ce dossier, et le module « conversations et
  jetons » exige GitHub et son outil en ligne de commande. Le dire dans le mode
  d'emploi plutôt que déplacer du code testé.
- **Paires à mettre à jour ensemble.** Le skill d'archivage et `preparer-la-pr` se
  contredisent si un seul des deux change (moment de l'archive).
- **Le mode boosté ne tient pas sans le hook de garde** ; le refus des envois vers la
  branche principale et des fusions peut, lui, servir sans le mode boosté.
- **Hooks : la partie délicate.** Environ 2 300 lignes et autant de tests, avec des
  noms propres au projet d'origine (variable de seuil, dossier d'état, étiquette,
  phrases de validation). Les renommer sans casser les tests, puis relancer les tests
  dans le kit.
- **Liens croisés de la CI.** La liste des règles de semgrep dépend des modules
  présents ; le job des scripts emprunte le verrou des dépendances du backend ; l'étape
  « schéma de l'API à jour » exige backend et interface.
- **Ce qui échoue dans un dépôt vide.** Tous les jobs sauf `pre-commit` et `semgrep` :
  garder le démarrage progressif de la CI dans le mode d'emploi.
- **Hypothèses d'organisation à dire.** GitHub et son outil en ligne de commande ; un
  relecteur et un responsable métier ; mémoire de Claude par poste ; application de
  bureau ; postes Windows avec Bash et PowerShell ; `uv` et Python 3.12 ; équipe
  francophone ; feuille de route par étapes.
- **Versions figées à reprendre telles quelles**, puis à vérifier au moment de
  l'installation (mode d'emploi, étape 9).

## 8. Écarts avec les sources et ajouts à l'essai

Ce qui diffère d'une source, et ce qui est entré dans le kit à l'essai. Jusqu'au
29/11/2026, la règle était de corriger d'abord dans le projet d'origine, puis
d'importer ici ; les tableaux datés d'avant gardent cette formulation. Depuis
(`CLAUDE.md` du kit), un point encore ouvert peut se corriger directement dans le
kit : les points des tableaux ci-dessous qui attendaient le projet d'origine
ont été repris le 29/11/2026 (décision D7 de la revue de ressources ; section 10,
« Suites de la revue du 29/11/2026 »). Chaque ligne dit la décision du membre,
avec son numéro (P1 à P26 ; P27 : la formule « à essayer dans un dépôt qui
utilise le kit » des quatre modules ci-dessous) ; « écarté » veut dire clos
côté kit.

| Point | État au 17/11/2026 |
|---|---|
| Page d'accueil : la garder courte, renvoyer vers les PR et les documents plutôt que tout raconter | écrite dans le projet d'origine (sa PR #74) et importée au lot 1 |
| Skill TypeScript : deux phrases opposées sur le jeton anti-falsification après une connexion | corrigé dans le projet d'origine par sa PR #75, dans le même sens que le kit (jeton lu dans le cookie à chaque requête). Le lot 2 l'avait noté « à corriger » à tort : il avait lu un commit antérieur à cette PR (section 10, « Lot 3A ») |
| Ordre de publication écrit à deux endroits (préparation de la PR, mode boosté) | tranché dans le projet d'origine (sa PR #75, ouverte, pas encore fusionnée) : l'ordre n'est écrit que dans la préparation de la PR, le mode boosté ne garde que ses différences ; importé au lot 1 |
| Description de deux skills mal lue par Claude Code (un « : » dans l'en-tête) | corrigée dans le projet d'origine (sa PR #75) ; les skills du kit dont la description contient « : » l'ont entre guillemets |

Ajouts nés dans le kit, retirés le 25/11/2026 (le kit ne devance plus le projet
d'origine, `CLAUDE.md` du kit) ; à essayer d'abord dans le projet d'origine :

| Point | État au 25/11/2026 |
|---|---|
| Remote Control des sessions lancées : un hook `PostToolUse` sur le lancement d'une session rappelle à Claude de lire son état et d'activer celui de la session lancée (décision 2 de la section 11) | écrit et testé au lot 4B, puis retiré : dans la source, la règle s'applique encore à la main. **Décision du 29/11/2026 (P1)** : à reprendre, à l'essai : le membre s'en sert et le fera évoluer. Code et tests dans une PR de code à part. |
| Suite de l'ouverture d'une PR : archive et jetons exigés seulement si le module « conversations et jetons » est installé, et rappel du comptage soumis à la même condition (décision 4 de la section 11) | écrit et testé au lot 4B, puis retiré. Défaut trouvé : le signal choisi (dossier du skill `archiver-les-conversations`) est aussi celui des scripts de la pile ; il faudra un fichier propre au module (`export_conversations.py`, par exemple). **Décision du 29/11/2026 (P2)** : à corriger dans une PR de code à part, avec un signal propre au module. |
| Leçons « appelants avant un changement de visibilité ou de droits » et « choix sensibles en toutes lettres » pour toute modification | dans la source, elles ne sont que dans le plan du mode boosté ; le lot 4A les avait mises dans `preparer-une-modification`, retirées le 25/11/2026. **Décision du 29/11/2026 (P3)** : remises dans `preparer-une-modification`, section 3, à l'essai (`questions-ouvertes.md`). Doublon gardé avec le plan du mode boosté (`travailler-en-mode-booste`, section 2), à réunir quand l'essai sera tranché. |
| Seconde branche partie du même point : par une repose tant qu'elle n'est pas envoyée, par une fusion ensuite | la source dit encore « à reposer », alors que sa règle « une branche envoyée ne se réécrit plus » demande une fusion une fois envoyée : à corriger dans la source. **Décision du 29/11/2026 (P4)** : corrigé dans le kit (`preparer-la-pr`, section 6). |
| Passage d'une PR réservée en « prête à relire » : la description complète reprend les cases de la réservation | absent de la source (`gh pr edit --body-file` remplace pourtant ces cases) ; retiré du kit. **Décision du 29/11/2026 (P5)** : remis dans `preparer-la-pr`, section 6. |
| CI indisponible : règle de fusion avec preuve écrite | provisoire et à valider dans la source ; le kit la marque provisoire aussi. **Décision du 29/11/2026 (P6)** : écart gardé, la règle reste provisoire. |

Pratiques triées « reprises » au lot 4C (section 11) qui ne sont, dans la source,
que des cases non cochées de ses listes de contrôle : passées ici le 25/11/2026
(section 12, décision 3). Elles entrent dans le kit une fois faites dans la source.
**Décision du 29/11/2026 (P7)** : les neuf entrent dans le kit, à l'essai, dans une
PR backend à part, chacune avec ses tests.

| Point | État au 25/11/2026 |
|---|---|
| Adresses IPv6 regroupées par bloc /64 (limites de connexion) | case non cochée dans la source |
| RLS vérifiée sur toutes les tables par un test qui les énumère (catalogue de PostgreSQL) | case non cochée ; la source a un test sur une liste de tables écrite à la main, qu'elle veut remplacer |
| Clés étrangères composées (`id`, identifiant d'entreprise) | case non cochée |
| Démarrage refusé si le compte de la base est trop puissant | case non cochée ; la source le vérifie par un test, pas au démarrage |
| Règles Semgrep figées | case non cochée ; seule la version de l'outil est figée |
| Numéros fictifs dans les plages réservées | case non cochée |
| Même réponse à la création d'un compte, que l'email existe ou non | case non cochée |
| Durée de validité du mot de passe provisoire | case non cochée |
| Limite de débit et compte de base limité pour chaque service | cases non cochées |

Repéré en écrivant le lot 5A (25/11/2026), à trancher d'abord dans le projet
d'origine :

| Point | État au 25/11/2026 |
|---|---|
| Page d'accueil, équipe de plus de deux membres : l'auteur d'une PR retire les lignes des autres membres qu'il a lues, alors qu'un troisième membre ne les a peut-être pas encore lues | la source, à deux membres, ne rencontre pas le cas ; le kit garde sa règle et le signale dans les hypothèses du `README.md`. Piste : ne retirer une ligne qu'une fois lue par tous les autres membres. **Décision du 30/11/2026 (P8)** : écart gardé, à revoir quand une équipe de trois membres utilisera le kit ; limite écrite là où la règle s'applique (mode d'emploi de `docs/bienvenue.md`, `docs/outils.md`, catalogue, `README.md`). |
| Modèle de réponse : `CLAUDE.md` dit encore « si la réponse attend au moins une réponse », alors que le guide-prompting dit « dans chaque réponse », sans exception | même écart dans la source ; cohérent sur le fond (la question de la suite est toujours posée), mais un débutant peut y lire une dispense. Le kit reste identique à la source ; à aligner d'abord dans le projet d'origine. **Décision du 29/11/2026 (P9)** : corrigé dans le kit : « dans chaque réponse ». |

Repéré en écrivant le lot 5B (25/11/2026), à trancher ou à écrire d'abord dans le
projet d'origine :

| Point | État au 25/11/2026 |
|---|---|
| Réglage GitHub « Automatically delete head branches » : c'est la suppression de la branche fusionnée qui fait viser `main` à la PR empilée suivante | actif dans le dépôt de la source (vérifié par `gh api`, `delete_branch_on_merge=true`), mais absent de son guide Git ; décrit dans le guide Git du kit (« 8. Fusionner », « Après chaque fusion »). À écrire dans le guide Git de la source. **Décision du 29/11/2026 (P10)** : écarté, le kit est déjà juste ; reste à écrire dans la source. |
| Guide Git, « Remettre en une seule ligne une pile à deux hauts » : dit encore que l'archive d'une branche posée sur un seul haut « serait refusée », et, en cas de conflit sur les jetons ou les conversations, « relancer le comptage ou l'export » | la rubrique « Conflits » de la source dit désormais « pilote de fusion, jamais de résolution à la main ». Le kit reste identique à la source ; à aligner d'abord dans le projet d'origine. **Décision du 29/11/2026 (P11)** : corrigé dans le kit : pilote de fusion, jamais de résolution à la main. |
| Case d'exemple « Reporté — archive : refusée par stack_check.py » (`preparer-la-pr`, section 6) | le refus vient désormais de `merge_archives.check_archive_target`, plus de `stack_check.py` ; la source garde ce nom (et son hook le cite aussi). Le kit garde le nom de la source. **Décision du 29/11/2026 (P12)** : à corriger dans une PR de code à part (message du hook, test, case d'exemple). |
| « Relancer le comptage » en cas de conflit sur un comptage, « pilote non réglé » (skill `archiver-les-conversations`, section 5, « Branches empilées ») et « relancer le comptage ou l'export » (`travailler-en-mode-booste`) | contredisent la section 2 du même skill (pilote non réglé : `git merge --abort`, le régler, relancer la fusion). Le kit reste identique à la source ; à aligner d'abord dans le projet d'origine. **Décision du 29/11/2026 (P13)** : corrigé dans le kit (skill d'archivage, section 5 ; mode boosté). |
| « À l'ouverture de chaque PR » pour l'archive et le comptage (`CLAUDE.md`, skill d'archivage section 5, `preparer-la-pr` section 4, `docs/outils.md`) | la source archive et compte désormais à chaque publication d'une PR (skill d'archivage, section 1). Le kit reste identique à la source ; à aligner d'abord dans le projet d'origine. **Décision du 29/11/2026 (P14)** : corrigé dans le kit : « à chaque publication d'une PR ». |
| Faux positif connu `\n@pytest.mark.parametrize` : la règle dit « liste inchangée », mais la source a ajouté la valeur à `valeurs-ignorees.txt` quelques minutes après | valeur générique (tout projet qui archive du code pytest la rencontre) ; le kit garde la règle et sa liste vide (tri : valeurs N). À trancher d'abord dans la source. **Décision du 29/11/2026 (P15)** : corrigé dans le kit : la valeur est livrée dans `valeurs-ignorees.txt`, avec un test. |

Repéré en écrivant le lot 5C (25/11/2026), à aligner d'abord dans le projet
d'origine :

| Point | État au 25/11/2026 |
|---|---|
| `docs/outils.md`, « Vérification de la version au démarrage », « Où le hook est lu » : « la règle exacte reste inconnue » | la section « Dossier du projet au démarrage » de la même source établit désormais la règle (une session dont l'application crée la copie prend ses hooks et skills dans le dossier principal), et son hook `project_guard.py` s'appuie dessus. Le kit reste identique à la source dans les deux sections ; à aligner d'abord dans le projet d'origine. **Décision du 29/11/2026 (P16)** : corrigé dans le kit (« Où le hook est lu »). |
| Nouveautés de `docs/bienvenue.md` au démarrage : aucun résumé quand aucune PR n'est ouverte (`stack_status.py` écrit alors « Haut de la pile : main (aucune PR ouverte) », que `stack_guard.TOP_LINE` ne reconnaît pas) ; aucun test ne couvre ce cas | comportement du code de la source, repris tel quel ; le kit le dit dans les limites de `docs/outils.md`. Une équipe qui fusionne chaque PR avant d'ouvrir la suivante ne voit jamais les nouveautés : à corriger d'abord dans la source (lire `docs/bienvenue.md` sur `main` dans ce cas, par exemple). **Décision du 29/11/2026 (P17)** : à corriger dans une PR de code à part (`stack_guard.py` et un test). |
| `docs/securite.md`, risque « environnement Python d'un dossier parent » : la source n'énumère que cinq hooks, alors que `project_guard.py` et `skill_reminder.py` sont lancés de la même façon | le kit nomme les sept hooks (description du fonctionnement réel, sans règle nouvelle) ; à compléter dans la source. **Décision du 29/11/2026 (P18)** : écarté, le kit est déjà juste ; reste à compléter dans la source. |

Repéré en écrivant le lot 5D (26/11/2026), à trancher d'abord dans le projet
d'origine :

| Point | État au 26/11/2026 |
|---|---|
| Règle « jamais de date ni d'heure calculée dans un paramètre de `parametrize` ou au niveau du module » | écrite seulement dans une entrée du journal des problèmes de la source (« Règle : … »), pas dans son skill `ecrire-des-tests`. Le kit la donne dans les leçons du catalogue (section 11), comme le journal de la source, sans l'ajouter au skill. À reporter d'abord dans le skill de la source. **Décision du 29/11/2026 (P19)** : ajoutée au skill `ecrire-des-tests` du kit. |
| Section « Prouver que les tests détectent une erreur » du skill `ecrire-des-tests` du kit (casser le code un point à la fois, constater les échecs, restaurer) | absente de la source depuis toujours ; gardée au lot 2 (« garder la section du kit »), avant la règle « rien de neuf dans le kit avant le projet d'origine », et pas relevée le 25/11/2026 avec les cinq ajouts retirés. Laissée dans le kit : la retirer reviendrait sur une décision écrite. À essayer dans la source, ou à retirer du kit, sur décision humaine. **Décision du 29/11/2026 (P20)** : gardée, à l'essai (`questions-ouvertes.md`). |

Repéré en écrivant le lot 5E (26/11/2026), à corriger d'abord dans le projet
d'origine :

| Point | État au 26/11/2026 |
|---|---|
| Aide `fieldValue` des vérifications d'écran (`e2e/screens.ts`) : le libellé est placé tel quel dans une expression régulière | un libellé qui contient `(`, `.` ou `?` n'est pas trouvé tel quel (« Téléphone (fixe) » chercherait « Téléphone fixe »). Même code dans la source. Le kit garde le code de la source et dit la limite dans son commentaire ; à corriger d'abord dans la source (échapper le libellé, ou comparer le texte exact). **Décision du 29/11/2026 (P21)** : à corriger dans une PR de code à part (libellé échappé). |
| Fausse API : `hold` remplaçait une retenue encore fermée (dans la source, `holdRecord`), et les demandes qui l'attendaient ne partaient jamais | corrigé dans le kit (une retenue fermée est gardée), relevé par la relecture du lot 5E ; même travers dans la source, à corriger d'abord chez elle. **Décision du 29/11/2026 (P22)** : écarté, déjà corrigé dans le kit. |

Ajout né hors du projet d'origine, entré à l'essai par décision humaine du
26/11/2026 : exception à la règle « rien de neuf dans le kit avant le projet
d'origine » (`CLAUDE.md` du kit). Section 10, entrée du même nom.

| Point | État au 26/11/2026 |
|---|---|
| Module « pause avant la limite d'usage » (skill `pause-avant-limite`) : lire l'usage du forfait avant chaque étape lourde, s'arrêter à un point stable à 95 %, programmer un réveil après la remise à zéro | né d'une demande d'un membre pendant une longue session d'orchestration, dans un autre projet, où la consigne a été appliquée à la main ; pas encore essayé comme skill, ni dans le projet d'origine. À essayer dans un dépôt qui utilise le kit ; à garder, corriger ou retirer après les premiers usages (`modeles/docs/questions-ouvertes.md`) |

Mentions de licence ajoutées avant le passage en public, par décision humaine du
29/11/2026 : obligation de la licence MIT des sources, et non règle de travail.
Section 10, entrée « Licence et passage en public ».

| Point | État au 29/11/2026 |
|---|---|
| `LICENCES-TIERCES.md` (mentions de copyright des six sources MIT traduites de près), crédits de Ponytail dans `CLAUDE.md` et de pstack dans le modèle de PR, deux crédits sans correspondance retirés | faits dans le kit ; le projet d'origine, d'où viennent ces textes, n'a pas été comparé aux sources. À vérifier chez lui, et à y ajouter les mêmes mentions si ses fichiers portent les mêmes traductions. **Décision du 29/11/2026 (P23)** : écarté côté kit : la vérification se fait dans la source, en lecture seule depuis le kit. |

Deuxième ajout né hors du projet d'origine, entré à l'essai par décision humaine du
29/11/2026 : même exception à la règle « rien de neuf dans le kit avant le projet
d'origine » (`CLAUDE.md` du kit). Section 10, entrée du même nom.

| Point | État au 29/11/2026 |
|---|---|
| Module « choix du modèle et de l'effort » (`modeles/docs/choix-des-modeles.md`) : modèle et effort de chaque rôle, phrases de consigne par modèle, vérification croisée avant fusion, protocole d'un second essai | tiré d'un essai comparé de Fable 5.2 et d'Opus 5.5 mené le 28/11/2026 dans un autre projet, que le kit ne nomme pas ; là-bas, le document de méthode n'était pas encore fusionné. Un seul essai ; absent du projet d'origine. À essayer dans un dépôt qui utilise le kit ; à garder, corriger ou retirer après le second essai (`modeles/docs/questions-ouvertes.md`) |
| Puce de `modeles/CLAUDE.md` qui fait appliquer le tableau des rôles : l'effort d'un sous-agent ne se fixe que sur demande expresse du membre, de `CLAUDE.md` ou d'un skill | ajoutée avec le module ; l'autre projet ne l'a pas encore écrite, son document dit seulement qu'il le faudrait |
| Relecture et rédaction en volume sur Sonnet : aucun agent du kit ne fixe ce modèle, et le kit écarte le paramètre `model` à l'appel d'un sous-agent | le document renvoie à une session ouverte sur Sonnet pour la relecture ; depuis le 29/11/2026, il garde la rédaction en volume et les lectures des sous-agents sur le modèle de la session ou sur l'agent `lecteur` (section 10, « Corrections des modules « choix du modèle » et « pause avant la limite d'usage » »). Un agent sur Sonnet serait à créer d'abord dans un projet, si l'un de ces usages se confirme. **Décision du 29/11/2026 (P24)** : écart gardé. |

Troisième ajout né hors du projet d'origine, entré à l'essai par décision humaine
du 29/11/2026 : même exception à la règle « rien de neuf dans le kit avant le
projet d'origine » (`CLAUDE.md` du kit). Section 10, entrée du même nom.

| Point | État au 29/11/2026 |
|---|---|
| Module « nettoyage de projet » (skill `nettoyer-le-projet` et `inventaire.sh`) : inventaire en lecture seule, branches en quatre classes, une seule question, suppression par liste nommée ; partie poste (`Temp`, caches des outils, Docker) sur demande | tiré du nettoyage fait à la main le 29/11/2026 sur le dépôt du kit (copies de travail, 19 branches locales, 10 branches distantes) et sur un poste plein à 98 %, et de la méthode d'archivage d'un skill de clôture de session d'un autre projet, que le kit ne nomme pas. Script essayé en lecture seule sur le kit et sur le projet d'origine ; aucune suppression faite par le skill lui-même. À essayer dans un dépôt qui utilise le kit et sur un autre poste ; à garder, corriger ou retirer après les premiers usages (`modeles/docs/questions-ouvertes.md`) |

Quatrième ajout né hors du projet d'origine, entré à l'essai par décision humaine
du 29/11/2026 : même exception à la règle « rien de neuf dans le kit avant le
projet d'origine » (`CLAUDE.md` du kit). Section 10, entrée du même nom.

| Point | État au 29/11/2026 |
|---|---|
| Module « orchestration de sous-sessions » (`modeles/docs/orchestrer-des-sessions.md` et skill `cloturer-session`) : sous-agent, sous-session ou session indépendante ; brief ; repli quand le lancement est refusé ; vérification de la branche ; recette lourde en sous-agent ; clôture, compte rendu, archivage avec l'accord du membre | tiré du même autre projet que le module « choix du modèle », que le kit ne nomme pas : plusieurs lots de sous-sessions menés du 26 au 29/11/2026, son skill de clôture (écrit le 28/11/2026, suivi depuis) et une analyse des consignes du kit validée par un membre le 29/11/2026. Absent du projet d'origine. À essayer dans un dépôt qui utilise le kit ; à garder, corriger ou retirer après les premiers usages (`modeles/docs/questions-ouvertes.md`) |
| Fusion par l'orchestration : dans l'autre projet, l'orchestration fusionne elle-même les branches des sous-sessions, en local, avec l'accord du membre, et reporte les lignes des fichiers communs dans le commit de fusion | non repris, par décision humaine du 29/11/2026 : le kit garde sa règle (une PR, relue et fusionnée par un humain). Les lignes à reporter vont sur la branche, dans un commit à part, avant la PR ; cette étape n'a encore été suivie nulle part |

Repéré en écrivant l'analyse du 29/11/2026, à aligner d'abord dans le projet
d'origine :

| Point | État au 29/11/2026 |
|---|---|
| `docs/guide-prompting.md` : « Une session liée ne sert pas à alléger le contexte », alors que le skill `travailler-en-mode-booste`, section 8, prépare chaque PR dans sa session pour « un petit contexte par tâche » | même écart dans la source ; le kit reste identique à elle. À aligner d'abord dans le projet d'origine : dire que la règle vaut hors du mode boosté, ou la retirer. **Décision du 29/11/2026 (P25)** : corrigé dans le kit : la règle vaut hors du mode boosté. |
| `docs/guide-prompting.md`, « Sous-agents » : « jamais deux sous-agents sur les mêmes fichiers » écrit dans deux puces de la même liste | doublon de la source, sans effet ; à réunir d'abord chez elle. **Décision du 29/11/2026 (P26)** : corrigé dans le kit : une seule puce. |

Ajouts de la revue de ressources du 29/11/2026 (« dépôt d'accueil et méthode
vidéo »), entrés à l'essai sous la nouvelle règle (`CLAUDE.md` du kit). Section
10, entrée du même nom.

| Point | État au 29/11/2026 |
|---|---|
| Revue des ressources : images aux changements de plan, horodatées, nombre selon la durée, consignes de lecture des images (idées de `claude-video`) | essayé sur la vidéo de la revue (10 images de plus que la grille de 3 s, dont 4 pendant un défilement de 0,4 s qui montrent une liste entière, coupée sur la grille). L'essai prévu sur deux autres vidéos (YouTube, Instagram) n'est pas fait : le membre a choisi d'avancer sans lui. À faire à la prochaine revue ; à garder, corriger ou retirer ensuite |
| Modèle du dépôt d'accueil (`accueil/`) | premier usage sur le poste d'un membre depuis le 29/11/2026 : jonction suivie par Claude Code, écriture dans un dépôt géré refusée, texte du hook de démarrage reçu (essai sans interface) ; règles de lecture en attente de la confiance du dossier. Première vraie session dans l'accueil le même jour : hook lancé, skill personnel chargé par la jonction, guide de réponse importé, deux copies signalées en retard sur le kit après la fusion d'autres PR. À revoir le 06/12/2026, avec l'import du script de contrôle des outils personnels (essayé dans cet accueil seulement, décision D20) et le rangement des notes de reprise |

Ajout des suites de la revue du 29/11/2026, à l'essai sous la nouvelle règle
(`CLAUDE.md` du kit). Section 10, entrée du même nom.

| Point | État au 29/11/2026 |
|---|---|
| Garde-fous du kit lui-même (`.claude/settings.json` à la racine, `.gitignore` des réglages personnels) : hook `Stop` qui lance `modeles/.claude/hooks/turn_guard.py`, règles `deny` (Bash et PowerShell) qui freinent les formes courantes de `gh pr merge` et de l'envoi vers `main` | hook essayé à la main avec la commande du réglage (refus d'un tour sans modèle, tour conforme accepté, interrupteur) ; règles `deny` pas encore essayées, et sans garantie : une autre écriture de la commande passe (`bash -c`, `git -C`, `gh api`), et `main` n'est pas protégée sur GitHub. Effet après la fusion pour les sessions dont l'application crée la copie de travail. À garder, corriger ou retirer après les premiers usages |

Ajout écrit dans le kit le 30/11/2026, à l'essai (`CLAUDE.md` du kit). Section
10, entrée « Remerciements réunis dans un seul fichier ».

| Point | État au 30/11/2026 |
|---|---|
| `modeles/REMERCIEMENTS.md` : tous les crédits dans un seul fichier, une entrée par source ; rubriques « Sources d'inspiration » retirées des skills et des documents ; `revue-des-ressources` écrit les crédits dans ce fichier | écrit dans le kit, pas encore essayé. Premier usage prévu : la revue des ressources « Vidéos à traiter », dont la PR se pose sur celle-ci. À garder, corriger ou retirer ensuite |

Consignes du dépôt et paramètres par dépôt, entrés à l'essai le 02/12/2026 sous
la règle du 29/11/2026 (`CLAUDE.md` du kit), après un essai dans un dépôt qui
utilise le kit (une bibliothèque sans dépôt distant, créée depuis un dépôt
d'accueil le même jour). Section 10, entrée du même nom. Chaque ligne est à
garder, corriger ou retirer après les premiers usages.

| Point | État au 02/12/2026 |
|---|---|
| Ligne de tête des 20 skills du kit : lire le `DEPOT.md` de leur dossier, qui complète ou remplace des points du skill et prime sur lui ; rubrique « Consignes du dépôt » de `modeles/CLAUDE.md` ; « Consignes du dépôt appliquées » dans le plan, la description et le modèle de PR | éprouvé dans le dépôt d'essai (quatre `DEPOT.md`, dont des remplacements et un désaccord placé exprès). Non isolé : ce qui fait lire `DEPOT.md`, la ligne de tête ou `CLAUDE.md` ; à mesurer par le rapport `skills` de `measure_reads.py` |
| Valeurs du dépôt : les 27 repères des skills deviennent « valeur du dépôt « clé », dans `DEPOT.md` » (26 clés), données par des puces « Valeur « clé » : … » des « Ajouts » | jamais éprouvé tel quel : le dépôt d'essai n'avait pas de skill à valeurs. Risque : un skill en squelette (`lancer-la-demo`, 8 valeurs) devient peu lisible sans son `DEPOT.md` ; une clé renommée dans le kit casse les `DEPOT.md` des dépôts (le test le dit à la mise à jour) |
| Test de forme des `DEPOT.md` (`modeles/.claude/hooks/tests/test_depot_md.py`) : rubriques, remplacements (citation présente dans le skill, consigne, risque), et, avec `.claude/kit.toml`, chaque valeur attendue | repris du dépôt d'essai et étendu. La ligne de tête n'est contrôlée que sur les skills du kit, nommés dans le test (`KIT_SKILLS`, tenue égale au dossier des skills par un test qui ne tourne que dans le kit) : un skill propre au dépôt n'est jamais refusé. Limite : le test ne voit pas une contradiction écrite dans les « Ajouts » ; la règle de `CLAUDE.md` la couvre |
| `.claude/kit.toml` : commit du kit, valeurs du dépôt (préfixe des noms, dossiers du code, seuils, règles Semgrep), contrôles coupés chacun avec son risque ; lu par `hook_support.py` (hooks), `kit_values.py` (scripts du skill d'archivage), avec les règles de `kit_rules.py`, en deux copies identiques que vérifie un test, et par `ci-socle.yml` ; nouveau hook de démarrage `kit_status.py` (`--check`, `--valeur`) ; règle `ask` sur `Edit(./.claude/kit.toml)` ; exemple `kit.exemple.toml` | jamais éprouvé dans un projet : seul `--check` a tourné sur le fichier du dépôt d'essai (valide une fois `schema = 1` ajouté). Sans fichier, valeurs du kit. Fichiers du tronc commun, quels que soient les modules : `.claude/hooks/kit_status.py`, `hook_support.py` et `kit_rules.py`, dont `ci-socle.yml` dépend désormais. Limites écrites dans `modeles/docs/outils.md`, « Paramètres du dépôt (kit.toml) » : couper `verification_version` fait aussi taire le résumé de `bienvenue.md` et l'avertissement du pilote ; le rappel du comptage dit toujours « une fois par semaine » ; la règle `ask` ne couvre pas une commande shell ; changer le préfixe d'un dépôt en service perd l'état des hooks |
| `count_tokens.py --no-merge-driver` (destination sans pilote de fusion, refusée si la destination déclare un pilote, quel qu'il soit, nommé dans le refus) et coûts des conversations du dépôt d'accueil recopiés sous « (accueil) » (`~/.claude/accueil-couts/<dossier>.csv`), chaque ligne vérifiée : nombres en chiffres ASCII et bornés, date AAAA-MM-JJ, modèle présent dans la table des tarifs, coût égal aux jetons × prix de la ligne à un millionième de dollar près | jamais éprouvés dans un projet : tests et un essai à la main dans un dépôt temporaire. Sans le fichier de l'accueil, la sortie ne change pas |
| `measure_reads.py`, rapport `skills` : `DEPOT.md` lu après l'ouverture de son skill (lu ensuite, lu aussitôt) | testé sur des conversations fabriquées ; jamais lancé sur de vraies conversations |
| Modèle `accueil/` : procédures « créer », « équiper » et « mettre à jour » un dépôt ; règles de lecture avant un plan, registre des lancements et ligne repère ; outils `lister_skills.py` (hook de démarrage) et `compter_jetons.py` (comptage du poste, dépôt des coûts de l'accueil) et leurs 49 tests ; `journal/` | outils et règles éprouvés sur le premier poste qui a un accueil (plusieurs sessions lancées, dont celles de ce chantier). Procédures écrites d'après la création du dépôt d'essai, jamais suivies telles quelles pour un vrai dépôt ; les premiers pas de « créer » (dossier, `git init`, copie par `git archive` sans conversion des fins de ligne, premier commit) ont été rejoués dans un dossier temporaire. Limites : une conversation en cours d'écriture peut empêcher le comptage d'un projet ; les tests du comptage sont sautés hors du kit tant que le kit lu sur `origin/main` n'a pas `accueil_costs.py` |
| Collecte pytest : commandes exactes des deux dossiers de tests dans `preparer-la-pr` (section 3) et `modeles/README.md` ; étape `testpaths` dans la procédure « créer » de l'accueil | constat de l'essai : un `pytest` nu à la racine d'un dépôt ne collecte pas les tests des hooks. Pas de `pytest.ini` dans les modèles : il l'emporterait sur le `pyproject.toml` d'un dépôt (documentation de pytest, non essayé) |
| Tâche remise à plus tard : la liste de contrôle de l'étape, pas les questions ouvertes | règle du kit gardée ; l'écart venait du dépôt d'essai, qui déclare lui-même son remplacement, hors de ce chantier |

Revue de sécurité par niveau de risque, entrée à l'essai le 03/12/2026 sous la
règle du 29/11/2026 (`CLAUDE.md` du kit) : née d'un échange entre un membre et
une conversation sur Fable 5.2, dans le dépôt d'accueil d'un poste, sans essai
ni projet. Section 10, entrée du même nom. Chaque ligne est à garder, corriger
ou retirer après les premiers usages.

| Point | État au 03/12/2026 |
|---|---|
| Modèle, effort et périmètre d'une revue de sécurité selon ce que le code protège (`modeles/docs/choix-des-modeles.md`, section 3.3 ; module « choix du modèle et de l'effort ») ; façon de la lancer (section 3.1) ; trois phrases de consigne (section 4.4) | jamais appliqué : règle déduite, aucune mesure ne compare les modèles sur la recherche de failles, et le modèle qui l'a proposée se juge lui-même (le document le dit). La limite du périmètre par la consigne n'a pas été essayée avec `/security-review`. À juger par l'étape 10 du second essai (section 8 du document) |
| Le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt est une zone sensible, réglages de Claude Code compris, sans condition de module (décision du membre : c'est une règle de sécurité, pas de choix du modèle) : une phrase à côté de cinq des six copies de la liste (`modeles/CLAUDE.md`, `modeles/docs/securite.md`, modèle de PR, skill `preparer-la-pr`, `BONNES-PRATIQUES.md`) | jamais éprouvé dans un projet. Effet : une PR qui touche un tel code (un hook, un script d'un skill, un outil de l'accueil, la CI) ou un réglage de Claude Code passe par `/security-review` ; la liste n'est écrite que dans le tableau de la section 3.3 de `modeles/docs/choix-des-modeles.md`. Les réglages sont `.claude/settings.json` et ses variantes locales, sans `CLAUDE.md` ni les skills (`modeles/CLAUDE.md` le dit, les autres copies y renvoient). Sixième copie laissée telle quelle : la ligne 11 de la grille du skill `avancer-en-express` est une ligne de tableau d'un skill, qu'une phrase ne complète pas sans la modifier (un `DEPOT.md` peut la citer). Conséquence en avancée express : les hooks et `.claude/settings.json` reviennent déjà à l'humain (ligne 16 de la grille), mais la ligne 11 ne cite pas la CI ; un choix dans un fichier de CI que le plan ne fixe pas reste « Seul » (ligne 6) tant que le lecteur ne suit pas le renvoi de la ligne 11 vers `CLAUDE.md`. À trancher avec cette sixième copie |
| « secrets », présent dans la seule copie de `modeles/docs/securite.md` | écart antérieur entre les copies de la liste, relevé le 03/12/2026 et laissé tel quel par décision du membre ; à trancher : l'ajouter aux autres copies, ou le retirer |
| Skills `relire-une-pr` (qui relance la revue « en cas de doute », donc sur le modèle du relecteur) et `travailler-en-mode-booste` (la session qui écrit le code lance elle-même `/security-review`) : aucun ne dit sur quel modèle tourne la revue | laissé à plus tard par décision du membre : non touchés. Le mode boosté lance la revue « dans l'ordre de `preparer-la-pr` », qui porte maintenant le renvoi vers la section 3.3 ; il ne dit rien du modèle lui-même, et c'est la session qui a écrit le code qui lance la revue. Non vérifié en pratique |
| Agent qui fixerait le modèle de la revue de sécurité, comme `lecteur` fixe Haiku | pas dans le kit : essai à faire (`modeles/docs/questions-ouvertes.md`, ligne du module) ; on ne sait pas si un agent peut fixer un modèle plus cher que celui de sa session |

Création d'un dépôt depuis l'accueil, entrée à l'essai le 15/12/2026 sous la
règle du 29/11/2026 (`CLAUDE.md` du kit) : méthode appliquée une première fois
dans le dépôt d'accueil d'un poste le 13/12/2026, puis écrite dans le kit depuis
une session lancée par cet accueil. Section 10, entrée du même nom. Chaque ligne
est à garder, corriger ou retirer après les premiers usages.

| Point | État au 15/12/2026 |
|---|---|
| Skill `creer-un-depot` (`accueil/.claude/skills/`) : quatre questions, le seul `git init -b main` d'un dossier qui n'existe pas, arrêt si le dossier existe, inscription dans l'accueil commitée seule, ouverture du dossier dans l'application ; exception de `accueil/CLAUDE.md` réduite à ce `git init` | une première occurrence : la méthode appliquée le 13/12/2026, jamais suivie telle qu'écrite. Écarté : le précédent d'un autre accueil, qui avait créé un dépôt avec son contenu en une fois (la bibliothèque du 02/12/2026, plus haut), et l'ancienne procédure « créer » qui le décrivait ; le contenu passe dans « Équiper un dépôt, nouveau ou existant ». Limite : la première session d'un dépôt vide n'a ni `CLAUDE.md` ni hooks |
| Règles `Read` et `Edit` du nouveau dépôt dans `.claude/settings.json` de l'accueil, commitées avec l'inscription | écart avec l'application du 13/12/2026, qui n'avait commité que la ligne du tableau et la fiche ; ajouté par décision du membre, pour refuser dès la création toute écriture de l'accueil dans le dépôt par un outil de fichiers. Jamais éprouvé |
| Outils propres à l'accueil (le skill, `lister_skills.py`, `compter_jetons.py`) suivis dans le tableau de `accueil/outils/README.md` comme copies fidèles du kit, tenues à jour par la comparaison à trois états | décision du membre : jusqu'ici, aucun moyen écrit de mettre à jour ces copies (mises à jour à la main, décision D27). Le script de contrôle des outils personnels essayé dans un accueil (décision D20) n'est pas dans le kit : à vérifier dans cet accueil s'il lit ce tableau |
| Revue de sécurité du skill, sur Sonnet 5.5 en Élevé, en sous-agent : nom limité à `^[A-Za-z0-9._-]+$`, chemin absolu dont le parent est le dossier des dépôts du poste et n'est dans aucun dépôt, `Test-Path -LiteralPath`, guillemets simples, aucune commande Git dans un dossier inconnu, réponse de `git init` lue, `git init -b main --`, diff de `settings.json` relu avant le commit ; conditions reprises dans l'exception de `accueil/CLAUDE.md` | écart avec la section 3.3 de `modeles/docs/choix-des-modeles.md` (Fable 5.2 pour un outil de l'accueil) : Fable sans crédits ce jour-là, Opus auteur du code ; choix du membre. Ces points viennent de la revue, pas d'un usage |
| Test des descriptions des skills de l'accueil (`accueil/outils/tests/test_skills_accueil.py`), mêmes règles que celui des dépôts | 9 tests, dont 6 refus sur des textes fabriqués ; `lister_skills.py`, `KIT_SKILLS` et `test_depot_md.py` inchangés : le skill n'est pas dans `modeles/` |

## 9. Scénarios de vérification de la mise à jour

1. Rien ne se perd : chaque ligne de la section 3 est dans le kit, ou dans la section 4
   avec sa raison.
2. Rien du projet d'origine ne fuit : la recherche de ses noms propres ne trouve rien.
3. Ni secret ni donnée personnelle : le détecteur de secrets et
   `check_personal_data.py` passent sur le kit.
4. Les scripts et les hooks copiés marchent : leurs tests et ruff passent dans le kit.
5. Essai à blanc : le kit copié dans un dossier vide passe `pre-commit run --all-files`,
   et aucun renvoi ne pointe vers un fichier absent.
6. Un module retiré ne laisse pas de trace : une installation « site internet » ne
   parle ni de Django ni d'isolation entre entreprises.
7. Aucune divergence de fond avec la source : le code des hooks et des scripts,
   comparé sans commentaires ni textes d'explication, ne diffère que par les noms
   généralisés ; les règles des skills et des documents décrivent le même
   fonctionnement que la source (comparaison par une relecture indépendante). Un
   écart voulu est dans la section 8.

## 10. Avancement

### Lot 1 : tronc commun et catalogue (17/11/2026)

État lu : le projet d'origine après sa PR #74 (page d'accueil courte), commit
`011c6ed`. Chaque ligne « Tronc commun » de la section 3 est traitée, avec ces
précisions :

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| skill `accueillir-un-membre` | noté « rien » en section 3, mais modifié : il s'appuie désormais sur les rubriques de la nouvelle page d'accueil |
| skills `corriger-un-bug`, `relecture-structurelle` | comparés à la source : rien à reprendre |
| skill `preparer-la-pr`, section « Publication » | importée de la PR #75 du projet d'origine (commit `5065dce`, PR ouverte, pas encore fusionnée : à recomparer si sa relecture la change). L'ordre complet est dans le tronc commun, les étapes des modules marquées comme telles. **Reporté** au lot 3 : le détail du contrôle de la pile (commande, codes de sortie) et la forme imposée des envois, avec leurs modules |
| skill `preparer-une-modification` | base de la branche et vérification du logiciel repris : renvois courts ; le détail (contrôle de la pile, méthode de vérification) est **reporté** aux modules « PR empilées » et « reprise d'un logiciel existant » (lot 3) |
| `docs/guide-prompting.md` | les chiffres de l'audit des jetons et les quatre lignes du registre des erreurs ne sont pas repris (section 4) ; deux lignes d'exemple généralisées |
| `docs/guide-git.md` | « PR empilées » : inchangée, **reportée** au lot 3 |
| `docs/outils.md` | sections « Conversations » et « Comptage des jetons » inchangées, **reportées** au lot 3 |
| `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.semgrepignore` | les lignes propres à un module sont repérées par un commentaire, pas encore déplacées : les modules n'ont pas de dossier à part. Déplacement **reporté** aux lots 2 (bloc ruff, partie Python et Node de `.gitignore`, ligne de l'interface dans `.gitattributes`, résultats de Playwright) et 3 (exclusions `legacy/`) |
| `.github/workflows/ci-socle.yml` | créé. L'ancien `ci.yml` reste en place, avec un avertissement en tête : il sert de source aux jobs `backend` (lot 2) et `skills` (lot 3). **À supprimer à la fin du lot 3** |
| `modeles/CLAUDE.md` | rubriques du tronc commun mises à jour ; les rubriques des modules (architecture, isolation, sécurité, reprise) sont inchangées, **reportées** aux lots 2 et 3 |

Renvois du tronc commun vers ce qui n'existe pas encore dans le kit :

| Renvoi | Cité par | Arrive au |
|---|---|---|
| skill `travailler-en-mode-booste`, hooks de Claude Code | `CLAUDE.md`, `docs/guide-prompting.md`, `docs/guide-git.md`, `docs/securite.md` | lot 3 |

`.gitleaksignore` et le hook Git `pre-push` sont cités sans être fournis : le projet
les crée lui-même (`LISEZMOI.md`, « Ce que le kit ne contient pas »).

Les deux renvois du lot 2 (skills de l'interface ; `pyproject.toml` et
`docker-compose.yml`) sont résolus par le lot 2 et retirés du tableau.
Le renvoi au skill `revue-des-ressources` est résolu par le lot 3B, ceux du skill
`completer-une-pr-empilee` et de `.rgignore` par le lot 3C : tous retirés du
tableau.

### Lot 2 : backend et interface (17/11/2026)

État lu : le projet d'origine au commit `46b8711`, sans ses modifications non
committées. Fichiers repris de ce commit ; les noms propres, les mots du métier et
les chemins de poste remplacés par des noms génériques (`LISEZMOI.md`, « Noms
génériques »).

Section « Publication » du skill `preparer-la-pr` recomparée avec la PR #75 du
projet d'origine : toujours ouverte, sans relecture ni commit depuis `5065dce`. Deux
précisions manquaient au kit et y sont ajoutées (« forme de l'ouverture et de la
description » parmi les différences du mode boosté ; archive faite sur la branche
que désigne le contrôle des autres PR). Le reste des écarts est voulu : noms et
dates retirés, détail de la pile reporté au lot 3.

#### Backend

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| skill `modeliser-les-donnees` | comparé à la source : rien à reprendre |
| skill `ecrire-des-tests` | section « Prouver que les tests détectent une erreur » gardée ; le repère sur les outils des droits de la base remplacé par les outils fournis ; la remarque sur les tests `transaction=True` reprise |
| `ruff.toml` | rien sur le fond ; `config` déclaré comme dossier du projet (`known-first-party`), sans quoi ruff range mal les imports des fichiers du kit tant que `startproject` n'a pas créé `config/__init__.py` |
| `.env.example` | aligné sur la CI : variables de connexion et de sessions ajoutées (marquées « exemple »), ports locaux, `APP_PORT` lu aussi par l'interface |
| `pyproject.toml` | créé dans `backend/`, avec `.python-version`. Date `exclude-newer` du projet d'origine, marquée à adapter |
| `Dockerfile`, `.dockerignore` | créés dans `backend/` |
| `docker-compose.yml` | une base et le backend, au lieu de deux bases et deux services : les trois règles en tête, et une phrase pour le cas de plusieurs parties. Le second service du projet d'origine n'est pas repris (section 4) |
| fonctions `require_env` | `backend/config/env.py`, avec en tête l'extrait de réglages des deux comptes de la base, que lisent les outils de test |
| script du compte de base aux droits limités | `backend/database/create-app-role.sh`. **Ajouté** : le modèle de la migration qui donne ses droits au compte (`database/migrations/app_account_privileges.py`, rangé sous `migrations/` pour que ruff le traite comme une migration), sans lequel le script ne sert à rien |
| outils de test : rôle limité, pannes provoquées | `tests/database_roles.py`, `tests/database_faults.py`, et `tests/conftest.py` qui les branche. **Ajoutés** : leurs tests (`test_database.py`, qui vérifie aussi le journal de la base ; `test_database_faults.py`). Jeu de données fictif en squelette (`fake_tenant.py`, avec le test de la langue de Faker) |
| `.github/workflows/ci-backend.yml` | créé depuis le job `backend` de `ci.yml`, avec les deux étapes ajoutées ; le job `backend` est retiré de `ci.yml`, qui ne garde que le job `skills` (lot 3) et les deux jobs du socle |
| `docs/architecture.md` | une section par décision, datée dans son titre ; deux sections d'exemple qui accompagnent les modules (droits du compte de la base, schéma OpenAPI) |

#### Interface

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| skills `concevoir-un-ecran`, `ecrire-du-typescript`, `verifier-dans-l-application` | généralisés : maquette de référence, système de design (jetons à adapter), noms des fichiers communs décrits par leur rôle. Les rubriques propres au code de l'interface du projet d'origine (sortes d'erreurs de son client de l'API, mot de passe provisoire, adresses) sont réduites à leur règle |
| `package.json` (scripts), `.npmrc`, `.node-version` | repris ; versions exactes du projet d'origine ; ses `overrides` (correctifs npm du moment, section 4) non repris ; sa police non reprise non plus, choix d'apparence propre au projet |
| `eslint.config.js`, `tsconfig.json`, `.prettierrc.json`, `.prettierignore` | repris ; renvois vers les documents du projet d'origine retirés ; règle Tailwind marquée à retirer sans Tailwind |
| `playwright.config.ts`, outils `e2e/` | `playwright.config.ts` et `e2e/axe.ts` repris ; `e2e/fakeApi.ts` et `e2e/screens.ts` réécrits en squelette (connexion d'une session Django classique) ; **ajouté** `e2e/pages.spec.ts`, sans lequel `playwright test` ne trouve rien à lancer |
| `vite.config.ts`, script de contrôle du CSS construit | repris ; variable du port renommée ; contrôle du CSS marqué propre à Tailwind |
| `launch.json` | réécrit sans chemin de poste : `uv` et `npm` appelés par leur nom (non vérifié dans l'application de bureau) |
| `.github/workflows/ci-frontend.yml` | créé depuis le job `frontend` du projet d'origine |
| pont backend et interface | commande `export_openapi`, son test, `openapi-ts.config.ts`, et les deux étapes de CI ; les corrections du schéma propres au projet d'origine décrites dans un repère, pas reprises |

#### Lignes des sections 5 et 6 marquées lot 2

| Ligne | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| 5, thème 6 : tests avec pytest | Vitest et Playwright ajoutés (section 6 du catalogue, « Interface ») |
| 6, Tests | les quatre pratiques ajoutées |
| 6, Sécurité et données | ajoutées : journal de la base, message de refus et erreur 500, textes échappés et fichiers déposés, lien entre services, et les pratiques de l'interface (nouvelle rubrique « Interface »). **Reporté** au lot 3 : « réponses non mises en cache », qui relève du module « données personnelles » |
| 6, CI, outils et dépendances | ajoutées : npm, navigateur intégré. Déjà là depuis le lot 1 : fausse alerte du détecteur, action GitHub, recopie avec licence. **Reporté** au lot 3 : « scripts des skills et des hooks vérifiés par la CI », avec `ci-skills.yml` |

#### Report du lot 1 vers le lot 2

| Élément | Ce qui a été fait |
|---|---|
| `.gitignore` | partie Node et résultats de Playwright déplacés dans `frontend/.gitignore`. La partie Python reste à la racine : les scripts des skills, hors de `backend/`, produisent les mêmes caches |
| `.gitattributes` | ligne de l'interface déplacée dans `frontend/.gitattributes` |
| bloc ruff de `.pre-commit-config.yaml` | reste à sa place, repéré par son commentaire : pre-commit ne lit qu'un fichier, à la racine |
| `modeles/CLAUDE.md`, rubriques des modules | « Architecture » (deux comptes de la base, types tirés du schéma), « Sécurité » (journal de la base, interface) et tableau « Procédures » (skills de l'interface) mis à jour. **Reportés** au lot 3 : « Isolation des données », « Reprise d'un logiciel existant » |

### Lot 3A : rattrapage du tronc commun et de l'interface (17/11/2026)

Le lot 3 est découpé en quatre PR empilées (décidé le 17/11/2026) : A rattrapage,
B modules légers, C conversations, jetons et PR empilées, D garde-fous, mode boosté
et avancée express.

**Correction des états lus.** Le lot 2 a lu le commit `46b8711`, qui est
*antérieur* au commit `011c6ed` du lot 1 dans la pile des PR du projet d'origine
(vérifié avec `git merge-base --is-ancestor`). Pour les fichiers du lot 2, seul le
skill TypeScript a changé entre les deux (correction du jeton, déjà dans le kit).

**État lu pour le lot 3** : le haut de la pile du projet d'origine, sa PR #86,
commit `112d92c` ; aucune de ses PR n'est fusionnée. Changements du tronc commun et
de l'interface depuis `011c6ed`, repris ou non :

| Fichier de la source | Ce qui a été fait |
|---|---|
| `CLAUDE.md` | dossier `.claude/agents/` et règle de l'agent `lecteur` repris. **Reportés** : vérification du haut de la pile au démarrage (lot 3C, PR empilées, et 3D, son hook), exceptions du mode boosté et de l'avancée express (lot 3D) |
| `docs/guide-prompting.md` | « Résumer ou repartir » et « lecture simple sur Haiku » repris, sans les chiffres de l'audit des jetons (section 4) ; la phrase de l'avancée express est **reportée** au lot 3D |
| `.claude/agents/lecteur.md` | nouveau dans le kit, généralisé |
| skill `concevoir-un-ecran` | saisie tolérante, règles d'animation, pires données, questions « à trancher » et sources reprises ; renvois aux captures de veille non repris (archives) |
| skill `ecrire-du-typescript` | correction du jeton déjà dans le kit ; description entre guillemets déjà dans le kit |
| skill `preparer-la-pr` | renvoi précis à la section du mode boosté : **reporté** au lot 3D, avec le skill |
| `docs/outils.md` | outils évalués repris (agent `lecteur`, QA-swarm, `claude-code-setup`, Find Skills, skills d'Emil Kowalski, Strix), sans les chiffres de coût ; « Vérification de la version au démarrage » et « Avancée express » **reportées** au lot 3D |
| `docs/listes-de-controle.md` | compte de démonstration (pré-commercialisation), usage sur mobile (avant le pilote) repris ; cases propres au projet non reprises |
| `docs/journal-des-problemes.md`, `docs/questions-ouvertes.md`, `docs/securite.md`, `docs/bienvenue.md` | entrées propres au projet (section 4) : rien à reprendre sur la forme |

### Lot 3B : modules légers (17/11/2026)

État lu : le projet d'origine au commit `112d92c` (haut de sa pile, PR #86), par
`git show`, sans toucher à son arbre de travail. Noms propres et mots du métier
remplacés par les noms génériques du kit (`tenant_id`, locataire, `make_tenant`,
préfixe `APP_`) ; le réglage de connexion de la Row-Level Security devient
`app.current_tenant_id`. Décisions du 17/11/2026 : les extraits de code vont dans
une app `backend/tenants/` ; les tests de la source sont repris généralisés, avec
des modèles d'exemple (`accounts.User`, `records.Record`) marqués à adapter ; le
code du journal d'audit et du verrouillage optimiste n'est pas copié, seules leurs
règles sont comparées.

#### Lignes de la section 3

| Module, élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| Plusieurs entreprises clientes : règles d'isolation | rubrique « Isolation des données » de `modeles/CLAUDE.md` reliée aux fichiers ; catalogue complété (connexion qui demande le locataire à la base, un seul point de création, aucun accès à tous les locataires, fermé par défaut, modèles fournis) |
| modèle de base et manager filtrés | `backend/tenants/models.py` (`Tenant`, `TenantScopedModel`, `TenantScopedManager`, `TenantScopedQuerySet`, écritures vérifiées), `errors.py`, `context.py` (locataire courant, transmis à la base), `apps.py`. **Ajoutés** : `middleware.py`, réécrit sans le modèle d'utilisateur de la source (qui le rangeait avec ses comptes), et `services/tenants.py` (`new_tenant`) |
| seconde barrière en base | `backend/tenants/row_security.py` (`tenant_row_security`), migrations `0001_initial` (écrite comme `makemigrations`) et `0002_tenant_row_security` ; section « Isolation entre locataires » de `docs/architecture.md` ; trois risques dans `docs/securite.md`. **Non repris** : les fonctions de la base qui donnent le locataire d'un email à la connexion (SQL propre au modèle d'utilisateur de la source) : décrites dans `docs/architecture.md`, à écrire par le projet (`LISEZMOI.md`) |
| service unique de visibilité | `backend/tenants/services/visibility.py`, modèle à adapter (rôles d'exemple : administrateur, membre, assistant) |
| tests d'isolation | `backend/tests/tenants/` : `test_tenant_context.py` (tel quel), `test_tenant_scoped_models.py` et `test_row_level_security.py` (généralisés), `test_visibility.py` (squelette). Le test de la source qui passait par une vraie connexion HTTP est remplacé par deux tests du middleware (`RequestFactory`). Champs attendus du jeu fictif listés dans `tests/fake_tenant.py`. **Non lancés** dans le kit, faute de projet Django : ruff seulement |
| Données personnelles : données fictives | déjà dans `CLAUDE.md` et le catalogue : rien à reprendre |
| journal d'audit | code non copié (décision du 17/11/2026) ; règles comparées : deux précisions ajoutées au catalogue (action refusée sans ligne ; connexion refusée inscrite dans le locataire du compte visé) ; suppression à l'échéance avec les lignes du journal, case « avant le pilote » |
| verrouillage optimiste | code non copié ; une précision ajoutée au catalogue (toute écriture sur la fiche passe par la version) |
| journaux de la base sans valeurs | fait au lot 2 ; case « avant le pilote » ajoutée pour chaque serveur qui recevra des données réelles |
| réponses non mises en cache | report du lot 2 traité : catalogue (rubrique « Interface ») et case « avant le pilote » (`Cache-Control: no-store` côté backend) ; ajoutée aussi : journaux d'accès sans paramètres d'adresse |
| `check_personal_data.py` | **reporté** au lot 3C, avec le dossier du skill `archiver-les-conversations` qui le contient ; aucune mention ajoutée ici, pour ne pas renvoyer vers un fichier absent |
| `docs/conformite.md` | comparé : aide à l'analyse d'impact (AIPD) pour les clients et durées fixées par la réglementation du secteur ajoutées ; obligations propres au métier de la source non reprises (section 4) ; guide RGPD de la CNIL, case « avant le pilote » |
| Reprise d'un logiciel existant : code d'origine en lecture seule | rubrique de `modeles/CLAUDE.md` complétée (copie sans secret, original qui continue de tourner, inventaire du logiciel repris) |
| tests de comparaison | rubrique et catalogue : écarts voulus (défauts de l'original) ; vérification ciblée en quatre points dans le skill `preparer-une-modification` (report du lot 1 traité) |
| valeurs propres au premier client en réglages | rubrique : par locataire s'il y en a plusieurs, valeurs de l'original pour le premier client, droits des modèles de documents |
| exclusions `legacy/` | déjà dans `.pre-commit-config.yaml`, `ruff.toml` et `.semgrepignore`, repérées par un commentaire. **Pas déplacées** (report du lot 1) : pre-commit, ruff et Semgrep ne lisent chacun qu'un fichier, à la racine ; même raison qu'au lot 2 pour le bloc ruff |
| Veille : skill `revue-des-ressources` | créé, généralisé : ni captures, ni comptes suivis, ni dates ni numéros de PR de la veille de la source ; outil de transcription cité en exemple ; surfaces de l'application sans le document propre à la source ; recueil des faits possible par l'agent `lecteur`. Ligne ajoutée au tableau « Procédures » de `modeles/CLAUDE.md`, pratique ajoutée au catalogue (section 9). **Reporté** au lot 3D : la phrase qui renvoie au skill `avancer-en-express` |

#### Lignes des sections 5 et 6

| Ligne | Ce qui a été fait |
|---|---|
| 5 | aucune ligne ne concerne ces modules |
| 6, Sécurité et données personnelles : « réponses non mises en cache » | ajoutée (ligne précédente) |

#### Section 7

- **Hypothèses d'organisation** : le module « plusieurs entreprises clientes » exige
  le backend et suppose un modèle d'utilisateur qui hérite de `TenantScopedModel` ;
  dit dans `LISEZMOI.md` (tableau des blocs, étape 7).
- **Liens croisés de la CI** : aucun nouveau. Les tests de `tests/tenants/` tournent
  avec `ci-backend.yml` une fois les apps d'exemple remplacées.
- Les autres points (modules liés, paires à mettre à jour, hooks) concernent les
  lots 3C et 3D.

#### Autres fichiers touchés

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/ruff.toml` | `accounts` et `records` ajoutés à `known-first-party` : sans eux, ruff range mal les imports des modèles du module tant que ces apps n'existent pas (même raison que `config` au lot 2) |
| skills `modeliser-les-donnees`, `ecrire-des-tests` | renvois vers `tenant_row_security` et `tests/tenants/` |
| `LISEZMOI.md` | tableau des blocs, retrait d'un module, étape 7, repères (99 lignes dans 42 fichiers), renvois |

Non fait dans cette PR : relecture indépendante par un sous-agent (écartée par la
décision du 17/11/2026).

### Lot 3C : conversations et jetons, PR empilées (17/11/2026)

État lu : le commit `112d92c` du projet d'origine, comme le lot 3A. Écrite
depuis la PR 3A en parallèle de la PR 3B, puis reposée sur elle le 18/11/2026 :
conflits dans `LISEZMOI.md`, `BONNES-PRATIQUES.md`, ce document et le tableau
« Procédures » de `modeles/CLAUDE.md`, résolus en gardant les deux apports. Noms propres, dates et numéros de PR du projet
d'origine retirés des scripts, des tests et des documents ; les tests restent ceux
de la source, généralisés.

**Choix de la CI des scripts (décidé le 17/11/2026).** `ci-skills.yml` ne dépend
plus du backend : `uv run --no-project`, pytest et mypy en version figée dans le
fichier, au lieu du verrou `backend/uv.lock` de la source. Le module « conversations
et jetons » s'installe ainsi sans le module backend, et le lien croisé de la
section 7 (« le job des scripts emprunte le verrou du backend ») disparaît. Les
commandes des skills suivent (`uv run --no-project --python 3.12 python …`) : les
scripts n'importent que la bibliothèque standard.

#### Conversations et jetons

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| skill `archiver-les-conversations` | repris : moment de l'archive (à l'ouverture de la PR, sous le même accord), contrôle des autres PR avant d'écrire, sous-agents, bilan, conversations en cours, recherche des données personnelles par script, répartition par branche, renommage des branches `claude/...`. Nouvelle section 6 (tests des scripts). Abonnement de l'équipe en repère |
| `export_conversations.py`, `count_tokens.py` et leurs tests | repris de la source ; décisions et revues datées du projet d'origine réduites à leur raison |
| `conversation_folders.py`, `redaction.py`, `check_personal_data.py` et leurs tests | nouveaux dans le kit. Nom du fichier de mots à masquer (`redaction.py`) en repère ; dossiers d'exemple `projet`, `projet-clients`, `projet/frontend` |
| `valeurs-ignorees.txt` | en-tête seul (section 4). Le test qui exigeait au moins une valeur accepte une liste vide |
| jetons par branche | repris (`count_tokens.py --by-branch`, colonne `branche`) |
| `tarifs.csv` | identique à la source : rien à reprendre |
| modèle d'audit des jetons | `docs/consommation-ia/modele-audit.md`, squelette tiré de l'audit de la source : méthode et pistes de mesure, sans aucun chiffre (section 4) |
| `.rgignore` | repris tel quel |
| permissions de `.claude/settings.json` | celles du kit sont déjà celles de la source, hors les deux règles `deny` des captures de veille (module veille, PR 3B). Le bloc `hooks` est **reporté** à la PR 3D |
| `.github/workflows/ci-skills.yml` | créé (choix ci-dessus) ; `ci.yml` supprimé. Les étapes des hooks de la source (`HOOK_DIR`) sont **reportées** à la PR 3D |
| `docs/outils.md`, « Conversations » et « Comptage des jetons » | reprises : recherche et `.rgignore`, effet sur VS Code, branche d'archivage, répartition par branche, audit ponctuel ; contexte de l'offre Claude en repère ; ligne « Intégration continue » refaite pour `ci-skills.yml` |

#### PR empilées

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| skill `completer-une-pr-empilee` | repris, généralisé ; renvoi au mode boosté marqué comme module |
| `stack_status.py`, `stack_check.py` et leurs tests | repris, rangés dans le dossier du skill d'archivage (section 7, « Modules liés »), ce que disent le skill, `docs/guide-git.md` et `LISEZMOI.md` (« Modules liés ») |
| « PR empilées » de `docs/guide-git.md` | reprise : commande et codes de sortie du contrôle, partir du haut de la pile, pile à deux hauts (exemple généralisé), récupération par `git fetch` puis `git reset --hard`. La puce du mode boosté est **reportée** à la PR 3D |
| contrôle de la pile dès le plan | skill `preparer-une-modification`, section 2 : commande et réponse citée dans le plan |
| skill `preparer-la-pr`, détail du contrôle de la pile | commande et codes de sortie (0, 1, 2) repris dans l'étape 1 de la publication. La forme imposée des envois est déjà dans le kit (paragraphe « garde-fous ») ; son hook est **reporté** à la PR 3D |
| `modeles/CLAUDE.md` | rubrique « Git » : exception des envois de `completer-une-pr-empilee`, vérification du haut de la pile au début de chaque conversation ; ligne du skill dans « Procédures ». Le hook de démarrage qui le vérifie (`stack_guard.py`) est **reporté** à la PR 3D |

#### Lignes des sections 5, 6 et 7 marquées lot 3

| Ligne | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| 5, thème 2 : archives protégées par les seules permissions | `.rgignore` livré, catalogue renvoyé au module |
| 5, thème 2 : jetons par branche | catalogue à jour |
| 5, thème 3 : PR empilées, partir du haut de la pile | catalogue à jour (section 3) |
| 5, thèmes 3, 4 et 9 : hook qui refuse envois et fusions, exception du mode boosté | **reportés** à la PR 3D |
| 6, Git et PR, ligne du lot 3 | catalogue à jour |
| 6, CI : scripts des skills et des hooks vérifiés par la CI | scripts des skills : fait (`ci-skills.yml`). Hooks : **reporté** à la PR 3D |
| 6, Leçons : script qui réécrit des fichiers partagés | ajoutée au tableau de la section 11 du catalogue, avec celle des branches préparées hors du haut de la pile |
| 6, Leçons : hook qui bloque en cas de panne | **reportée** à la PR 3D |
| 6, Leçons de l'audit des jetons | déjà au catalogue depuis le lot 1 ; la méthode renvoie au modèle d'audit |
| 7, Modules liés | `LISEZMOI.md`, étape 2 (« Modules liés »), et les deux skills |
| 7, Paires à mettre à jour ensemble | moment de l'archive relu dans les deux skills : à l'ouverture de la PR, sous le même accord, dans les deux |
| 7, Liens croisés de la CI | lien du job des scripts avec le backend supprimé (choix ci-dessus) ; les deux autres liens ne relèvent pas de cette PR |

### Lot 3D : garde-fous de Claude Code, mode boosté et avancée express (17/11/2026)

État lu : le commit `112d92c` du projet d'origine, comme le lot 3A. Écrite depuis le
lot 3A en parallèle des lots 3B et 3C, puis reposée sur le lot 3C le 18/11/2026
(conflits dans les documents communs, les deux apports gardés). Ses fichiers ne sont pas repris ici : skill
`archiver-les-conversations` (dont `stack_status.py` et `stack_check.py`),
`completer-une-pr-empilee`, `.rgignore`, permissions de `settings.json`,
`ci-skills.yml`.

Noms propres remplacés par des noms neutres, chacun avec un repère `<à adapter>` :
variable `PROJET_CONTEXT_THRESHOLD`, dossiers d'état `projet-conversation-guard` et
`projet-push-guard`. L'étiquette « mode boosté » et les phrases `mode boosté : go
<nom>` et `mode boosté : stop` sont gardées (français courant, pas un nom du
projet), avec un repère dans `push_guard.py`. Prénoms, dates de décision, numéros de
PR et mesures de poste retirés ou rendus en « projet d'origine ».

#### Section 3

| Élément | Ce qui a été fait, ou ce qui est reporté |
|---|---|
| hook « une conversation par sujet » | `conversation_guard.py` repris, avec ses tests |
| hook de garde (envois vers `main`, fusions) | `push_guard.py`, `push_guard_commands.py`, `push_guard_plan.py`, `push_guard_shell.py` repris, avec leurs tests |
| hook de vérification de la version au démarrage | `stack_guard.py` repris tel quel ; il lance `stack_status.py` du module « PR empilées » (lot 3C), dépendance dite dans son en-tête, `LISEZMOI.md` et `docs/outils.md` |
| fichier d'outils communs | `hook_support.py` et son test |
| bloc `hooks` de `settings.json` | ajouté à `modeles/.claude/settings.json`, identique à la source ; les permissions ne changent pas (lot 3C) |
| règles d'écriture d'un hook | pas de section à part dans la source : reprises dans `docs/outils.md` (sections des trois hooks : ne jamais bloquer un message, `exit 1` en cas d'échec, `onFailure`, état hors du dépôt, `python -I`) et dans le catalogue, section 1 |
| skills `travailler-en-mode-booste` et `avancer-en-express` | repris, généralisés. Dans `avancer-en-express` : agent `Explore` remplacé par l'agent `lecteur` (règle du kit : pas `Explore` pour une lecture), exemple du journal aligné sur la lecture simple sur Haiku, lignes « montants » et « isolation » réécrites pour le kit (repère sur les calculs du métier) |
| `docs/plans-boost/README.md` | repris, date en `JJ/MM/AAAA` |
| partie du hook qui lit le plan | `push_guard_plan.py` (ci-dessus) |
| tests des hooks dans la CI | fait à la repose sur le lot 3C (18/11/2026) : étapes `HOOK_DIR` de `ci-skills.yml`. `docs/outils.md` décrit déjà ces étapes et donne les commandes d'un poste |

#### Sections 5 et 6, lignes du lot 3

| Ligne | Ce qui a été fait |
|---|---|
| 5, thèmes 3 et 9 : branche principale protégée par le seul hook de commit | catalogue, section 3 : le hook de Claude Code nommé, renvoi vers `docs/outils.md` |
| 5, thème 4 : exception du mode boosté | catalogue, section 4 : « à l'essai », renvoi vers la nouvelle sous-section |
| 6, Garde-fous et mode boosté | nouvelle sous-section du catalogue, section 1 : « Garde-fous de Claude Code et mode boosté » |
| 6, leçon « un hook qui bloque en cas de panne… » | catalogue, section 11, avec la leçon de la forme simple |
| 6, CI : « scripts des skills et des hooks vérifiés par la CI » | fait à la repose sur le lot 3C : étapes des hooks dans `ci-skills.yml` |

#### Section 7

- « Le mode boosté ne tient pas sans le hook de garde » : dit dans `LISEZMOI.md`
  (« Dépendances entre ces modules »), le skill, `docs/outils.md` et le catalogue.
- « Hooks : la partie délicate » : noms renommés, puis tests, mypy strict et ruff
  relancés dans le kit (résultats dans la description de la PR). Deux tests exigent `stack_status.py`
  (`test_default_check_is_the_stack_status_script` et
  `test_stack_status_needs_only_the_standard_library`) : ils passent depuis la
  repose sur le lot 3C.

#### Reports des lots précédents vers le lot 3D

| Report | Ce qui a été fait |
|---|---|
| `preparer-la-pr`, forme imposée des envois | le hook nommé (`push_guard.py`) et le renvoi « Mode boosté », « Forme simple » de `docs/outils.md` ajoutés ; le reste de la section « Publication » ne change pas |
| `preparer-la-pr`, renvoi à la section du mode boosté | « section 4, étape 6 » ajouté |
| `CLAUDE.md`, exceptions du mode boosté et de l'avancée express | ajoutées dans « Façon de travailler », avec l'exception des leçons ajoutées à un skill ; aussi : dossiers `.claude/hooks/` et `docs/plans-boost/`, branches `boost/`, hook nommé dans « Interdits », deux lignes du tableau « Procédures ». Chaque ajout est marqué de son module |
| `CLAUDE.md`, vérification du haut de la pile au démarrage | partie hook (`stack_guard.py`) ajoutée dans un paragraphe à part ; la règle elle-même vient avec le lot 3C |
| `docs/guide-prompting.md`, phrase de l'avancée express | ajoutée, avec la phrase de validation du mode boosté complétée |
| `docs/outils.md`, « Vérification de la version au démarrage » et « Avancée express » | ajoutées, avec « Avertissement une conversation par sujet » et « Mode boosté » ; ligne « Hooks de Claude Code » dans « Environnement » |
| renvois du tronc commun vers les hooks et le mode boosté (lot 1) | résolus : `docs/guide-git.md` (ligne `boost` des préfixes, paragraphe « Mode boosté » des PR empilées) et `docs/securite.md` les nomment (et `docs/securite.md` reprend le risque du `.venv` d'un dossier parent) ; `LISEZMOI.md`, « Ce que le kit ne contient pas », mis à jour |

**Ajouté** : les trois questions « à l'essai » de la source dans
`docs/questions-ouvertes.md` (pause des 5 PR, une session par PR, avancée express),
que les skills citent.

**Relecture indépendante** (sous-agent) : corrigés, la commande mypy des hooks
(pytest manquait), le guide Git (ligne `boost`, paragraphe du mode boosté), la grille
de l'avancée express (pas de verdict sur un outil confié à Haiku), le risque du
`.venv` (aussi `push_guard.py`), la consigne de retrait des modules, les repères des
phrases du mode boosté. **À vérifier à la repose sur le lot 3C** : la règle de
`CLAUDE.md` « au début de chaque conversation, vérifier le haut de la pile », et la
description de `stack_status.py` et de ses codes de sortie, que cite le skill du
mode boosté.

**Non repris** : le paragraphe de la source sur l'historique des PR qui ont ajouté
les hooks à la CI (dates, titres des PR du projet d'origine) ; les chiffres de
l'audit des jetons dans « Avertissement une conversation par sujet » (section 4).

### Rattrapage de `main` (21/11/2026)

**Constat.** Les sept PR des lots 1 à 3 (#1 à #7 de ce dépôt) ont été fusionnées le
18/11/2026, mais seule la #1 visait `main`. Les #2 à #7, empilées, sont parties
chacune dans la branche du dessous : `main` ne contenait que le lot 1 (44 fichiers
sur 140). Cause : une PR empilée n'est redirigée vers `main` que si la branche
fusionnée sous elle est supprimée ; ici, aucune ne l'a été (suppression automatique
désactivée dans le dépôt) et aucune base n'a été corrigée avant la fusion. Le projet
d'origine est tombé dans le même piège le 19/11/2026 et en a tiré une règle de son
guide Git (vérifier « … into main » avant chaque fusion), à reprendre dans la mise à
jour suivante.

**Ce qui a été fait.** Branche `maj/rattrapage-main`, partie de `main` : contenu
repris tel quel de `maj/lot-3c-conversations-pile`, où la PR #7 a été fusionnée
(arbre identique au dernier commit du lot 3D, `9aae947`). Seule différence gardée de
`main` : le mode d'emploi, renommé de `LISEZMOI.md` en `README.md` sur GitHub le
18/11/2026. Renvois actifs corrigés (catalogue, `CLAUDE.md` du kit, trois fichiers
de CI et `backend/pyproject.toml` des modèles) ; ceux des sections précédentes de ce
document, historiques, gardent l'ancien nom. Paragraphe « Statut » du mode d'emploi
corrigé : il ne citait que les lots 1, 2 et 3B.

**Reste ouvert**, repris par la mise à jour suivante : le point « À vérifier à la
repose sur le lot 3C » du lot 3D ci-dessus (règle du haut de la pile dans
`CLAUDE.md`, description de `stack_status.py` et de ses codes de sortie). Clos au
lot 4A (ci-dessous).

### Lot 4A : tronc commun et PR empilées (21/11/2026)

État lu : le commit `41e5cc5` du projet d'origine (section 11), par `git show`, sans
changer de branche dans sa copie de travail. Le haut de sa pile avait avancé
(`d300b8f`) : pour les fichiers de ce lot, une seule ligne diffère, sans rapport
(tableau des outils de l'interface). Écrit sur `maj/rattrapage-main` (PR #8 encore
ouverte). Noms propres, dates de décision, numéros de PR et mesures datées retirés
ou rendus en « projet d'origine ». Aucun nouveau repère : 111 lignes dans
49 fichiers, comme avant.

#### Lot 4A : tronc commun

| Ligne de la section 11 | Ce qui a été fait |
|---|---|
| Propositions au tutoiement | `docs/guide-prompting.md`, règle 2 et exemple de modèle rempli ; catalogue, section 1 |
| Modèle contrôlé par un hook | `docs/guide-prompting.md` : paragraphe marqué « avec le module garde-fous », à retirer sans lui ; **renvoi en attente** vers `docs/outils.md`, « Contrôles de fin de tour », qui arrive avec le hook `turn_guard.py` au lot 4B |
| Agent `lecteur-web` | `.claude/agents/lecteur-web.md` (le mot du métier d'origine, dans la liste des noms interdits en recherche, remplacé par « client ») ; `docs/guide-prompting.md`, « Sous-agents » ; structure du dépôt de `CLAUDE.md` ; catalogue, section 1 ; tronc commun du mode d'emploi. Son emploi par le skill `revue-des-ressources` est au lot 4C (veille) |
| Vérifier « … into main » | `docs/guide-git.md`, « 8. Fusionner », et « PR empilées », « Relire et fusionner dans l'ordre » ; catalogue, section 3 |
| Branche envoyée jamais réécrite | `docs/guide-git.md` : règle d'or, « 5. Publier », « Lire `git status` », « Corriger un commit », « En cas de problème », aide-mémoire ; catalogue, section 3 |
| CI indisponible | `docs/guide-git.md`, « 8. Fusionner » : règle générale (panne, quota, facturation), et non plus provisoire ; la cause va dans « Limites connues de la CI ». Dans la source, sa PR #122 est encore « en préparation » : règle relue au commit lu, inchangée depuis ; *25/11/2026 : remise en règle provisoire, comme dans la source (section 8)* |
| Case « Reporté — » / « Sans objet — » | `preparer-la-pr`, section 6 ; catalogue, section 3. La lecture de ces cases par un hook est au lot 4B |
| Appelants et choix sensibles | `preparer-une-modification`, section 3 (dans la source, ces leçons sont dans le skill du mode boosté ; ici, pour toute modification, comme décidé au tri) ; catalogue, section 1 ; *25/11/2026 : retirées de `preparer-une-modification`, reprises dans le mode boosté comme dans la source (section 8)* |

#### Lot 4A : PR empilées

| Ligne de la section 11 | Ce qui a été fait |
|---|---|
| Mise à jour par fusion | `docs/guide-git.md`, « Mettre à jour une PR empilée », « Après chaque fusion » (`-s ours`, `git diff` vide) ; `completer-une-pr-empilee` réécrit (fusions en cascade, arrêt au premier conflit dans le code d'un autre membre) ; `CLAUDE.md`, « Git » ; seule exception, le retrait d'un secret |
| Rattraper, deux hauts, « Update branch » | `docs/guide-git.md` : « Rattraper la PR du dessous », marche à suivre des deux hauts par fusion, remarque sur le bouton dans « 8. Fusionner » |
| Réserver sa place | `preparer-une-modification`, section 7 (cases de la description selon les modules installés ; pas de branche `discussion/…`, qui vient au lot 4B) ; `preparer-la-pr`, section 6 ; `docs/guide-git.md` ; `docs/outils.md`, nouvelle section « Réservation de la pile » ; `CLAUDE.md`, « Git » ; étape 3 de `revue-des-ressources`, section 7 |
| Skills au haut de la pile | `CLAUDE.md`, « Git » |
| `preparer-la-pr`, code 1 | section 6 : repose ou fusion, plusieurs hauts, accord sur le passage en « prête à relire » d'une PR réservée |
| Scripts et tests | `stack_status.py`, `stack_check.py`, `tests/conftest.py`, `tests/test_stack_status.py`, `tests/test_stack_check.py` repris de la source et généralisés comme au lot 3D (commentaires datés, prénoms, commande `uv run --no-project`). `conftest.py` sait aussi répondre à `gh pr list --state all`, que le comptage par branche utilisera au lot 4B |

#### Laissé au lot 4B

- Forme exacte des envois (`git -C`, jamais `cd … &&`) et refus d'un second envoi
  tant qu'une étape manque (`pr_followup_guard.py`) : dans la source, décrits dans
  `preparer-la-pr` et `preparer-une-modification` ; ici, ces skills n'en disent
  rien avant que les hooks n'arrivent.
- Mode boosté : intégration par fusion, réservation de toute la chaîne. Le skill
  `travailler-en-mode-booste`, la section « Mode boosté » de `docs/outils.md` (arrêt
  sur « conflit à la repose ») et le message de `stack_guard.py` (« ou repose avec la
  commande ci-dessus ») parlent encore de repose : cohérents avec le contrôle (il
  propose une repose pour une branche jamais envoyée), à mettre à jour au lot 4B.
- Branches `discussion/…`, comptage hebdomadaire (`CLAUDE.md`, guide Git).

#### Points restés ouverts, clos ici

- Point « À vérifier à la repose sur le lot 3C » du lot 3D, repris par le
  rattrapage de `main` : la règle du haut de la pile est bien dans `CLAUDE.md`
  (« Git ») ; les codes de sortie de `stack_status.py` (0, 1, 2) cités par le skill
  du mode boosté (sortie 2, sortie 1) sont ceux du script repris ici, décrits de
  même dans `docs/guide-git.md` et `preparer-la-pr`.
- Section 11, « À recomparer » : sa PR #122 (CI) relue, ci-dessus ; ses #125, #128
  et #131 ne touchent pas ce lot (mode boosté, interface, hook) : à recomparer aux
  lots 4B et 4C.

#### Relecture indépendante

Un sous-agent a relu tout le diff. Corrigés :

- une phrase fausse : le guide Git disait que `push_guard.py` refuse à Claude tout
  envoi forcé en mode boosté ; le hook du kit accepte encore un envoi forcé
  sécurisé (`--force-with-lease=<branche>:<commit>`) sur une branche `boost/`.
  Phrase retirée ; le refus de tout envoi forcé en mode boosté arrive au lot 4B ;
- « une branche envoyée ne se réécrit plus » : règle du tronc commun (comme au
  tri), et non plus marquée « PR empilées » dans `CLAUDE.md` ; le renvoi de la
  règle d'or vers « PR empilées » devient conditionnel ;
- CI indisponible : « la CI doit être verte » et « ne pas fusionner tant que la CI
  est rouge » renvoient à l'exception ;
- passage d'une PR réservée en « prête à relire » : la description complète
  reprend les cases de la réservation, puisque `gh pr edit --body-file` les
  remplace ;
- reste de la règle de repose pour une seconde branche partie du même point
  (`preparer-la-pr` et en-tête de `stack_status.py`) : repose tant qu'elle n'est
  pas envoyée, fusion ensuite ;
- catalogue : la phrase sur le hook de fin de tour est retirée jusqu'au lot 4B
  (elle présentait le hook comme livré) ;
- points clos ici marqués comme tels plus haut (rattrapage de `main`, section 11) ;
- suggestions reprises : mention du kit retirée de `modeles/`, marqueurs de
  module, lignes en double de « Corriger un commit », `gh api user` pour un compte
  personnel, exemple PostgreSQL signalé, brouillons, ligne provisoire du mode
  boosté dans « Réservation de la pile », lignes trop longues.

**Pour le lot 4B** : la grille de `avancer-en-express` (ligne 19) cite encore
`completer-une-pr-empilee` « (envoi forcé) » ; la phrase du catalogue sur le
contrôle du modèle de réponse par un hook est à remettre avec `turn_guard.py`.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff, mypy strict, tests des scripts de la pile et du hook de démarrage
(`test_stack_guard.py`, qui lance le nouveau `stack_status.py`), repères recomptés,
relecture indépendante.

### Lot 4B : garde-fous, mode boosté, conversations et jetons (21 au 25/11/2026)

État lu : le commit `41e5cc5` du projet d'origine (section 11), par `git show` et
`git diff 112d92c 41e5cc5`, sans changer de branche dans sa copie de travail. Écrit
sur `maj/lot-4b-garde-fous-boost-jetons`, partie du lot 4A (PR #9 encore ouverte).
Le code des hooks et des scripts est repris par report du diff de la source, puis
généralisé (noms neutres avec repère, dates et prénoms retirés). Les skills et les
documents, trop éloignés de la source pour un report direct, sont réécrits par
trois sous-agents aux fichiers séparés, puis relus. Repères : recomptés à la fin
(section « Vérifications »).

Le 25/11/2026, une comparaison de fond avec la source (code sans commentaires,
règles des skills et des documents) a montré que le kit la devançait par endroits.
Décision : le kit ne devance plus le projet d'origine (`CLAUDE.md` du kit, section 9,
scénario 7). Les ajouts nés ici (décisions 2 et 4, et ceux du lot 4A) sont retirés et
inscrits en section 8 ; le lot 4A est aligné par un commit sur sa propre branche,
fusionné ensuite ici ; les écarts de fidélité de ce lot sont corrigés. Le code des
hooks et des scripts ne diffère plus de la source que par les noms généralisés.

#### Lot 4B : garde-fous de Claude Code

| Ligne de la section 11 | Ce qui a été fait |
|---|---|
| Contrôles de fin de tour | `turn_guard.py` et ses tests, bloc `Stop` de `settings.json`, interrupteur `PROJET_STOP_CHECKS` (repère) ; `docs/outils.md`, « Contrôles de fin de tour » (renvoi du guide-prompting laissé en attente par le 4A, résolu) ; phrase du catalogue remise |
| Suite de l'ouverture d'une PR | `pr_followup.py`, `pr_followup_guard.py`, refus du second envoi par `push_guard.py`, tests ; `PostToolUse` de `settings.json` ; `docs/outils.md`, « Suite de l'ouverture d'une PR » ; `preparer-la-pr`, `preparer-une-modification` |
| `hook_support.py`, délais | un seul lancement par appel (`claim_call`), remplacement de fichier retenté, lanceur ; délais des garde-fous d'envoi à 30 s (`turn_guard` et `conversation_guard` restent à 10 s, `stack_guard` à 60 s, comme la source) |
| `push_guard.py` | tout envoi forcé refusé en mode boosté ; rappels de l'application retirés avant la phrase de validation ; passage en « prête à relire » compté ; commandes qui nomment `en-preparation` lues (filtres `*reparation*`) ; forme `git -C` ; `CLAUDE.md` et guide Git |
| `conversation_guard.py`, `stack_guard.py` | rappel du comptage après 7 jours ; plusieurs hauts signalés |
| `settings.json` | `Stop`, filtres de l'étiquette, `PostToolUse` de la suite des PR ; bloc `hooks` identique à la source aux noms près ; JSON vérifié |
| Remote Control (décision 2) | règle reprise telle que la source l'applique (à la main, `docs/guide-prompting.md`), risque accepté dans `docs/securite.md`. L'automatisation, écrite puis retirée, attend le projet d'origine (section 8) |
| Étapes configurables (décision 4) | écrites puis retirées : archive et jetons toujours exigés, comme dans la source. Attend le projet d'origine, avec le défaut trouvé (section 8) |

#### Lot 4B : mode boosté et avancée express

| Ligne de la section 11 | Ce qui a été fait |
|---|---|
| Claude tranche seul | `travailler-en-mode-booste`, en-tête et section 5 (cas tranchés seul, liste des arrêts, test rouge après deux essais) ; `avancer-en-express`, sections 2, 3, 5, 7 |
| Pause, empreinte, plan | pause par le plan (`push_guard_plan.py`, `test_push_guard_plan_pause.py`), empreinte en LF ; sections « Outils requis » et fichiers générés ; `docs/plans-boost/README.md` (gabarit généralisé, 2 repères) |
| Réservation, fusion, sessions | réservation de toute la chaîne ; plus aucune repose (skill, `docs/outils.md`, « Réservation de la pile ») ; consignes des sessions, CI refaite avant publication, session suivante quand l'application refuse |
| Avancée express | journal gardé d'office, « annuler Dn » ; « (envoi forcé) » retiré de la grille (point laissé par le 4A) |
| Questions ouvertes | pause, bilans « une session par PR » et avancée express, sessions lancées et modèle de réponse |

#### Lot 4B : conversations et jetons

| Ligne de la section 11 | Ce qui a été fait |
|---|---|
| Comptage hebdomadaire, `discussion/…` | skill `archiver-les-conversations`, section 5 ; `docs/guide-git.md`, « 2. Créer une branche » ; `CLAUDE.md` ; `docs/outils.md` |
| `--by-branch`, dossiers hors dépôt, non comptés | skill, section 5 ; liste personnelle `projet-dossiers-de-conversations.txt` (repère) |
| Scripts | `count_tokens.py` découpé (`usage_files.py`, `usage_report.py`), repère du dernier comptage hors dépôt, tests |

#### Laissé de côté

- Les valeurs ignorées de la recherche de données personnelles ajoutées par la
  source (propres à ses conversations).
- Dans le skill du mode boosté : les noms de fichiers et de fonctions du code
  d'origine (les règles « appelants » et « nouvelle table » sont reprises,
  généralisées), les commandes de génération du schéma et de Node (remplacées par
  des repères).

#### Laissé à plus tard

- Recomparer les PR #128 et #131 de la source (interface, hook des branches à
  récupérer), comme prévu en section 11 : à la mise à jour 5, qui absorbe le
  lot 4C.
- Écarts de fidélité des lots plus anciens, trouvés par la comparaison de fond
  (hook `pre-push` présenté comme en place, deux règles du guide-prompting et la
  section « Décider d'un outil maison » sans équivalent dans la source, exemple
  « pars de main », questions ouvertes de méthode) : PR de rattrapage à part.
- `revue-des-ressources` : `lecteur-web` et transcription, à la mise à jour 5.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff, mypy strict, tests des hooks et des scripts du skill,
`settings.json` valide, repères recomptés, relecture indépendante, comparaison de
fond avec la source (section 9, scénario 7).

### Lot 5A : tronc commun (25/11/2026)

État lu : le commit `08c8731` du projet d'origine, toujours le haut de sa pile au
moment d'écrire (après `git fetch`, sa PR #150), donc l'état du tri de la
section 12 ; lu par `git show` et `git diff 41e5cc5 08c8731`, sans changer de
branche dans sa copie de travail. Écrit sur `maj/lot-5a-tronc-commun`, partie de
`maj/lot-5-inventaire` (`5eafd8c`). Noms propres, dates de décision, numéros de PR
et mesures datées retirés ou rendus en « projet d'origine ». Aucun nouveau
repère : 123 lignes dans 54 fichiers, comme avant.

| Ligne de la section 12 | Ce qui a été fait |
|---|---|
| Index des documents | `docs/index-des-documents.md` (nouveau) : le tableau qui finissait `plan-et-decisions.md`, plus une ligne pour le plan lui-même et une pour `docs/plans-boost/` (présente dans la source), lignes de module marquées (architecture, conformité, consommation, plans du mode boosté, conversations archivées), comme le dit le mode d'emploi ; les lignes propres à la source (inventaire du logiciel repris, écrans de la maquette, site vitrine) ne sont pas reprises. Importé par `CLAUDE.md` (« Contexte », « Documentation du projet ») ; `modeles/README.md` ; renvois de `listes-de-controle.md`, `questions-ouvertes.md` et `bienvenue.md` (« Par où commencer ») ; mode d'emploi, tronc commun ; catalogue, « Par où commencer » et section 2 |
| Tableau « Documents du projet » (R−) | retiré de `plan-et-decisions.md` : son en-tête renvoie à l'index, et sa section « Documents du projet » n'est plus qu'un renvoi, comme dans la source ; renvois de `preparer-la-pr` (section 4) et `revue-des-ressources` (sections 2 et 5) |
| Descriptions des skills | les 16 `SKILL.md` du kit commencent par « À suivre quand… », 300 caractères au plus, entre guillemets : reprises de la source, mots du métier retirés, modules dits quand il le faut (« si l'équipe empile ses PR »). « Mesurer les lectures de Claude » (`archiver-les-conversations`) attend `measure_reads.py` au lot 5B ; le dix-septième skill de la source (`lancer-la-demo`) arrive au lot 5D. Test `.claude/hooks/tests/test_skill_descriptions.py` repris ; seule différence de code : au moins 6 skills trouvés (le tronc commun) au lieu de 17, puisque des modules peuvent être retirés. Essai qui échoue : une description qui ne commence pas par « À suivre quand » fait échouer le test (copie dans un dossier temporaire). Mode d'emploi : le test reste quand le module garde-fous est retiré ; catalogue, section 1 |
| Recherche ciblée (R ; « Toujours lire » : R−) | `preparer-une-modification`, section 2 (« Situer la tâche » ; le tri de la section 12 dit « section 1 » par erreur) ; le chiffre de la source devient « moins d'une conversation sur deux » ; catalogue, section 1 |
| Modèle sans exception, message d'attente (R ; dispense : R−) | `docs/guide-prompting.md` : règle 2, paragraphe « Pas d'exception » à la place de la dispense ; un message qui attend la réponse du membre n'est pas un message d'attente ; catalogue, section 1. « Lancé pendant ce tour ou le précédent » arrive au lot 5C avec `turn_guard.py` : le hook du kit ne reconnaît encore que le tour en cours, et le guide ne décrit que ce qu'il fait |
| Remote Control au premier tour | `docs/guide-prompting.md`, « Le Remote Control suit les sessions lancées » ; `travailler-en-mode-booste`, section 8 ; catalogue, section 1 |
| Erreur constatée | `docs/guide-prompting.md`, « Erreurs de Claude constatées » : troisième ligne d'exemple. Sa colonne « Ce qu'il fallait faire » s'en tient au rapport par message, déjà exigé par le skill du mode boosté ; la relance d'office et le contrôle par `turn_guard.py` s'y ajoutent au lot 5C, qui les apporte |
| Page d'accueil (R ; « deux ajouts » : R−) | mode d'emploi de `docs/bienvenue.md` réécrit ; `CLAUDE.md`, « Documentation du projet » ; `preparer-la-pr`, sections 4 et 6 ; index ; catalogue, section 2. « L'autre membre » devient « les autres membres » ; le cas d'une équipe de plus de deux membres est en section 8. Sans les outils du lot 5C, l'auteur compte les mots et repère les lignes lues lui-même : le contrôle au commit et les commandes de `welcome.py` (`removable`, `count`) arrivent au lot 5C, avec leur mention dans `CLAUDE.md` (« contrôle au commit »), le mode d'emploi et `preparer-la-pr` |
| `corriger-un-bug` élargi | description du skill (le tableau « Procédures » de `CLAUDE.md` le disait déjà) ; catalogue, section 6 |
| CI : panne réseau | `docs/outils.md`, « Limites connues de la CI », nouvelle ligne ; la relance automatique, remise à plus tard dans la source, n'est pas reprise (arriéré propre) ; catalogue, section 9 |
| Durée des tests (=) | déjà dans le kit (`docs/outils.md`, « Durée des tests », `force_login`) : rien à faire |
| Relecture (N) | rien à faire : `CLAUDE.md` garde « qui relit quoi » en repère |

Autres fichiers touchés : `README.md` du kit (date ; statut : mise à jour 4 faite,
son lot 4C absorbé, mise à jour 5 en cours) ; date du catalogue.

#### Décisions prises seul

L'utilisateur a autorisé ce lot à aller jusqu'au bout sans attendre ses réponses : chaque
question a été tranchée par l'option la plus prudente et la plus fidèle à la source.

| Question | Décision et résolution appliquée |
|---|---|
| Pièces d'un lot suivant citées par la source (commandes de `welcome.py`, contrôle au commit, relance d'office et contrôle du rapport par `turn_guard.py`, mesure des lectures) | jamais présentées comme livrées : la règle est écrite sans elles, et chaque mention manquante est nommée plus haut avec le lot qui l'apporte (5B ou 5C) |
| Message d'attente « lancé pendant ce tour ou le précédent » : le hook du kit ne connaît que le tour en cours | le guide garde « pendant ce tour » jusqu'au lot 5C, qui apporte le hook et la phrase ensemble (d'abord écrit comme la source, corrigé après la relecture) |
| Nombre minimal de skills dans le test (17 dans la source) | 6, les skills du tronc commun, pour qu'un projet qui retire des modules garde un test qui passe ; le reste du code est identique |
| Place du test des descriptions (dossier des hooks, module garde-fous) | même place que dans la source ; le mode d'emploi dit de le garder seul quand le module est retiré |
| Lignes de l'index absentes du tableau du kit | ligne `docs/plans-boost/` ajoutée (elle est dans la source), lignes de module marquées ; lignes propres au métier d'origine laissées de côté |
| Chiffre de la consigne « toujours lire » (12 à 30 conversations sur 75 dans la source) | rendu en « moins d'une conversation sur deux », sans mesure datée |
| Relance automatique de la CI après une panne réseau | non reprise : dans la source, case de son arriéré, pas une pratique faite |
| Retrait des lignes lues dans une équipe de plus de deux membres | règle de la source reprise telle quelle dans les modèles ; la limite est dite dans les hypothèses du `README.md` du kit et inscrite en section 8, à trancher d'abord dans le projet d'origine |
| `CLAUDE.md` du modèle : « si la réponse attend au moins une réponse », moins strict que le guide | laissé identique à la source, écart inscrit en section 8 |
| Ligne `docs/consommation-ia/` de l'index, plus pauvre que celle de la source (`tarifs.csv` jamais modifié, audits, `--summary`) | inchangée ici : l'écart existait avant ce lot, et l'audit des jetons est au lot 5B, qui la recompare |
| Statut du `README.md` du kit, resté à « 4B et 4C à écrire » | mis à jour : 4A et 4B faits, 4C absorbé, 5A fait, 5B à 5E à écrire |

#### Relecture indépendante

Un sous-agent (effort élevé, lecture seule) a relu tout le diff contre la source
au `08c8731`. Corrigés :

- un prénom de l'équipe d'origine dans la rubrique « Décisions prises seul » :
  remplacé par « l'utilisateur ». Le motif de recherche des noms ne trouvait pas les
  lettres accentuées (`[ée]` sans réglage de langue) : recherche refaite avec
  `(é|e)` ;
- le guide décrivait un contrôle que le hook du kit ne fait pas encore (message
  d'attente du tour précédent) : phrase ramenée au tour en cours jusqu'au lot 5C ;
- index : lignes de module marquées pour l'architecture et la conformité ; l'index
  cité dans le mode d'emploi parmi les fichiers communs à nettoyer ;
- statut du tronc commun : « à jour (lot 5A ; les lots 5B et 5C le complètent) » ;
- limite « deux membres » de la page d'accueil dite dans les hypothèses du
  `README.md` ; écart du `CLAUDE.md` sur le modèle de réponse inscrit en section 8 ;
- formulations : « l'auteur de la PR » dans `preparer-la-pr`, « voir l'index »,
  redite du mode d'emploi, ligne trop longue du catalogue, en-tête de l'index sans
  jargon ; section du tri corrigée dans l'entrée.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff, mypy strict, tests des hooks (dont le nouveau test, et son essai
qui échoue), repères recomptés, relecture indépendante.

### Lot 5B : PR empilées, conversations et jetons (25/11/2026)

État lu : le commit `08c8731` du projet d'origine, toujours le haut de sa pile au
moment d'écrire (après `git fetch`, sa PR #150), lu par `git show` et
`git diff 41e5cc5 08c8731`, sans changer de branche dans sa copie de travail. Écrit
sur `maj/lot-5b-pile-et-jetons`, posée sur le lot 5A (`f41ad9d`). Le code des scripts
est repris par report du diff de la source (fusion à trois versions : le kit, la
source au `41e5cc5`, la source au `08c8731`), puis généralisé (dates, prénoms,
numéros de PR de la source retirés ; noms propres au projet en repères). Comparé
ensuite fichier par fichier à la source : il n'en diffère que par ces noms, et par
les généralisations déjà faites aux lots précédents. Repères : 127 lignes dans
57 fichiers (123 dans 54 avant ce lot).

| Ligne de la section 12 | Ce qui a été fait |
|---|---|
| Autres branches de PR à récupérer | `branch_copies.py` (nouveau), `stack_status.py` (`--other-branches`, `--limit`, 5 par défaut), tests ; `docs/guide-git.md`, « Récupérer les branches mises à jour par un autre membre » et présentation du contrôle ; `completer-une-pr-empilee`, section 5 ; catalogue. L'affichage au démarrage par le hook arrive au lot 5C (`stack_guard.py`). Point « recomparer la #131 » du lot 4B : clos |
| `stack_check.py` allégé (R ; refus « archives absentes » et ses tests : R−) | `stack_check.py` ne garde que la lecture des PR et du dépôt, avec `safe_names`, `manual_line` et `fork_point` ; le refus et ses 11 fonctions de test (12 cas) retirés, `ARCHIVE_PATHS` aussi |
| Archive et comptage sur la branche de la PR publiée (R ; « un seul export par PR » et « archive sur le haut » : R−) | skill `archiver-les-conversations`, sections 1, 2 et 5 ; `preparer-la-pr`, section 6 ; `completer-une-pr-empilee`, sections 3 et 5 ; `docs/guide-git.md` (« Partir du haut de la pile ») ; `docs/outils.md`, « Branche d'archivage et moment » (contexte, cause, décision, écarté, conséquences, mesure) ; catalogue |
| Pilote de fusion (R ; « relancer le comptage ou l'export » en cas de conflit : R−) | `merge_archives.py` (nouveau, nom du pilote en repère : `projet-archives`), `usage_files.merge_usage`, `count_tokens.py`, tests ; bloc de `.gitattributes` (repère) ; skill, section 2 (réglage une fois par poste, contrôle avant écriture, trois causes de conflit) ; `docs/guide-git.md`, « Conflits » ; `completer-une-pr-empilee`, étape 4.3. La relance reste là où la source la garde : cas des mots masqués d'un seul côté (skill, section 2), et deux textes restés anciens, identiques à la source (skill, section 5, « Branches empilées » ; `travailler-en-mode-booste`, lot 5C), inscrits en section 8 |
| Export à nom stable, sans effacement (R ; effacement : R−) | `export_conversations.py`, tests ; skill, sections 2 et 3 |
| Masquage sous forme « nom de fichier » | `redaction.py`, test ; skill, section 3 |
| Faux positif connu (R ; valeurs : N) | skill, section 3 ; `valeurs-ignorees.txt` inchangé (en-tête seul) |
| Mesure des lectures | `measure_reads.py` (nouveau, 880 lignes : au-delà des 800 du découpage, laissé tel quel comme dans la source, qui a prévu le découpage), tests ; skill, section 5, et sa description (« ou pour mesurer les lectures de Claude », laissé par le lot 5A) |
| Méthode de l'audit | `docs/consommation-ia/modele-audit.md`, rubrique « Ce que Claude lit, et à quel moment » (structure seule ; mesures et conclusions de la source : N) ; ligne `docs/consommation-ia/` de l'index recomparée et alignée sur celle de la source (laissée par le lot 5A), avec en plus le modèle d'audit et « ce que Claude lit » |
| `completer-une-pr-empilee` | archive et jetons sur la PR complétée (deux commits), trois causes de conflit, rien à refaire en haut de la pile |
| Cases « Archivé — sur la PR #N », « Jetons — comptés sur la PR #N » | `preparer-la-pr`, section 6 (exemples avec un numéro fictif, `#42`), `completer-une-pr-empilee`, skill d'archivage, section 2 ; catalogue. Leur acceptation par le garde-fou des envois arrive au lot 5C (voir « Décisions prises seul ») |

Hors du tri, décidé pendant la mise à jour 5 (25/11/2026) : le réglage GitHub
« Automatically delete head branches ». Désactivé sur le dépôt du kit, il a fait
fusionner deux PR du kit dans leur base au lieu de `main` ; il est actif dans le
dépôt de la source (vérifié par `gh api`, `delete_branch_on_merge=true`), sans
être écrit dans son guide Git. Fait : `docs/guide-git.md`, « 8. Fusionner »
(étape 4, avec repère : activer le réglage) et « Après chaque fusion » ;
catalogue ; `README.md` du kit ; section 8 (« à écrire dans le guide Git de la
source »).

Autres fichiers touchés : `README.md` du kit (statut, lignes des modules
« conversations et jetons » et « PR empilées », modules liés, étape 11 de
l'installation, tableau et compte des repères) ; `.github/workflows/ci-skills.yml`
(Faker) ; `stack_status.py` (`# noqa: BLE001` de la source remis).

#### Décisions prises seul

L'utilisateur a autorisé ce lot à aller jusqu'au bout sans attendre ses réponses :
chaque question a été tranchée par l'option la plus prudente et la plus fidèle à la
source.

| Question | Décision et résolution appliquée |
|---|---|
| Les nouveaux tests de la source utilisent Faker (noms fictifs), fourni par l'environnement du backend ; ceux du kit tournent sans projet | Faker figé à la version de la source (`faker==40.43.0`) dans les deux commandes du skill (section 6) et dans `ci-skills.yml`, comme pytest et mypy (repère de version mis à jour). Écarté : remplacer Faker par un nom écrit en dur, qui aurait fait différer le code des tests de la source. Les scripts eux-mêmes restent en bibliothèque standard |
| Pièces du lot 5C que la source cite (liste des autres branches au démarrage et avertissement du pilote non réglé par `stack_guard.py` ; cases « Archivé — sur la PR #N » acceptées par `pr_followup.py` ; cases d'un bloc de code ignorées ; test qui lit les cases montrées par les skills ; preuve d'archive cherchée hors des commits de fusion) | jamais présentées comme livrées dans les documents : les règles sont écrites sans elles (la consigne « commit séparé après une fusion » est gardée, sans sa raison tirée du hook ; la rubrique « étape faite sur une autre PR » de « Suite de l'ouverture d'une PR » de `docs/outils.md` attend le lot 5C). Les cases « Archivé — sur la PR #N », demandées par ce lot, sont écrites dans les skills : le garde-fou du kit ne les accepte qu'à partir du lot 5C, les deux PR se fusionnent donc ensemble. Seuls trois commentaires du code, recopiés de la source (`branch_copies.py`, `stack_status.py`), citent déjà le hook de démarrage : vrais une fois le lot 5C fusionné |
| Numéro des cases d'exemple | `#42` plutôt que `#N` : le hook de la source exige un numéro, et le test du lot 5C lira ces exemples |
| Nom du pilote de fusion (préfixé du nom du projet d'origine dans la source) | `projet-archives`, avec repère, comme `projet-mots-a-masquer.txt` ; le même nom est à reprendre dans `stack_guard.py` au lot 5C |
| Transition de la source (PR plus anciennes que sa PR #140, qui a ajouté le pilote) | rendue en « branche plus ancienne que la PR qui a déclaré le pilote » (projet qui passe au pilote en cours de route) ; message de refus de `merge_archives.py` généralisé (« ajouté après le départ de cette branche », « Archiver sur une branche qui le déclare »), et l'assertion de son test (« #140 ») remplacée par ce texte. L'histoire propre à la source (PR laissées sous d'autres, cascade à part) n'est pas reprise |
| Noms propres dans le code et les tests | prénoms remplacés par « Camille » ou « un membre » ; titres de test « PR #140 : … » rendus en « PR #42 : … » ; graine Faker (140) gardée telle quelle ; `measure_reads.py` : dossier du second service de la source remplacé par un repère (`_backend`), document des points à valider au nom du kit, chemin d'exemple d'un poste rendu en `C:/Users/Prénom Nom/…` |
| `# noqa: BLE001` retiré au lot 4B de `stack_status.py`, présent dans la source | remis : ruff 0.17.0 avec la configuration du kit signale BLE001 sans lui (déjà vrai au `f41ad9d`). Les hooks ont la même alerte (5 lignes) : laissée au lot 5C, qui reprend les hooks |
| `ARCHIVE_PATHS`, gardé par la fusion à trois versions alors que la source l'a retiré | retiré, comme dans la source (plus aucun usage) |
| Textes de la source restés anciens (guide Git, « Remettre en une seule ligne » ; case d'exemple « refusée par stack_check.py » ; « relancer le comptage » du skill, section 5 ; « à l'ouverture de chaque PR » de `docs/outils.md` (« Dans le dépôt »), du skill (section 5), de `preparer-la-pr` (section 4) et de `modeles/CLAUDE.md` (« Documentation du projet », « Procédures ») ; « liste inchangée » du faux positif connu) | laissés identiques à la source ; inscrits en section 8. Le catalogue, propre au kit, dit « à chaque publication d'une PR » |
| Commande d'usage de `stack_status.py` (`uv run --project backend` dans la source) | préfixe du kit gardé (`--no-project --python 3.12`, module indépendant du backend), options nouvelles ajoutées |
| Réglage « Automatically delete head branches », actif dans la source mais absent de son guide Git | décrit dans `docs/guide-git.md` comme un réglage de la source, avec un repère (activer une fois, droits d'administration) ; ligne « à écrire dans le guide Git de la source » en section 8 |

#### Laissé au lot 5C

- `stack_guard.py` : liste des autres branches au démarrage (avec
  `OTHER_BRANCHES_HEADER` et `FULL_LIST_COMMAND` recopiés de `branch_copies.py`),
  avertissement du pilote de fusion non réglé (nom `projet-archives`) ; puis leur
  mention dans `completer-une-pr-empilee` (section 5), `docs/guide-git.md`
  (« Récupérer les branches mises à jour ») et le skill d'archivage (section 2).
- `pr_followup.py` : cases « Archivé — sur la PR #N » et « Jetons — comptés sur la
  PR #N », cases d'un bloc de code ignorées, preuve cherchée hors des commits de
  fusion ; rubrique correspondante de `docs/outils.md` (« Suite de l'ouverture d'une
  PR ») et phrase « un test du hook vérifie que chaque case montrée par un skill
  est acceptée » de `preparer-la-pr`.
- `# noqa: BLE001` des cinq hooks qui l'ont dans la source : sans eux, ruff
  signale cinq alertes dans `.claude/hooks/` (déjà le cas au `f41ad9d`).
- `travailler-en-mode-booste` : « relancer le comptage ou l'export » en cas de
  conflit, resté ancien dans la source (section 8).
- Trois commentaires recopiés de la source (`branch_copies.py`, `stack_status.py`)
  qui citent le hook de démarrage : vrais une fois le lot 5C fusionné.

#### Relecture indépendante

Un sous-agent (effort élevé, lecture seule) a relu tout le diff contre la source
au `08c8731`, dont le code des 22 fichiers Python comparé sans commentaires : il ne
diffère que par les noms généralisés, aucun test n'est retiré ni affaibli.
Corrigés :

- le nom du projet d'origine, resté dans une ligne de cette entrée ;
- une décision citée par un code interne à la conversation d'orchestration,
  jamais défini dans le kit : décrite en toutes lettres, hors du tableau du tri ;
- phrase inexacte sur « relancer le comptage ou l'export » : les deux textes
  restés anciens dans la source sont nommés, et inscrits en section 8 avec les
  autres textes anciens (« à l'ouverture de chaque PR », faux positif « liste
  inchangée ») ;
- `completer-une-pr-empilee` laissait croire à une alerte automatique des autres
  membres : « ils peuvent aussi le vérifier eux-mêmes » ; le guide Git dit de
  lancer la liste après un `git fetch` ;
- Faker ajouté à `docs/outils.md` (intégration continue, tableau des outils) ;
- catalogue : comptage « à chaque publication d'une PR », comme l'archive ;
- index : « coût par PR » remis ;
- message de refus de `merge_archives.py` moins affirmatif (« branche sans doute
  partie avant son ajout ») ;
- commentaires recopiés de la source qui citent déjà le hook de démarrage : dits
  dans « Décisions prises seul » et « Laissé au lot 5C » ;
- formulations et mise en forme (guide Git, skill d'archivage, docstrings des
  tests, modèle d'audit, « posée sur le lot 5A »).

Gardé tel quel : les alertes ruff BLE001 des hooks (lot 5C, qui reprend les hooks ;
déjà présentes avant ce lot), dites dans la description de la PR.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff et mypy strict sur les scripts, tests des scripts du skill et des
hooks, repères recomptés, comparaison du code avec la source, relecture
indépendante.

### Lot 5C : garde-fous de Claude Code et mode boosté (25/11/2026)

État lu : le commit `08c8731` du projet d'origine, toujours le haut de sa pile au
moment d'écrire (après `git fetch`, sa PR #150), lu par `git show` et
`git diff 41e5cc5 08c8731`, sans changer de branche dans sa copie de travail. Écrit
sur `maj/lot-5c-garde-fous-boost`, posée sur le lot 5B (`0530dff`) ; **se fusionne
avec la PR du lot 5B** (cases « Archivé — sur la PR #N » écrites par le 5B,
acceptées par le garde-fou de ce lot). Le code des hooks est repris par report du
diff de la source (fusion à trois versions : le kit, la source au `41e5cc5`, la
source au `08c8731` ; quatre conflits, tous dans des commentaires), puis
généralisé. Comparé ensuite à la source sans commentaires ni docstrings (arbre
syntaxique) : il n'en diffère que par les noms (dossiers d'état, variables,
pilote, prénoms et comptes des tests, adresse du dépôt, dossiers surveillés) et
par le minimum de six skills du test des descriptions (lot 5A). Repères :
132 lignes dans 60 fichiers (127 dans 57 avant ce lot).

| Ligne de la section 12 | Ce qui a été fait |
|---|---|
| Nouveautés de la page d'accueil au démarrage | `welcome.py` (nouveau : `check`, `count`, `read`, `removable` ; dossier d'état `projet-bienvenue`, repère), appelé par `stack_guard.py` (`add_welcome_digest`) ; bloc local de `.pre-commit-config.yaml` (contrôle au commit) ; `test_welcome.py` ; `CLAUDE.md` (« Façon de travailler », nouveautés de l'équipe ; « Documentation du projet », « (contrôle au commit) ») ; `accueillir-un-membre` ; `docs/outils.md`, « Nouveautés de bienvenue.md au démarrage » ; mode d'emploi de `docs/bienvenue.md` (`removable`, `count`, contrôle au commit, lecture au démarrage) ; `preparer-la-pr`, section 4 ; ligne de l'index ; catalogue. « L'autre membre » devient « les autres membres », jusque dans le message du hook et son test. Le contrôle au commit sert sans le module : `welcome.py` n'importe que `hook_support.py` (`README.md`, `docs/outils.md`, commentaire du bloc) |
| Dossier du projet au démarrage | `project_guard.py` (nouveau), son entrée `SessionStart` (20 s), `test_project_guard.py`, aides communes de `guard_helpers.py` ; `docs/outils.md`, « Dossier du projet au démarrage » ; `CLAUDE.md` (« Structure du dépôt ») ; catalogue |
| Rappel du skill attendu (dossiers surveillés : repère) | `skill_reminder.py` (nouveau ; `CODE_FOLDERS` réduit à `backend`, repère, comme `_backend` de `measure_reads.py` au lot 5B), ses deux entrées `PostToolUse` (15 s), `test_skill_reminder.py` ; `docs/outils.md`, « Rappel du skill attendu » (repère) ; `README.md` (lié au module backend) ; catalogue |
| Rapport d'une session lancée, attente du tour précédent | `turn_guard.py` et `test_turn_guard.py`, `test_turn_guard_report.py` (nouveau) ; `docs/outils.md`, « Contrôles de fin de tour » ; `docs/guide-prompting.md` : message d'attente « pendant ce tour ou le précédent », et relance d'office et contrôle par `turn_guard.py` dans « Erreurs de Claude constatées » (laissés par le lot 5A) ; `travailler-en-mode-booste`, section 8 ; catalogue |
| Suite de l'ouverture d'une PR jugée sur le commit envoyé | `pr_followup.py` (commit envoyé, `--first-parent --no-merges`, ligne de la page d'accueil cherchée depuis la base, cases visibles seulement, `DONE_ELSEWHERE`), `pr_followup_guard.py`, `push_guard.py`, `push_guard_commands.py` (`REMOTE`, `sources`), `hook_support.py`, tests ; `docs/outils.md`, « Suite de l'ouverture d'une PR » (rubrique « étape faite sur une autre PR », laissée par le lot 5B) et « Branche d'archivage et moment » (conséquence `--first-parent`) ; `preparer-la-pr`, section 6 (« un test du hook lit ces deux exemples », « le hook ne les y lit pas », un test vérifie chaque case montrée, cases « Archivé — sur la PR #N » acceptées) ; skill d'archivage, section 2 (« le hook ne compte pas une archive écrite dans le commit de fusion ») ; catalogue |
| Rapport de démarrage borné, pilote non réglé, délai 100 s | `stack_guard.py` (`--other-branches`, `OTHER_BRANCHES_HEADER` et `FULL_LIST_COMMAND` recopiés de `branch_copies.py`, rapport borné par lignes entières, avertissement du pilote `projet-archives` avec repère, résumé de bienvenue.md), `test_stack_guard.py` ; délai à 100 s ; `docs/outils.md`, « Vérification de la version au démarrage » ; mentions du hook remises (laissées par le lot 5B) : `completer-une-pr-empilee`, section 5 ; `docs/guide-git.md`, « Récupérer les branches mises à jour par un autre membre » et « plusieurs hauts » ; skill d'archivage, section 2 (poste sans pilote) |
| `settings.json` | bloc `hooks` identique à celui de la source (vérifié par script) ; JSON valide |
| Détail du mode boosté et de l'avancée express (R−) | retiré de `modeles/CLAUDE.md`, qui renvoie aux skills, comme la source |
| Ajouts de `travailler-en-mode-booste` | libérer la dernière branche réservée (`git switch --detach`, section 4) ; série complète des tests une seule fois, hash dans le rapport ; tests pas relancés si la branche n'a pas changé ; relance d'office et contrôle automatique du rapport (section 8). Remote Control au premier tour : déjà fait au lot 5A |
| Plans du mode boosté de la source (N) | rien à faire |

Autres fichiers touchés : `README.md` du kit (statut ; lignes des modules
« garde-fous » et « mode boosté » ; dépendances : résumé de bienvenue.md lié à
`stack_guard.py`, contrôle au commit sans le module, `skill_reminder.py` lié au
backend ; étape 2 ; tableau et compte des repères ; noms génériques) ;
`docs/outils.md`, liste des hooks de « Environnement » ; `conversation_guard.py`
(`# noqa: BLE001` remis) ; catalogue, section 1 et page d'accueil ; section 8.

#### Décisions prises seul

L'utilisateur a autorisé ce lot à aller jusqu'au bout sans attendre ses réponses :
chaque question a été tranchée par l'option la plus prudente et la plus fidèle à la
source.

| Question | Décision et résolution appliquée |
|---|---|
| `# noqa: BLE001` retirés des hooks au lot 4B, présents dans la source ; ruff 0.17.0 signale cinq alertes sans eux | remis sur les cinq lignes (`conversation_guard.py`, `pr_followup_guard.py`, `push_guard.py`, `stack_guard.py`, `turn_guard.py`), comme dans la source, avec leur commentaire de justification déjà présent ; les nouveaux hooks les ont d'origine. `ruff check` passe sans alerte |
| Second dossier surveillé par le rappel du skill attendu (second service, propre à la source) | `CODE_FOLDERS = {"backend"}`, avec repère, comme `measure_reads.py` au lot 5B ; dans les tests, les trois chemins de ce second dossier deviennent des chemins équivalents sous `backend/` (même nombre de cas, même skill attendu) ; le repère dit d'adapter aussi les chemins du test |
| Message « Aucune nouveauté de l'autre membre » | « des autres membres », dans le hook et l'assertion du test (tri de la section 12) ; la limite à deux membres du retrait reste écrite (section 8, lot 5A ; `docs/outils.md`, limites) |
| Prénoms et comptes des tests de la source | prénoms « Camille » et « Dominique », comptes `camille` et `dominique`, comme au lot 5B ; adresse du dépôt `organisation/projet` ; branches d'exemple `boost/chaine/…` (le nom de la chaîne de la source est un mot du métier). Numéros de PR des données de test gardés tels quels (`#143`, `#112`…), simples nombres |
| Commentaires qui citent des dates, des PR ou des prénoms de la source | retirés ou rendus en « projet d'origine », « revue de sécurité », « relecture structurelle » ; mesures gardées, sans date ; le fichier d'audit de la source cité par `skill_reminder.py` devient le modèle d'audit du kit (méthode) |
| Mise en forme après les noms (des lignes des tests dépassent 88 caractères) | `ruff format`, qui les écrit sur plusieurs lignes (`AUTHORS` et un état de `test_welcome.py`, une liste de `test_stack_guard.py`) : seules différences de forme avec la source |
| Contrôle au commit sans le module « garde-fous » (tri : « peut servir sans le module ») | garder `welcome.py` et `hook_support.py`, ou retirer le bloc de `.pre-commit-config.yaml` : écrit dans `README.md` (étape 2 et dépendances), `docs/outils.md` et le commentaire du bloc. Écarté : déplacer `welcome.py` hors de `.claude/hooks/`, qui ferait différer le code de la source |
| Mentions du hook de démarrage dans les skills et les documents (laissées par le lot 5B) | remises avec le nom du module (« avec le module garde-fous ») ; sans lui, la commande à lancer soi-même reste écrite |
| `CLAUDE.md` du modèle : détail du mode boosté (R−) | remplacé par le texte court de la source, généralisé ; la mention du module et « à l'essai » gardées |
| Statut du module « mode boosté » dans `README.md` (« nouveau (lot 3D) ») | « à jour (lot 5C), à l'essai » |
| Incohérence de la source sur « Où le hook est lu » | texte gardé identique à la source ; inscrit en section 8 |
| « Relancer le comptage ou l'export » de `travailler-en-mode-booste` (laissé par le lot 5B) | inchangé, identique à la source ; déjà en section 8 (lot 5B) |
| Titre de la puce « Rapport par message » du skill du mode boosté (lot 4B), alors que le message de `turn_guard.py`, identique à la source, renvoie à « Rapport par SendMessage » | titre de la source remis dans le skill et dans le renvoi du guide-prompting |
| Trois commentaires de `branch_copies.py` et `stack_status.py` qui citaient déjà le hook de démarrage (laissés par le lot 5B) | rien à changer : vrais avec ce lot |
| Risque des hooks dans `docs/securite.md` : la source n'énumère que cinq hooks | les sept hooks lancés par `uv run --no-project` nommés ; écart inscrit en section 8 |

#### Laissé au lot 5D

- `lancer-la-demo` : sa description au format « À suivre quand… » (le test
  `test_skill_descriptions.py` la vérifiera), déjà noté par le lot 5A.
- `skill_reminder.py` et `measure_reads.py` surveillent `backend/` : si le lot 5D
  ajoute au kit un second service (pont), l'ajouter aux deux repères.

#### Relecture indépendante

Un sous-agent (effort élevé, lecture seule) a relu tout le diff contre la source
au `08c8731` : code des hooks, tests, `settings.json` et `.pre-commit-config.yaml`
comparés fichier par fichier (seuls les noms annoncés diffèrent, aucun test retiré
ni affaibli), tests relancés (957 réussis), repères recomptés (concordent).
Seize remarques, six à corriger et dix suggestions. Corrigés :

- un numéro de PR de la source resté dans un commentaire de `pr_followup.py`,
  coupé par un retour à la ligne (la recherche `PR #\d+` ne le trouvait pas) ;
- titre « Rapport par SendMessage » (ci-dessus, « Décisions prises seul ») ;
- `welcome.py removable` présenté comme marchant seul : il ne rend que les
  lectures notées au démarrage ; sans les modules, l'auteur repère lui-même les
  lignes lues (`preparer-la-pr`, mode d'emploi de `docs/bienvenue.md`) ;
- limite non dite : aucun résumé quand aucune PR n'est ouverte (`docs/outils.md`,
  section 8) ;
- catalogue : c'est Claude qui note la lecture, pas le hook ;
- `README.md`, retrait du module « garde-fous » : ce qui se retire et ce qui se
  garde, en deux phrases ; retrait de `skill_reminder.py` sans backend complété
  (section de `docs/outils.md`, mention de `CLAUDE.md`) ; contrôle au commit
  décrit en entier ;
- `docs/outils.md` : mention « le hook de démarrage signale un poste où il
  manque » remise dans « Branche d'archivage et moment » ; nouveautés ajoutées
  seulement quand la vérification a pu se faire ; plus de renvoi à l'inventaire
  du kit depuis un modèle ; « deux des trois arrêts sont refusés » au lieu d'une
  formule qui semblait contredire « trois sur trois » (aussi dans le guide) ;
- `docs/securite.md` : les sept hooks lancés par `uv run --no-project` ;
- formulations : guide Git (« sans ce module »), `README.md` du modèle
  (contrôle de `docs/bienvenue.md` au commit), repère et ligne du tableau de
  `skill_reminder.py` (chemins du test) ; cette entrée (différences de forme,
  second service non nommé, points du lot 5B clos).

Gardé tel quel : « 11 fois sur 16 » du contexte du rappel du skill attendu,
identique à la source ; la relecture le juge ambigu (ouvertures ou oublis), mais
son sens exact n'est pas vérifiable sans la mesure de la source.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff et mypy strict sur les hooks, tests des hooks et des scripts du
skill, `settings.json` valide et identique à la source (bloc `hooks`), contrôle
au commit de `docs/bienvenue.md` sur le modèle, repères recomptés, comparaison du
code avec la source, relecture indépendante.

### Lot 5D : backend, pont, données personnelles (26/11/2026)

État lu : le commit `08c8731` du projet d'origine, toujours le haut de sa pile au
moment d'écrire (après `git fetch`, sa PR #150), lu par `git show` et
`git diff 41e5cc5 08c8731`, sans changer de branche dans sa copie de travail.
Écrit sur `maj/lot-5d-backend-pont-donnees`, posée sur le lot 5C (`aaefffb`).
Reprend l'ancien lot 4C (section 11) pour le backend, le pont, les données
personnelles et la reprise ; l'interface et la veille vont au lot 5E. Le kit ne
fournit pas le code d'application de la source (réglages, API, erreurs,
services) : ses décisions de mise en œuvre entrent dans `docs/architecture.md`
comme décisions du projet d'origine, à reprendre quand le projet construit la
même chose. Repères : 141 lignes dans 61 fichiers (132 dans 60 avant ce lot).

| Ligne de la section 12 | Ce qui a été fait |
|---|---|
| Une base de test par dossier ; base créée et supprimée par le compte propriétaire | `backend/tests/database_names.py` et `test_database_names.py` (nouveaux, repris de la source : la variable du nom de la base devient `APP_DB_NAME`, et le nom de base des tests « projet ») ; nom appliqué aux deux comptes dans `tests/conftest.py` ; `docs/outils.md`, « Une base de test par dossier » ; catalogue (tests, leçons). Base créée et supprimée par le propriétaire : déjà dans le kit (lot 2) |
| Données Faker identiques sur le poste et en CI ; recherche sur données Faker | fixture `same_fake_data_everywhere` et `_rand_seconds_as_on_linux` dans `tests/conftest.py`, test `test_a_seed_gives_the_same_fake_dates_as_in_the_ci` dans `test_fake_tenant.py` (code identique à la source, docstrings sans date) ; rubrique « Recherche ou filtre sur des données Faker » de `ecrire-des-tests` ; catalogue (tests, leçons). Entrée du journal de la source : non reprise (histoire propre), sa leçon est dans le catalogue |
| Jamais de date ni d'heure calculée dans les paramètres d'un test (à recomparer) | retrouvée dans le journal des problèmes de la source (19/11, « Règle : … »), pas dans son skill : leçon du catalogue (section 11) ; écart inscrit en section 8 |
| Aucune saisie ne produit d'erreur 500 | `docs/architecture.md`, « Saisies refusées sans erreur 500 » (400 champ par champ, « null » d'un texte, pagination commune bornée, caractère nul) ; catalogue (règles générales) |
| Délai par type d'appel extérieur | `docs/architecture.md`, « Appels à un service extérieur » ; catalogue (lien entre deux services) |
| Parent lu sous verrou ; `FOR NO KEY UPDATE` ; ordre fixe des verrous | `docs/architecture.md`, « Écritures simultanées : verrous et contrôles communs » ; catalogue (section 8) |
| Contrôles communs avant une écriture | même section de `docs/architecture.md` ; catalogue (section 8) |
| Réponse à choix, totaux calculés, champ en trop, une seule fonction de règles | `docs/architecture.md`, « Réponses à choix et calculs » ; catalogue (section 8) |
| Lecture inscrite au journal dans la transaction ; refus qui nomme le champ ; aucune réponse au journal | `docs/architecture.md`, « Journal d'audit : lectures et refus » (module données personnelles) et « Réponses à choix et calculs » ; catalogue (journal d'audit) |
| Jeu de données fictif : refus de toute base non locale | `docs/architecture.md`, « Données fictives de démonstration » ; case de l'étape 1 de `docs/listes-de-controle.md` ; skill `lancer-la-demo` ; catalogue (section 9) |
| Revue de sécurité complète avant le MVP (méthode) | `docs/securite.md`, « Revue de sécurité de tout le code (avant le MVP) » ; section du même nom dans `docs/listes-de-controle.md` (trois cases et un repère pour les corrections) ; catalogue (section 10). Constats de la source : N |
| Connexion : compteurs en base, limites, changement de mot de passe limité et tracé | catalogue (« Connexion et API ») ; case de l'étape 1 de `docs/listes-de-controle.md` |
| Neuf pratiques du lot 4C en cases non cochées (8) | rien : déjà en section 8 |
| Schéma exact de l'API (deux points à recomparer) | les deux retrouvés : « aucun schéma ne sert à la fois à une saisie et à une réponse » dans l'architecture de la source, « schéma produit une seule fois » dans son `tests/test_openapi.py` (`functools.cache`). Ligne « Schéma exact » de `docs/architecture.md`, « Schéma OpenAPI » ; repère de `export_openapi.py` complété (quatre écarts) ; `tests/test_openapi.py` produit le schéma une seule fois, comme la source ; catalogue (tests) |
| Contrat entre deux services par exemples JSON, jamais sauté | `docs/architecture.md`, « Appels à un service extérieur » ; catalogue (« jamais sautés ») |
| Donnée envoyée au service distant contrôlée deux fois | ligne « Données envoyées à un service extérieur » des mesures de `docs/securite.md` ; catalogue |
| Refus tracés sans le texte, limités par utilisateur | `docs/architecture.md`, « Journal d'audit : lectures et refus » ; catalogue |
| Consultation d'une fiche tracée, une liste n'en est pas une | même section ; catalogue (journal d'audit) |
| Texte placé dans une adresse | risque « Texte cherché placé dans l'adresse » de `docs/securite.md` (renvoi à la case « avant le pilote » déjà présente) ; catalogue (règles générales) |
| Skill de lancement de la démo, en squelette | `lancer-la-demo` (nouveau, description « À suivre quand… ») ; ligne du tableau « Procédures » de `modeles/CLAUDE.md` ; ligne « Pont backend et interface » et tableau des repères de `README.md` ; catalogue (section 9, leçons) |
| Points à valider : tableau « en attendant » | forme comparée : mode d'emploi et colonnes identiques à la source ; ajouté la phrase de la source sur les constats tirés de `legacy/` (marquée module « reprise ») |
| Reprise : défauts datés, avec fichier, fonction et case ; constat erroné corrigé et daté | rubrique « Reprise d'un logiciel existant » de `modeles/CLAUDE.md` ; catalogue (section 5) |
| Décisions de produit, transposition des écrans, contenu des points à valider (N) | rien |
| Cases de l'arriéré interne (N) | rien |

Points laissés par le lot 5C : description de `lancer-la-demo` au format « À
suivre quand… » (faite, vérifiée par `test_skill_descriptions.py`) ; second
service : aucun dossier de code serveur ajouté au kit (les appels à un service
extérieur sont décrits, sans code), donc rien à changer pour un second service
dans `CODE_FOLDERS` de `skill_reminder.py`, `_backend` de `measure_reads.py` ni
la section « Rappel du skill attendu » de `docs/outils.md` ; changements de
`docs/securite.md` de la source : la donnée envoyée contrôlée deux fois est
reprise ici, le risque des onglets va au lot 5E.

#### Décisions prises seul

L'utilisateur a autorisé ce lot à aller jusqu'au bout sans attendre ses réponses :
chaque question a été tranchée par l'option la plus prudente et la plus fidèle à la
source.

| Question | Décision et résolution appliquée |
|---|---|
| Reprendre le code de la source qui porte les pratiques (`config/openapi.py`, `config/pagination.py`, `config/errors.py`, services) ? | non : il dépend de l'API, des erreurs et des réglages que le projet écrit lui-même (« Ce que le projet crée lui-même », `README.md`), et le lot 2 avait décidé de décrire les corrections du schéma par un repère. Les pratiques entrent dans `docs/architecture.md` et le catalogue ; seul le code de test générique est repris (noms de base, données Faker, schéma produit une fois) |
| Forme des décisions de la source dans `docs/architecture.md` | six sections « décisions du projet d'origine », titrées comme les autres (`JJ/MM/AAAA, <étape>`), sans repère `<à adapter>` : elles se gardent ou se retirent en bloc, ce que dit le paragraphe d'introduction |
| Règle sur les dates des tests, absente du skill de la source | leçon du catalogue, comme le journal de la source ; pas dans le skill du kit ; section 8 |
| `lancer-la-demo` : noms propres à la source (commande des données, maquette, clé du second service, conteneurs, ports) | commande, adresses, services, ports et requête de comptage en repères ; la section sur la clé du second service devient « Variable ou secret manquant » ; la maquette disparaît du tableau des adresses ; mémoire mesurée gardée comme constat du projet d'origine dans un repère (décision 3 de la section 11) ; commande de la pile écrite comme dans les autres skills du kit (`uv run --no-project`), avec le module « PR empilées » |
| Module de `lancer-la-demo` | ligne « Pont backend et interface » de `README.md` : le skill lance les deux ensemble (décision 3 : « pour les modules backend et interface ») ; le tableau « Procédures » nomme les deux modules |
| Second service (point du lot 5C) | aucun ajouté : rien à changer pour lui dans `CODE_FOLDERS`, `_backend` ni la section « Rappel du skill attendu » de `docs/outils.md` |
| Points à valider : « forme à comparer » | forme identique à la source ; seule la phrase sur les constats tirés de `legacy/` manquait, ajoutée avec la mention du module |
| Reprise : document d'inventaire modèle à créer ? | non : celui de la source est propre à son métier ; la règle des défauts datés va dans la rubrique de `CLAUDE.md` qui décrit déjà l'inventaire |
| Pratiques de connexion | catalogue et case de l'étape 1, pas de ligne de mesure dans `docs/securite.md` : le kit ne fournit pas le code de connexion, et la première ligne du tableau des mesures laisse déjà le projet décrire la sienne |
| `modeliser-les-donnees` et `docs/conformite.md` | inchangés : leur corps n'a pas changé dans la source depuis `41e5cc5` ; les verrous et les réponses à choix sont dans l'architecture de la source, pas dans son skill |
| Section « Prouver que les tests détectent une erreur » du kit, absente de la source | laissée ; inscrite en section 8 pour une décision humaine |
| Entrées du journal des problèmes de la source (Faker, bases de test, dates, démo) | non reprises (histoire propre, section 12) ; leurs leçons vont au catalogue (section 11) |
| Commentaires de la source qui citent des dates, des documents ou des prénoms | remplacés par « dans le projet d'origine » (`database_names.py`, fixture Faker, `_schema_text`) ; le code ne change pas |

#### Relecture indépendante

Un sous-agent (effort élevé, lecture seule) a relu tout le diff contre la source
au `08c8731` : code des tests comparé fichier par fichier (seuls les noms et les
commentaires diffèrent, aucun test retiré ni affaibli), valeurs vérifiées une à
une (borne de l'`offset`, caractère nul, seuil et 429 des refus, hôtes locaux,
`FOR NO KEY UPDATE`, délais, contrat, limites de connexion), renvois et repères
contrôlés. Douze remarques, six à corriger et six suggestions, toutes traitées :

- un mot du métier d'origine (le préfixe de la variable de la source) écrit dans
  cette entrée : retiré ;
- renvoi à une note de passage hors du dépôt : retiré ;
- repère de `export_openapi.py` : l'API refuse `null`, pas le texte vide ;
- contrôles communs : c'est l'enregistrement pas encore créé qui fait passer une
  saisie sans version ; un enregistrement archivé est refusé par 400, la version
  par 409 (aussi dans le catalogue) ;
- origine des décisions « Saisies refusées sans erreur 500 » : l'API et plusieurs
  revues, pas seulement la revue complète ;
- `npm audit` retiré de la méthode de la revue complète (la source n'a lancé que
  `pip-audit`) ; « avant le MVP » vient du tri de la section 12, dit tel quel ;
- raison de l'ordre des verrous remplacée par celle de la source (le parent lu ne
  change pas avant l'écriture) ;
- « `docs/outils.md` inchangé » précisé (section du rappel du skill attendu) ;
  catalogue : fixture et test cités chacun dans son fichier ; `ecrire-des-tests` :
  « l'email compris, car la recherche porte aussi sur lui » ;
- repère « Démarrer l'application » de `modeles/README.md` : la procédure pour une
  base créée avant le compte à droits limités, que cite `lancer-la-demo`.

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, ruff et mypy strict, tests des hooks (dont les descriptions des
skills), code de test du backend essayé hors projet avec contre-épreuve, repères
recomptés, relecture indépendante. Les tests du backend du kit ne tournent pas
dans le kit (pas de projet Django) : essayés dans un dossier jeté pour ce qui
n'exige pas Django.

Laissé au lot 5E : le risque « plusieurs onglets » de `docs/securite.md` ;
`npm audit` dans la case « Sécurité » du MVP stress-testé (la source l'a, le kit
non) ; statut de l'en-tête du catalogue, resté au 17/11/2026.

### Lot 5E : interface et veille (26/11/2026)

État lu : le commit `08c8731` du projet d'origine, toujours le haut de sa pile au
moment d'écrire (après `git fetch`, sa PR #150), lu par `git show` et
`git diff 41e5cc5 08c8731`, sans changer de branche dans sa copie de travail.
Écrit sur `maj/lot-5e-interface-veille`, posée sur le lot 5D (`89b9827`). Dernier
lot de la mise à jour 5 : reprend l'ancien lot 4C pour l'interface et la veille.
Comme au lot 5D pour le backend, le kit ne fournit pas le code d'écran de la
source (appel commun à l'API, hook de chargement, en-tête de page, fenêtre, cadre
de champ, retours des formulaires, confirmation de départ, mise en forme) : ses
décisions entrent dans `docs/architecture.md` comme décisions du projet
d'origine, et ses règles dans les skills. Seuls les fichiers que le kit porte déjà
sont repris en code : `e2e/fakeApi.ts` et `e2e/screens.ts`. Repères : 141 lignes
dans 61 fichiers, inchangés (les blocs `<à adapter>` des deux fichiers `e2e/` sont
complétés, pas multipliés).

| Ligne de la section 12 | Ce qui a été fait |
|---|---|
| Un seul cas de refus de session ; liste fermée des erreurs, `switch` exhaustif | `ecrire-du-typescript`, section 3 : le kit disait encore « l'écran le reconnaît avant son `switch` » (forme d'avant la source) ; remplacé par le cas unique `{ kind: "session" }` que le `switch` doit traiter, liste fermée des erreurs, détail réservé aux appels qui font la session. `docs/architecture.md`, « Client de l'API et session » ; case « avant le premier écran qui appelle l'API » de `docs/listes-de-controle.md` ; catalogue (section 5) |
| Chargement par un hook commun | `ecrire-du-typescript`, section 3 (comportements du hook, état par élément, nouvel essai en un seul état) ; `docs/architecture.md`, « Chargement des écrans » ; case « au deuxième écran qui charge des données » ; catalogue (section 5) |
| Une seule `Page` ; focus du h1 ; titre de l'onglet sans nom, masqué pendant la reconnexion ; `ui/` n'importe ni le cadre ni les modules | `ecrire-du-typescript`, sections 3, 5 et 7 ; `docs/architecture.md`, « Pages et rangement du code de l'interface » ; catalogue (sections 5 et 7) |
| Fenêtre commune ; `<select>` natif | `concevoir-un-ecran`, section 4 ; `docs/architecture.md`, « Fenêtres, formulaires et actions » (fenêtre, fenêtres effacées sous la reconnexion, liste native) ; tableau de `docs/outils.md` : Base UI, shadcn/ui (« à évaluer » devient l'évaluation de la source), Radix et React Aria ; catalogue (section 5) |
| Formulaires : cadre de champ, messages sous les champs, focus, saisie jamais vidée, une seule zone `role="status"` | `concevoir-un-ecran`, sections 6 et 7 ; `ecrire-du-typescript`, section 6 ; même section de l'architecture ; catalogue (section 5) |
| Confirmation avant de quitter une saisie ; rien dans le navigateur | `concevoir-un-ecran`, section 7 ; `ecrire-du-typescript`, section 5 ; même section de l'architecture |
| Saisie par des fonctions pures ; montant réaffiché, refusé plutôt que deviné ; date incomplète refusée ; mise en forme sans conversion | `ecrire-du-typescript`, sections 4 et 6 ; `concevoir-un-ecran`, section 6 ; même section de l'architecture ; catalogue (section 5) |
| Actions : version affichée envoyée ; lecture dépassée ignorée ; conflit : saisie gardée, champs changés des deux côtés signalés | `ecrire-du-typescript`, section 3 ; `concevoir-un-ecran`, section 7 ; même section de l'architecture ; catalogue (section 5). Point « recomparer la #128 » du lot 4B : clos |
| Recherche dans l'état de l'écran ; identifiant vérifié avant l'appel ; longueur lue dans le schéma ; avertissement avant la fin de la session ; `aria-busy` | `ecrire-du-typescript`, section 3 ; `docs/architecture.md`, « Chargement des écrans » et « Client de l'API et session » ; catalogue (section 5) |
| Adresses de l'API construites par chaque module ; dépendances permises entre dossiers (à recomparer) | retrouvées dans la source : adresses des pages dans `<module>/paths.ts` et règles d'import dans son skill `ecrire-du-typescript` (« Rangement et nommage ») et son architecture (décisions de son premier écran de liste) ; adresses de l'API construites par l'appel commun depuis le gabarit généré (sa section « Client de l'API »). Aucune règle de lint de la source ne vérifie les imports. Repris : `ecrire-du-typescript`, section 7 ; « Pages et rangement » et « Client de l'API et session » de l'architecture ; catalogue (section 5) |
| « Réduire les animations » arrête tout, fondus compris | `concevoir-un-ecran`, section 6 ; la question du même nom quitte « À trancher par l'équipe » ; catalogue (section 5) |
| Fausse API typée, pannes programmées, réponses retenues ; aides communes | `e2e/fakeApi.ts` : personne attendue (401), mot de passe provisoire (403 hors des adresses permises), connexion depuis un navigateur déjà connecté (409), pannes programmées par appel (`failures`, `fail` : 401 pendant qu'on reste connecté, puis 500), réponses retenues (`held`, `hold`, `release`, et `HELD_IN_BRANCH` avec `waitIfHeld` pour une réponse figée à l'arrivée de la demande) ; `e2e/screens.ts` : `fillLogin`, `expiredDialog`, `changeProvisionalPassword`, `recordSection`, `fieldValue` ; `verifier-dans-l-application`, sections 2 et 3 ; `ecrire-du-typescript`, section 8 ; catalogue (section 6) |
| Horloge simulée ; échec qui ne se reproduit pas seul | `verifier-dans-l-application`, sections 3 et 4 ; catalogue (section 6, et une leçon en section 11) |
| Veille : transcription hors ligne, PyAV, Pillow 13.0.0 ou plus, `lecteur-web` | `revue-des-ressources`, sections 1 et 4 (variables `HF_HUB_*`, `python -E -P`, PyAV et Pillow, renvoi à l'avancée express, sous-agents `lecteur-web`) ; faster-whisper, PyAV et Pillow dans le tableau de `docs/outils.md` ; risque de Pillow parmi les risques des postes de `docs/securite.md` ; catalogue (section 9) |
| Choix visuels propres au produit (N) | rien : la question des styles à la mode reste « à trancher » dans `concevoir-un-ecran` |

Points laissés par le lot 5D :

- risque « plusieurs onglets » : ajouté aux risques connus de `docs/securite.md`,
  généralisé, avec l'en-tête de la personne attendue de la PR #128 de la source ;
  les trois autres risques de l'interface de la source (page d'une session
  expirée, mot de passe dans l'attribut `value`, page dans le cadre d'un autre
  site) l'accompagnent ;
- `npm audit` : ajouté à la case « Sécurité » du MVP stress-testé, marqué module
  interface ;
- en-tête du catalogue : statut au 25/11/2026 (commit `08c8731` ; PR de la source
  fusionnées jusqu'à la #65, celles des mises à jour 4 et 5 encore ouvertes, sauf
  la #118, fusionnée, et la #113, fermée sans fusion : `gh pr list` et
  `gh pr view`, 26/11/2026) ; « Mise à jour en trois lots » remplacé par les
  mises à jour, renvoi aux sections 10 et 12 ;
- paragraphe d'introduction des décisions dans `modeles/docs/architecture.md` :
  complété des quatre sections d'interface.

#### Décisions prises seul

L'utilisateur a autorisé ce lot à aller jusqu'au bout sans attendre ses réponses :
chaque question a été tranchée par l'option la plus prudente et la plus fidèle à la
source.

| Question | Décision et résolution appliquée |
|---|---|
| Reprendre le code d'écran de la source (`useScreenRequest.ts`, `ui/Page.tsx`, `ui/Dialog.tsx`, `ui/FieldFrame.tsx`, `ui/formFeedback.ts`, `ui/LeaveConfirmation.tsx`, `ui/format.ts`, client de l'API) ? | non : le kit n'a aucun fichier de `src/` ; ce code dépend de la session, du routeur et des types générés du projet. Ses décisions vont dans quatre sections « décisions du projet d'origine » de `docs/architecture.md` (même forme que celles du lot 5D, sans repère), ses règles dans les skills |
| Fausse API : recopier celle de la source, ou garder le squelette ? | garder le squelette et y ajouter les mécanismes communs de la source (personne attendue, mot de passe provisoire, pannes programmées, réponses retenues) ; ses adresses métier ne sont pas reprises. Les pannes et les retenues, nommées adresse par adresse dans la source, se programment ici par appel (« GET /api/... ») : même mécanisme, sans type propre au projet. Comme dans la source, jeton, personne attendue et session se contrôlent à l'arrivée de la demande, puis vient la retenue, puis les pannes ; la réponse est calculée à sa sortie, sauf pour un appel de `HELD_IN_BRANCH` (vide dans le squelette), dont la branche lit ses données avant d'attendre, comme la source le fait pour une fiche |
| Aides communes des vérifications dans `e2e/screens.ts` | « une aide qui sert à deux fichiers de vérifications va dans `e2e/screens.ts` » n'est écrit dans aucun document de la source : c'est sa pratique (aides communes sorties par un `/simplify`). Reprise comme telle dans `verifier-dans-l-application` et l'en-tête de `screens.ts` |
| Aides de `screens.ts` propres à l'écran de la source (fiche d'une personne) | `recordSection` et `fieldValue` gardés, décrits pour toute fiche en liste de descriptions ; `ADMIN` et `ASSISTANT` (rôles propres) non repris |
| « Réduire les animations » : le kit la laissait « à trancher » | la règle de la source (tout s'arrête, fondus compris) devient la règle du kit, comme le tri (R) le demande ; la question des styles à la mode reste « à trancher » (ligne N) |
| Le tri de la mise à jour 4 rangeait « focus du titre d'un écran » parmi les choix propres (N) ; le tri de la mise à jour 5 le reprend (R) | le tri validé le plus récent l'emporte (section 12, décision 1) : focus du h1 repris |
| Base de composants : le kit disait « une bibliothèque sans style » et laissait shadcn/ui « à évaluer » | nom de la bibliothèque donné comme choix du projet d'origine (Base UI), la règle du kit restant « évaluée avec la grille » ; tableau de `docs/outils.md` aligné sur l'évaluation de la source (shadcn/ui écarté comme outil, Radix et React Aria écartés), versions et dates retirées |
| Risques de l'interface de la source autres que les onglets | repris avec celui des onglets (même tableau de la source, mêmes écrans du kit) plutôt que laissés de côté |
| Contrôle automatique des dépendances entre dossiers | aucun : la source n'en a pas ; le kit écrit que la relecture le contrôle |
| Mention « hooks de Claude Code : à venir » du catalogue (section 9) | corrigée : `ci-skills.yml` du kit vérifie déjà les hooks (lot 5C) ; seule phrase « à venir » restante, retirée avec l'en-tête |
| `X-Expected-User`, nom de l'en-tête de la source | gardé tel quel dans les skills, l'architecture et la fausse API : nom générique, sans rien du projet d'origine |
| Essayer la fausse API sans application dans le kit | dans un dossier jeté : trois vérifications Playwright qui l'appellent depuis une page vide (session, jeton, personne attendue, mot de passe provisoire ; pannes programmées ; réponses retenues), avec contre-épreuve |

#### Relecture indépendante

Un sous-agent (effort élevé, lecture seule) a relu tout le diff contre la source
au `08c8731` : faits vérifiés un à un (risques de l'interface, Pillow, outils,
fenêtre commune, retours des formulaires, focus du h1, dépendances entre dossiers
sans règle de lint, horloge simulée, « réduire les animations »), renvois et
repères contrôlés, recherche des noms (seul « Client de l'API », générique).
Neuf remarques, deux à corriger et sept suggestions, toutes traitées :

- fausse API : le commentaire promettait une lecture avant la retenue que le code
  ne permettait pas ; la retenue passe désormais après les contrôles de session
  (comme dans la source), et `HELD_IN_BRANCH` avec `waitIfHeld` permet de figer
  une réponse à l'arrivée de la demande ;
- statut du catalogue : deux exceptions, pas une (la #118 fusionnée, la #113
  fermée sans fusion), et phrase coupée en deux ;
- fausse API : la personne attendue et la session se contrôlent au même moment ;
  `hold` ne remplace plus une retenue encore fermée (section 8) ; refus 409
  « déjà connecté » ajouté, comme dans la source ;
- `fieldValue` : libellé lu comme une expression régulière, même code que la
  source ; limite dite dans le commentaire et en section 8 ;
- leçon de l'horloge simulée : « environ une fois sur cent » remplacé par les
  chiffres de la source (quelques échecs sur 270 sous forte charge) ;
- liste des genres d'erreur : « refus » retiré (ambigu avec un 403), « saisie
  refusée, par champ ou d'ensemble » ;
- aides communes des vérifications : dites pratique de la source, pas règle
  écrite (décisions ci-dessus).

#### Vérifications

Résultats dans la description de la PR : recherche des noms du projet d'origine,
gitleaks, vérifications du frontend dans un dossier jeté (tsc strict, eslint,
Prettier ; aucun test Vitest dans le kit), essai de la fausse API dans Chromium,
tests des hooks (dont les descriptions des skills), repères recomptés, relecture
indépendante.

### Module « pause avant la limite d'usage », à l'essai (26/11/2026)

Hors des mises à jour : aucun état de la source n'est lu, ce module n'existe pas
dans le projet d'origine. Écrit sur `maj/pause-avant-limite`, posée sur `main`
(`7bf1491`). Décision humaine du 26/11/2026 : intégrer le skill au kit, à l'essai,
plutôt que de le laisser en attente du projet d'origine (section 8). Repères :
141 lignes dans 61 fichiers, inchangés (aucun repère dans le module).

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/.claude/skills/pause-avant-limite/SKILL.md` | nouveau : lecture de l'usage (`mcp__ccd_session_mgmt__get_usage`, fenêtres de 5 h et hebdomadaires, usage illisible ou sans objet), moments de relecture, estimation du coût d'une étape, décision à 95 %, pause à un point stable, réveil (`CronCreate` par défaut, tâche planifiée si l'application risque d'être fermée, jamais les deux), filet de sécurité, messages au membre, interdits (usage supplémentaire payant, réglages). Description à la forme du test (« À suivre quand », 300 caractères au plus) |
| `modeles/CLAUDE.md` | ligne du tableau « Procédures » |
| `modeles/docs/questions-ouvertes.md` | ligne « à l'essai » : ce qu'il faudra juger après les premiers usages |
| `README.md` | statut, ligne du tableau des modules, retrait du module |
| `BONNES-PRATIQUES.md` | statut, liste des modules, pratique dans « Conversations, sous-agents et coût » |
| `INVENTAIRE.md` | section 8 (exception à la règle) et cette entrée |

Résultats des vérifications dans la description de la PR : test des descriptions
des skills, recherche des noms du projet d'origine, gitleaks, repères recomptés.

### Licence et passage en public (29/11/2026)

Hors des mises à jour : aucun état de la source n'est lu. Écrit sur
`docs/licence`, posée sur `main` (`6d84e23`). Décisions humaines du 29/11/2026 :
rendre le dépôt public pour le partager, sous licence MIT, au nom de Remedium,
avec Theoz pour auteur ; puis, après la comparaison du kit aux sources MIT qu'il
cite, ajouter leurs mentions et corriger deux crédits. Repères : 141 lignes dans
61 fichiers, inchangés.

| Fichier | Ce qui a été fait |
|---|---|
| `LICENSE` | nouveau : texte de la licence MIT, titulaire Remedium |
| `modeles/LICENCES-TIERCES.md` | nouveau : mention du kit et des six sources MIT traduites de près (dépôt, commit comparé, fichiers concernés, ligne de copyright), texte de la licence MIT |
| `modeles/CLAUDE.md` | « Avant d'écrire du code » : crédit de Ponytail, qui manquait |
| `modeles/.github/pull_request_template.md` | commentaire final : crédit de pstack, qui manquait |
| skills `preparer-la-pr` et `concevoir-un-ecran` | « Sources d'inspiration » : retrait de deux crédits sans correspondance dans leur source (« sans objet » pour pstack, polices pour taste-skill) |
| `README.md` | ligne `LICENSE` du tableau du contenu, `LICENCES-TIERCES.md` dans le tronc commun, section « Licence et auteur » ; statut : le lot 5E est fait (PR #17), et non plus « à écrire » |
| `INVENTAIRE.md` | cette entrée |

Vérifié avant le passage en public, sur tout l'historique (toutes les branches)
et sur les textes des 18 premières PR : aucun secret (gitleaks) ni aucun nom du
projet d'origine. Trois mots du métier restent dans d'anciennes versions de
`BONNES-PRATIQUES.md` et `INVENTAIRE.md`, effacées depuis ; ils sont gardés tels
quels, car réécrire l'historique casserait les liens des PR et les commits cités
dans ce document. La comparaison du kit aux sources MIT qu'il cite, faite dans
une session à part, ne trouve aucun passage recopié mot pour mot, mais des
traductions proches de chacune des six sources dans 10 fichiers (détail dans la
description de la PR). D'où les mentions ci-dessus. Le projet d'origine porte
sans doute les mêmes traductions, sans mention : à vérifier chez lui (section 8).

### Module « choix du modèle et de l'effort », à l'essai (29/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Le module vient
d'un autre projet : un document de méthode, sur une branche pas encore fusionnée
là-bas, et le rapport de la session qui l'a préparé, tous deux du 29/11/2026.
Écrit sur `maj/choix-des-modeles`, posée sur `main` (`0e1bdd5`). Décisions
humaines du 29/11/2026 : intégrer le document au kit, à l'essai ; ne jamais nommer
l'autre projet ; garder tous les chiffres relevés pendant l'essai, quota compris ;
faire des plafonds du second essai des repères. Repères : 144 lignes dans
62 fichiers (3 ajoutées, dans le nouveau document).

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/docs/choix-des-modeles.md` | nouveau : vocabulaire (modèles, prix et capacités au 03/11/2026, effort, quotas), modèle et effort de chaque rôle, mise en pratique, pourquoi pas l'orchestration sur Fable, phrases de consigne par modèle, vérification avant fusion, coûts, résumé de l'essai et ses limites, protocole du second essai (huit critères, plafonds en repères), sources |
| `modeles/CLAUDE.md` | « Façon de travailler » : puce du module, qui vaut demande expresse de fixer l'effort des sous-agents |
| `modeles/docs/guide-prompting.md` | « Sous-agents » : paragraphe du module |
| `modeles/docs/index-des-documents.md` | ligne du document |
| `modeles/docs/questions-ouvertes.md` | ligne « à l'essai » : ce que le second essai doit trancher |
| `README.md` | statut, ligne du tableau des modules, retrait du module, repères |
| `BONNES-PRATIQUES.md` | statut, liste des modules, pratique dans « Conversations, sous-agents et coût » |
| `INVENTAIRE.md` | section 8 (exception à la règle, deux pistes) et cette entrée |

Généralisé : noms du projet, du métier, des sessions et des branches retirés ;
exemples propres au métier remplacés par leur forme générale (« un comportement
existant », « un contrôle nouveau », « une règle de structure »). Mise en pratique
alignée sur le kit : un modèle moins cher passe par un agent du projet qui le fixe
(`lecteur`), pas par un paramètre à l'appel ; la revue de sécurité reste en Extra.
L'effort des sessions de l'essai est gardé là où il conditionne un chiffre relevé
(30 % de la limite Fable en Extra) ou une limite de l'essai. Prix, capacités et
comportements des modèles revérifiés dans le skill `claude-api` (version groupée
2.1.330 : tableau des modèles du 03/11/2026, guide de migration). La version
d'origine reste archivée dans l'autre projet, par une session à part. Résultats
des vérifications dans la description de la PR.

### Module « nettoyage de projet », à l'essai (29/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu pour écrire le
module. Écrit sur `maj/nettoyer-le-projet`, posée sur `main` (`0928d06`).
Décision humaine du 29/11/2026 : un skill de nettoyage applicable à tout projet
et à tout poste, entré directement dans le kit, à l'essai, plutôt qu'en skill
personnel. Repères : 144 lignes dans 62 fichiers, inchangés (aucun repère dans le
module).

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/.claude/skills/nettoyer-le-projet/SKILL.md` | nouveau : règles (inventaire d'abord, une seule question, accord dans la session qui nettoie, suppression par liste nommée, jamais le travail d'une autre session, ce qu'on ne touche jamais), inventaire, classement de la partie projet, partie poste, question, ordre d'exécution, bilan, lien avec la clôture d'une session, pièges. Description à la forme du test (« À suivre quand », 300 caractères au plus) |
| `modeles/.claude/skills/nettoyer-le-projet/inventaire.sh` | nouveau : inventaire en lecture seule sous Git Bash (copies de travail, branches locales en quatre classes, branches distantes et état de leur PR, `stash`, caches du projet ; avec `--poste` : espace libre, `Temp` et dossiers des sessions, caches des outils, Docker). Seule écriture : `git fetch --prune`, sautée avec `--sans-reseau` |
| `modeles/CLAUDE.md` | ligne du tableau « Procédures » |
| `modeles/docs/questions-ouvertes.md` | ligne « à l'essai » : ce qu'il faudra juger après les premiers usages |
| `README.md` | statut, ligne du tableau des modules, retrait du module |
| `BONNES-PRATIQUES.md` | statut, liste des modules, pratique dans « Conversations, sous-agents et coût » |
| `INVENTAIRE.md` | section 8 (exception à la règle) et cette entrée |

Généralisé : aucun nom de projet, de membre ni de chemin de poste ; les chemins
viennent de Git (`--git-common-dir`), de `$HOME` et de `$LOCALAPPDATA`. Leçons du
nettoyage à la main reprises : `git clean -X` efface `.claude/` et les copies de
travail ; une branche non fusionnée peut avoir tout son contenu dans la principale
(`git cherry`) ; mesurer des projets entiers avec `du` prend des dizaines de
minutes sur un disque plein ; le mode auto refuse une suppression par règle sans
liste montrée ; le disque virtuel de Docker ne rétrécit qu'après compactage ; le
dossier `LocalCache` du Python du Microsoft Store n'est pas un cache. Résultats
des vérifications dans la description de la PR.

### Corrections des modules « choix du modèle » et « pause avant la limite d'usage » (29/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Les corrections
viennent du même autre projet que ces deux modules : une analyse des consignes du
kit sur les sessions, le prompting et l'effort, menée le 29/11/2026 à partir des
constats de ce projet, et validée proposition par proposition par un membre.
Écrit sur `maj/corrections-modeles-pause`, posée sur `main` (`2b7a1b9`). Décision
humaine du 29/11/2026 : corriger d'abord ces deux modules dans une petite PR, puis
proposer le module « orchestration de sous-sessions » dans une seconde. Repères :
144 lignes dans 62 fichiers, inchangés.

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/docs/choix-des-modeles.md` | section 3 : la rédaction en volume des sous-agents reste sur le modèle de la session ; section 3.1 : plafond d'effort d'une session lancée, et vraie consigne envoyée seulement après le bon réglage ; phrase 4.1 et étape 3 du second essai : lectures confiées à l'agent `lecteur` |
| `modeles/.claude/skills/pause-avant-limite/SKILL.md` | section 3 : repère de coût de six à sept sous-agents lancés en même temps |
| `INVENTAIRE.md` | section 8 (ligne « Sonnet » étendue à la rédaction en volume et aux lectures) et cette entrée |

Contradiction corrigée : le document confiait à Sonnet des sous-agents de
rédaction et de lecture, alors que sa section 3.1 dit qu'aucun agent fourni ne
fixe ce modèle et que `docs/guide-prompting.md` écarte le paramètre `model` à
l'appel. Le plafond d'effort est lu dans la description de l'outil de lancement
des sessions, pas essayé : le texte le dit. Résultats des vérifications dans la
description de la PR.

### Module « orchestration de sous-sessions », à l'essai (29/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Le module vient
du même autre projet que le module « choix du modèle » : ses comptes rendus de
sous-sessions, son skill de clôture et ses références, et une analyse des
consignes du kit sur les sessions, le prompting et l'effort, menée le 29/11/2026
et validée proposition par proposition par un membre. Écrit sur
`maj/orchestrer-des-sessions`, posée sur `maj/corrections-modeles-pause`
(`6b3d669`), elle-même posée sur `main` (`2b7a1b9`). Décisions humaines du
29/11/2026 : un troisième module à l'essai né de cet autre projet (le quatrième
né hors du projet d'origine) ; le kit garde sa règle de fusion (une PR, relue et
fusionnée par un humain) ; écrire après la fusion de la PR du module « nettoyage
de projet ». Repères : 147 lignes dans 64 fichiers (3 ajoutées, dans le skill et
son modèle de compte rendu).

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/docs/orchestrer-des-sessions.md` | nouveau : sous-agent, sous-session ou session indépendante (tableau et exemples) ; une livraison entière par sous-session et ses conditions ; modèle de brief (branche de départ vérifiée, fichiers permis et interdits, décisions, fin) ; dossier de notes partagé ; repli quand le lancement est refusé (Remote Control, autre dossier, réglage plus haut) ; suivi, vérification et clôture ; recette lourde en sous-agent et lecture de sa trace ; pièges (panneau du navigateur caché, construction longue, coût en parallèle, serveurs d'essai) |
| `modeles/.claude/skills/cloturer-session/SKILL.md` | nouveau : règles, partie à appliquer, moments, étapes de la sous-session (état, documenter, vérifier, commiter, compte rendu, prévenir, archivage avec accord, dernier message), résumé côté orchestration, pièges. Description à la forme du test (« À suivre quand », 290 caractères) |
| `modeles/.claude/skills/cloturer-session/references/` | nouveaux : `archivage.md` (effets, accord, refus, après), `orchestration.md` (lancement, demande de clôture en deux modèles, ne pas valider à la place du membre, réception et PR, nettoyage après la fusion), `modele-compte-rendu.md` (compte rendu et message à l'orchestration) |
| `modeles/CLAUDE.md` | « Façon de travailler » : puce du module ; ligne du tableau « Procédures » |
| `modeles/docs/guide-prompting.md` | deux paragraphes du module : après « Sous-agent, session liée ou nouvelle conversation », et dans « Sous-agents » |
| `modeles/docs/index-des-documents.md` | ligne du document |
| `modeles/docs/questions-ouvertes.md` | ligne « à l'essai » : ce qu'il faudra juger après les premiers usages |
| `README.md` | statut, ligne du tableau des modules, retrait du module, repères |
| `BONNES-PRATIQUES.md` | statut, liste des modules, mot « sous-session », pratique dans « Conversations, sous-agents et coût » |
| `INVENTAIRE.md` | section 8 (exception à la règle, fusion non reprise, deux points à aligner dans le projet d'origine) et cette entrée |

Généralisé : aucun nom de l'autre projet, de son métier, de ses dossiers, de ses
outils ni de ses membres ; « l'utilisateur » devient « le membre ». Retiré du
skill d'origine : la fusion par l'orchestration (remplacée par le commit des
lignes à reporter et la PR), la règle de non-publication propre aux contenus de
l'autre projet, ses fichiers communs et ses commandes (devenus des repères), le
détail du nettoyage après la fusion quand le module « nettoyage de projet » est
installé. Gardé : l'accord d'archivage donné dans la session qui archive, le
message de clôture jamais contradictoire, le compte rendu prêt à coller, la
première ligne autonome du message, les pièges d'outils. Ajouté au skill, depuis
les constats du même projet : l'échec de `archive_session` au premier appel en
mode auto. Le document reprend le texte validé de l'analyse, avec deux renvois
précisés (module « choix du modèle » nommé, section citée). Constats rapportés et
non essayés (Remote Control, carte vers un autre dossier, fichier `.output` vide,
`requestIdleCallback` suspendu) : dans la description de la PR. Résultats des
vérifications dans la description de la PR.

### Revue de ressources : dépôt d'accueil et méthode vidéo (29/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu, sauf pour
vérifier qu'il ne parle ni de dépôt d'accueil ni de `claude-video` (rien
trouvé). Écrit sur `docs/revue-depot-accueil`, posée sur `main` (`2b7a1b9`),
puis mise à jour par une fusion de `main` (`c6e3b75`, PR #22 et #23).
Revue faite avec le skill `revue-des-ressources` ; document de travail archivé
dans le dépôt d'accueil du poste du membre, hors du kit. Deux ressources : le
dépôt `bradautomates/claude-video` (lu en ligne par un sous-agent, rien
installé) et une vidéo de Matt Pocock sur le « home repo » (12/11/2026),
transcrite et découpée en images sur le poste, sans réseau. Repères : 147 lignes
dans 64 fichiers de `modeles/` après la fusion de `main`, inchangés par cette
revue ; 12 lignes dans 6 fichiers de `accueil/`, nouveaux.

| Fichier | Ce qui a été fait |
|---|---|
| `CLAUDE.md` du kit | nouvelle règle : le kit rassemble les améliorations de tous les dépôts qui l'utilisent et celles écrites dans le kit, « à l'essai » jusqu'à ce qu'un membre décide de les garder ; lecture seule et absence de noms propres pour tous les dépôts sources ; modèle `accueil/` et ses repères |
| `modeles/.claude/skills/revue-des-ressources/SKILL.md` | section 1 : images aux changements de plan en plus de la grille, horodatage, nombre d'images selon la durée, trois consignes de lecture, aucun retrait des doublons ; « Sources d'inspiration » : `claude-video` |
| `modeles/docs/outils.md` | ligne `claude-video` : écarté, idées reprises |
| `modeles/docs/guide-prompting.md` | « Une conversation par sujet » : une phrase sur le dépôt d'accueil |
| `accueil/` | nouveau modèle : `README.md` (mise en place, façon de travailler, deux procédures, ce qui ne change pas, source), `CLAUDE.md`, `docs/depots.md`, `docs/poste.md`, `outils/README.md` (jonction, priorité des skills personnels, comparaison à trois états), `.claude/settings.json` |
| `README.md` | contenu, statut, ligne « Veille », section « Mettre en place un dépôt d'accueil » |
| `BONNES-PRATIQUES.md` | statut, mises à jour, modules, « Ouvrir chaque session dans le dépôt » (constat), pratique du dépôt d'accueil, revue de veille, sources |
| `INVENTAIRE.md` | section 1 (sources), section 8 (titre, introduction, ajouts de la revue) et cette entrée |

Décisions du membre (relevé de la revue, résumé) :

| N° | Décision |
|---|---|
| D1 | classement : A1 méthode vidéo, A2 principe dans le kit, A3 accueil du poste, A4 outils personnels liés ; B1 notes de reprise et listes de mots à masquer (06/12/2026) ; C1 à C4 écartés |
| D2, D6 | règle « rien de neuf dans le kit avant le projet d'origine » remplacée (formulation ci-dessus) |
| D3 | document de travail hors suivi Git, archivé dans le dépôt d'accueil ; relevé ici |
| D4 | A1 validé |
| D5 | vidéos d'essai fournies par le membre (C2 : aucun téléchargement par adresse) ; essai non fait avant la PR, par décision du membre |
| D7, D13 | points de la section 8 désormais faisables dans le kit, et absence de hook à la racine du kit : traités après la revue, dans leur propre PR |
| D8 | A2 : on ne modifie jamais un autre dépôt depuis l'accueil ; modèle `accueil/` à la racine du kit |
| D9 à D12, D14 | A3 : accueil local sans dépôt distant, six dépôts gérés, garde-fou de lecture et d'écriture, version du kit « inconnue » puis notée, accueil validé |
| D15 à D17 | A4 : une seule copie des outils personnels dans l'accueil, jonction après essai, version du kit de `pause-avant-limite` |
| D18 à D21 | synchronisation : liste des sources, script de contrôle à trois points et cinq états lancé au démarrage, mise à jour refusée sur une copie modifiée ; script dans l'accueil seul, repris dans le kit le 06/12/2026 ; B2, même contrôle pour les dépôts |
| D22, D23 | B1 validé ; C1 à C4 écartés comme proposé |
| D24, D25 | brouillons présentés puis validés ; guide de réponse copié dans l'accueil |
| D26 | essai des deux vidéos laissé de côté ; branche envoyée, PR ouverte, relecture indépendante lancée |
| D27 | corrections de la relecture appliquées ; « à l'essai » jusqu'à la décision d'un membre, après les premiers usages réels ; mise à jour des copies de l'accueil après la fusion |

Constats de la revue, repris dans les fichiers :

- depuis une session ouverte dans le kit, `git -C <autre dépôt> push --dry-run
  ./depot-inexistant HEAD:main` n'a pas été refusé par le garde-fou d'envoi de
  cet autre dépôt (Git a échoué seul, sans réseau) : les hooks d'un dépôt ne
  s'appliquent pas depuis une autre session ;
- un skill personnel du même nom l'emportait sur celui du kit dans toutes les
  sessions du poste, dans une version antérieure (documentation de Claude Code :
  le personnel passe avant le projet) ;
- sous Windows, un lien symbolique demande les droits d'administrateur ; une
  jonction n'en demande pas, et Claude Code la suit (skill d'essai chargé et
  lancé dans une session sans interface) ;
- une règle `Edit` interdite avec un chemin absolu qui contient une espace
  (`//c/Users/<nom avec espace>/…/**`) refuse bien l'écriture ; les règles
  `allow` d'un projet attendent la confiance du dossier.

Relecture indépendante après l'ouverture de la PR (sous-agent, effort élevé) :
quatre remarques à corriger avant fusion, quatre de préférence, six
suggestions, toutes vérifiées puis corrigées (D27). Résultats des
vérifications dans la description de la PR.

### Corrections du module « choix du modèle et de l'effort » (30/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Une comparaison
du 29/11/2026, en lecture seule, entre le module et son document source, avec le
rapport détaillé de l'essai (autre projet, que le kit ne nomme pas), a relevé
deux erreurs de faits sur Haiku et des leçons manquantes. Chaque point a été
vérifié dans la source, dans `modeles/docs/consommation-ia/tarifs.csv` et dans le
skill `claude-api` (version groupée 2.1.330), puis validé par un membre le
30/11/2026. Écrit sur `docs/corrections-choix-des-modeles`, posée sur `main`
(`2f5b085`). Le rapport détaillé n'entre pas dans le kit : seules ses leçons
générales, réécrites. Repères : 147 lignes dans 64 fichiers, inchangés.

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/docs/choix-des-modeles.md` | erreurs corrigées : Haiku coûte 40 fois moins qu'Opus jusqu'à 100 000 jetons d'entrée, 8 fois au-delà, et 20 fois moins en lecture du cache (4 fois au-delà), sections 3 et 6 ; lecture du cache de Haiku (0,01 $, 0,05 $ au-delà), section 2, là où la source la disait non indiquée. Leçons ajoutées : Opus 5.5 reste le modèle par défaut (section 2) ; fin de la phrase sur Fable qui change une fonctionnalité existante, plus souvent à un effort plus haut (section 4.1) ; relecteur sur Sonnet moins sûr sur la fidélité au comportement réel (sections 5 et 7) ; réserve sur les 30 % du quota Fable (section 6) ; renvoi vers `docs/orchestrer-des-sessions.md` (introduction). Décisions du membre : le modèle par défaut des agents (`CLAUDE_CODE_SUBAGENT_MODEL`), seconde option de la source, est cité et écarté, car il s'appliquerait aussi aux relectures (section 3.1) ; Haiku en Faible, fixé par l'agent `lecteur`, au lieu de « Faible ou Moyen » ; « pas aux longues boucles d'agent », absent du skill, remplacé par ce qu'il dit (tâches de sous-agent ; en Faible, recherche ou vérification sautée dans une longue consigne d'agent) |
| `INVENTAIRE.md` | cette entrée |

### Suites de la revue du 29/11/2026 : écarts de la section 8 et garde-fous du kit (29 et 30/11/2026)

Hors des mises à jour : décisions D7 et D13 de la revue de ressources du même
jour, et nom court d'un dossier de poste dans un commentaire. Aucun état du
projet d'origine n'est lu. Écrit sur `docs/suites-revue-29-11`, posée sur
`main` (`2f5b085`). Source de chaque correction : le kit lui-même. Repères
inchangés : 147 lignes dans 64 fichiers de `modeles/`, 12 lignes dans 6
fichiers de `accueil/`.

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/CLAUDE.md` | modèle de réponse « dans chaque réponse » (P9) ; archive et comptage « à chaque publication d'une PR » (P14) |
| `modeles/docs/guide-git.md` | pile à deux hauts : archive perdue plutôt que refusée, conflit sur les archives réglé selon le skill d'archivage, section 2, jamais à la main (P11) ; même renvoi dans la rubrique « Conflits » des PR empilées |
| `modeles/docs/guide-prompting.md` | session liée « hors du mode boosté » (P25) ; une seule puce sur les sous-agents qui modifient les mêmes fichiers (P26) |
| `modeles/docs/outils.md` | « à chaque publication d'une PR » (P14) ; « Où le hook est lu » et « Mode boosté », conséquences : règle établie (P16) ; limite à deux membres de la lecture au démarrage : piste notée (P8) |
| `modeles/docs/questions-ouvertes.md` | deux lignes à l'essai : leçons de `preparer-une-modification` (P3), section du skill `ecrire-des-tests` (P20) |
| `modeles/.claude/skills/preparer-une-modification/SKILL.md` | section 3 : leçons « appelants » et « choix sensibles », à l'essai (P3) |
| `modeles/.claude/skills/preparer-la-pr/SKILL.md` | section 6 : seconde branche reposée avant l'envoi, fusionnée ensuite (P4) ; la description complète reprend les cases de la réservation (P5) ; section 4 : « à chaque publication » (P14) |
| `modeles/.claude/skills/archiver-les-conversations/` | `SKILL.md` : conflit sur un comptage selon la section 2 (P13), « à chaque publication » (P14), faux positif livré dans la liste (P15) ; `valeurs-ignorees.txt` : la valeur et sa source ; test qui vérifie qu'elle est ignorée |
| `modeles/.claude/skills/travailler-en-mode-booste/SKILL.md` | conflit sur les archives : pilote non réglé, jamais à la main (P13) |
| `modeles/.claude/skills/ecrire-des-tests/SKILL.md` | règle des dates dans `parametrize` (P19) ; section « Prouver que les tests détectent une erreur » marquée à l'essai (P20) |
| `modeles/.claude/hooks/project_guard.py` | ligne 119 : `PROGRA~1`, nom court générique, à la place de celui d'un poste |
| `.claude/settings.json` et `.gitignore` (nouveaux), `CLAUDE.md` du kit, `README.md` | garde-fous du kit lui-même, à l'essai (D13) ; réglages personnels écartés de Git |
| `BONNES-PRATIQUES.md` | « Lire avant de proposer » : les deux leçons, à l'essai (P3) ; page d'accueil : limite à deux membres (P8) ; « Prouver que les tests détectent une erreur » à l'essai (P20) ; sous-agents qui modifient les mêmes fichiers (P26) |
| `modeles/docs/bienvenue.md` | mode d'emploi, étape 3 : limite à deux membres (P8) |
| `INVENTAIRE.md` | section 8 (décision sur chaque ligne, formule « à essayer dans un dépôt qui utilise le kit » pour les quatre modules, garde-fous du kit) et cette entrée |

Décisions du membre (numéros de la proposition, résumé) :

| N° | Décision |
|---|---|
| P1 | hook de Remote Control des sessions lancées repris, à l'essai : le membre s'en sert et le fera évoluer. PR de code à part |
| P2, P12, P17, P21 | à corriger dans une PR de code à part, dans une nouvelle conversation |
| P3, P20 | à l'essai : leçons remises, section gardée |
| P4, P5, P9, P11, P13 à P16, P19, P25 à P27 | corrigés dans le kit |
| P6, P24 | écarts gardés |
| P7 | les neuf pratiques non cochées entrent dans le kit, à l'essai, dans une PR backend à part |
| P8 | écart gardé le 30/11/2026 (la question porte sur `docs/bienvenue.md` d'un projet, pas sur le dépôt d'accueil) : à revoir quand une équipe de trois utilisera le kit ; limite écrite dans le mode d'emploi de `docs/bienvenue.md`, `docs/outils.md`, le catalogue et le `README.md` |
| P10, P18, P22, P23 | écartés : le kit est déjà juste, ou l'action ne concerne que la source |
| D13 | `turn_guard.py` en hook `Stop` et règles `deny` (Bash et PowerShell) sur les formes courantes de `gh pr merge` et de l'envoi vers `main`, sans garantie ; `.gitignore` des réglages personnels ; pas `push_guard.py` (il exige l'archive et les jetons, que le kit n'a pas) |
| Ligne 119 | `PROGRA~1` |

Laissé à plus tard :

- PR de code : P1, P2, P12, P17, P21 (hooks, tests, aide des vérifications
  d'écran) ;
- PR backend : les neuf pratiques de P7, à l'essai ;
- script de contrôle avant PR (repères, noms propres, gitleaks), la liste des
  noms restant hors du dépôt ;
- P8 : correction de `welcome.py` quand une équipe de trois utilisera le kit ;
- protection de `main` sur GitHub (fusion par PR seulement) : à activer par le
  membre, qui l'a décidé le 30/11/2026 ; constaté non protégée ce jour-là.

Relecture indépendante après l'ouverture de la PR (sous-agent, effort élevé) :
quatre remarques à corriger avant fusion (conflit d'archive réduit au pilote non
réglé, « où le hook est lu » encore dit « pas établi » dans « Mode boosté »,
règles `deny` limitées à Bash et présentées comme sûres, conflit avec `main`),
sept de préférence, six suggestions ; toutes vérifiées puis corrigées par
décision du membre du 30/11/2026, sauf le doublon des deux leçons avec le mode
boosté, gardé (section 8). Résultats des vérifications dans la description de
la PR.

### Consignes du dépôt et paramètres par dépôt, à l'essai (02/12/2026)

Hors des mises à jour : chantier préparé dans le dépôt d'accueil du poste d'un
membre (plan de décisions et spécification validée, gardés hors du kit), après
un essai dans un dépôt qui utilise le kit. Aucun état du projet d'origine n'est
lu. Écrit sur `origin/main` (`15baa8d`), en cinq branches locales empilées, une
par sujet : `feat/kit-toml-hooks`, `feat/kit-toml-scripts`,
`feat/accueil-procedures`, `feat/consignes-du-depot`, puis celle-ci,
`docs/inventaire-consignes-du-depot`. Réalisé par des sessions lancées depuis
l'accueil, avec les réponses du membre données pendant une avancée autonome ;
deux relectures indépendantes faites dans d'autres sessions, chacune suivie
de ses corrections (deux tableaux ci-dessous). Décision du membre, tenue
dans toutes les branches : un dépôt sans `.claude/kit.toml` se comporte comme
avant, sauf l'export des conversations quand la liste des mots à masquer est
perdue (exception décidée après la revue de sécurité, plus bas), et aucun
fichier de tests existant ne change, sauf les deux `conftest.py`. Repères : 147 lignes dans 64 fichiers de `modeles/` avant, 98
lignes dans 40 fichiers après ; 12 lignes dans 6 fichiers de `accueil/`, avant
comme après.

| Branche | Fichiers | Ce qui a été fait |
|---|---|---|
| `feat/kit-toml-hooks` | `modeles/.claude/hooks/` : `hook_support.py`, `kit_status.py` et `kit_rules.py` (nouveaux), les huit hooks à repère, `pr_followup_guard.py`, `project_guard.py`, `tests/conftest.py`, trois tests nouveaux ; `settings.json`, `kit.exemple.toml` (nouveau) ; `ci-socle.yml`, `ci-skills.yml` | lecture de `.claude/kit.toml` (schéma, une erreur invalide tout le fichier), noms par le préfixe, interrupteurs des contrôles, seuils, dossiers du code ; hook de démarrage qui affiche les contrôles coupés et leur risque ; CI qui contrôle le fichier et y lit ses règles Semgrep ; 12 repères des hooks et 2 de la CI retirés. Tests des hooks : 961 avant, 1048 après |
| `feat/kit-toml-scripts` | dossier du skill `archiver-les-conversations` : `kit_values.py`, `kit_rules.py` et `accueil_costs.py` (nouveaux), `count_tokens.py`, `usage_files.py`, `measure_reads.py`, `merge_archives.py`, `redaction.py`, `tests/conftest.py`, trois tests nouveaux (`test_count_tokens_kit.py`, `test_measure_reads_depot.py`, `test_kit_values.py`) ; `modeles/.gitattributes` (commentaire) | lecteur jumeau de `kit.toml` ; `--no-merge-driver` ; coûts de l'accueil sous « (accueil) » ; section `DEPOT.md` du rapport `skills` ; 5 repères des scripts retirés. Tests du skill : 295 avant, 366 après |
| `feat/accueil-procedures` | `accueil/` : `README.md`, `CLAUDE.md`, `.claude/settings.json`, `docs/depots.md`, `outils/README.md` ; nouveaux : `outils/lister_skills.py`, `outils/compter_jetons.py`, leurs tests, `journal/README.md`, `journal/lancements.csv`, `journal/demandes/.gitkeep`, `.gitignore` | procédures « créer », « équiper », « mettre à jour » ; règles de lecture avant un plan, registre et ligne repère ; outils repris du poste, généralisés, sans nom de dépôt ni du poste (28 tests sur le poste, 45 dans le kit) |
| `feat/consignes-du-depot` | les 20 `SKILL.md`, `cloturer-session/references/modele-compte-rendu.md`, `modeles/.claude/hooks/tests/test_depot_md.py` (nouveau), `modeles/CLAUDE.md`, `modeles/.github/pull_request_template.md`, `modeles/docs/outils.md`, `modeles/README.md` | ligne de tête ; 27 repères des skills en valeurs du dépôt ; test de forme des `DEPOT.md`, dont la ligne de tête contrôlée sur les seuls skills du kit (commit de correction) ; rubrique « Consignes du dépôt » ; « Paramètres du dépôt (kit.toml) » ; commandes pytest exactes ; skill d'archivage à jour des options de la branche 2. Tests des hooks : 1093 passent, 2 sautés |
| `docs/inventaire-consignes-du-depot` | `INVENTAIRE.md`, `README.md`, `CLAUDE.md` du kit | section 8 (ajouts à l'essai), cette entrée, recomptage des repères et tableau des repères ; règle du kit pour les valeurs des skills et la liste `KIT_SKILLS` |

Décisions du membre (spécification, rubrique « Validation », et réponses
pendant la réalisation) :

| Question | Décision |
|---|---|
| Ordre des branches | outils d'abord ; skills et documents en branche 4, qui décrit des outils existants |
| Garde des envois | non coupable par `kit.toml` |
| Valeurs attendues d'un skill | dans les « Ajouts », puce « Valeur « clé » : … » ; pas de troisième rubrique |
| Tronc commun | `kit_status.py`, `hook_support.py` et `kit_rules.py` ; variable `KIT_TOML` réglée par les `conftest.py` |
| CI | `ci-socle.yml` seul lit `kit.toml` ; `ci-backend.yml` et `ci-frontend.yml` gardent leurs squelettes |
| Options du comptage | `--no-merge-driver` seulement ; ni `--rates` ni `--repository` |
| Coût de l'accueil | mention « (accueil) » pour ce premier essai |
| pytest | commandes exactes dans `preparer-la-pr` et `modeles/README.md` ; étape `testpaths` dans les procédures |
| Tâche remise à plus tard | liste de contrôle gardée |
| Rappel de `DEPOT.md` par un hook | pas dans ce chantier |
| Couplage de `verification_version`, texte du rappel figé, règle `ask` et commande shell | gardés pour l'essai, écrits comme limites dans `modeles/docs/outils.md` |
| Nouveaux tests | dans des fichiers à part, aucun fichier de tests existant modifié |
| Skill propre à un dépôt sans ligne de tête | jamais refusé : contrôle limité aux skills du kit |
| Liste des mots à masquer du dépôt absente, autre liste sur le poste | l'export refuse, avec ou sans `kit.toml` : seule exception à « sans `kit.toml`, comme avant » (après la revue de sécurité) |

Corrections de la relecture indépendante, une par branche, chacune dans un
commit à part sur la branche qui avait introduit le défaut ; chaque refus
ajouté a son test, qui échoue sans la correction :

| Branche | Défauts corrigés |
|---|---|
| `feat/kit-toml-hooks` | `kit.toml` trop imbriqué (la pile de `tomllib` dépassée coupait les hooks en silence ou faisait refuser toute commande) ou entier trop long : fichier invalide, valeurs du kit ; fichier avec BOM nommé comme tel ; commit nul et date hors JJ/MM/AAAA refusés ; `schema = 1.0` refusé |
| `feat/kit-toml-scripts` | mêmes règles dans `kit_values.py`, toujours jumeau des hooks ; son refus renvoie au schéma, plus à un hook absent d'un dépôt sans hooks ; lignes des coûts de l'accueil vérifiées (section 8) ; dossiers du code ramenés à leur forme simple par la mesure des lectures ; `--no-merge-driver` cite le pilote trouvé |
| `feat/accueil-procedures` | `compter_jetons.py` ne dit « Rien n'a été écrit » que si c'est vrai, sinon liste les fichiers déjà écrits ; « Créer un dépôt » crée le dossier et lance `git init` avant la copie |
| `feat/consignes-du-depot` | test de forme : un champ vide n'avale plus le libellé qui le suit ; tout titre autre qu'un bloc `###` refusé sous « Remplacements » ; une clé mal écrite dans un skill refusée ; commandes du pilote avec `<prefixe>` dans le skill d'archivage ; schéma de `docs/outils.md` à jour |
| `docs/inventaire-consignes-du-depot` | plus aucun repère du registre d'un poste dans le kit ; cette entrée et la section 8 à jour |

Corrections de la seconde relecture, sur les corrections, de même :

| Branche | Défauts corrigés |
|---|---|
| `feat/kit-toml-hooks` | une date TOML native (`date_import` sans guillemets) nommée comme telle, au lieu de « manque » ; `kit.exemple.toml` refusé tel quel (commit nul, date modèle), pour qu'une copie oubliée ne passe pas, et valide une fois ces deux lignes remplies, ce que son test vérifie ; dossier du code avec espace au bord ou caractère de contrôle refusé |
| `feat/kit-toml-scripts` | mêmes règles dans `kit_values.py`, dont le refus ne renvoie plus qu'aux erreurs du fichier ; un modèle des coûts de l'accueil absent de la table des tarifs du dépôt fait dire de mettre à jour cette table, avec son chemin ; casse ignorée pour les dossiers du code lus dans `kit.toml`, comme le rappel de skill (sans `kit.toml`, la comparaison d'avant) |
| `feat/accueil-procedures` | `reperes.csv` écrit d'un coup, par un fichier temporaire |
| `feat/consignes-du-depot` | test de forme : les lignes d'un bloc de code balisé ne sont ni des titres ni des remplacements ; schéma de `docs/outils.md` à jour |
| `docs/inventaire-consignes-du-depot` | cette entrée et la section 8 à jour ; messages de commit de la pile sans repère d'un poste ni étiquette interne de relecture |

Après `/simplify`, corrections de la relecture structurelle, chacune dans un
commit de la branche qui avait introduit le code ; aucune sortie ne change,
sauf le cas d'échec corrigé dans `feat/accueil-procedures`, qui a son test :

| Branche | Ce qui a changé |
|---|---|
| `feat/kit-toml-hooks` | règles de `kit.toml` dans `kit_rules.py` (nouveau), dont le skill d'archivage a une copie identique ; `hook_support.py` ne garde que le lecteur des hooks ; seuil, délai du comptage et dossiers du code lus dans les paramètres, sans copie des valeurs du kit dans les hooks |
| `feat/kit-toml-scripts` | `kit_values.py` sur la copie de `kit_rules.py` ; test d'égalité des octets des deux copies à la place de la comparaison du source ; recopie des coûts de l'accueil dans `accueil_costs.py` (nouveau), constantes partagées dans `usage_files.py` ; trois simplifications laissées par `/simplify` |
| `feat/accueil-procedures` | coûts de l'accueil non déposés quand son comptage échoue, au lieu d'un fichier vide qui effaçait le dépôt précédent ; modules du kit extraits sans liste, en une commande Git ; un seul `git()`, dans `lister_skills.py` |
| `feat/consignes-du-depot` | `docs/outils.md` et `modeles/README.md` : `kit_rules.py` avec `hook_support.py` |
| `docs/inventaire-consignes-du-depot` | `README.md` et cette entrée |

Revue de sécurité de la pile (08/12/2026), après ces corrections : faite en
lecture seule par une session, ses hypothèses éprouvées sur des copies par une
seconde session, sur un autre modèle ; huit hypothèses, toutes confirmées.
Corrections validées, chacune dans un commit de la branche qui avait introduit
le code, avec un test qui échoue sans elle ; aucune autre sortie ne change :

| Branche | Ce qui a changé |
|---|---|
| `feat/kit-toml-hooks` | `mode_booste` coupé pendant une chaîne validée : chaîne suspendue (envoi, PR, PR prête refusés), au lieu d'un jugement en mode normal, qui ne refuse pas un envoi hors du plan ; « mode boosté : stop » lu même mode coupé, s'il y a une chaîne à clore ; au démarrage, dix erreurs d'un `kit.toml` invalide au plus, puis leur nombre, présentées comme texte du dépôt (`--check` reste complet) ; bornes hautes des seuils (1 000 000 et 31) ; un test de la pile change d'attendu, pour le mode coupé |
| `feat/kit-toml-scripts` | l'export refuse, sans rien écrire, quand la liste des mots à masquer du dépôt manque et qu'une autre est dans `~/.claude` (préfixe changé, ou dépôt mis à jour sans le régler) ; un fichier vide au bon nom dit « rien à masquer » ; copie de `kit_rules.py` ; `conftest.py` : dossier personnel vide par défaut, un test existant lisant celui du poste |
| `feat/accueil-procedures` | `lister_skills.py` n'affiche que les noms au format d'un skill et compte les autres ; `compter_jetons.py` n'extrait que les noms d'un module Python |
| `feat/consignes-du-depot` | `docs/outils.md` et le skill d'archivage à jour de ces corrections |
| `docs/inventaire-consignes-du-depot` | cette entrée |

Limites relevées, laissées telles quelles : `merge_archives.declared_driver`
ne sonde qu'un fichier d'exemple du dossier (`exemple.csv`), donc une règle de
`.gitattributes` qui ne nomme que le fichier d'un membre n'est pas vue ; une
ligne « Risque : » vide suivie d'une ligne de texte est lue comme un risque
écrit sur deux lignes.

Laissé à plus tard :

- relecture humaine des cinq branches, puis PR, après accord du membre ;
- revue de sécurité de la pile : faite, corrections ci-dessus ; deux
  remarques restent des décisions à prendre (verdict de la revue de sécurité
  du 08/12/2026, gardé dans le journal du dépôt d'accueil du poste) :
  - **contrôle coupé en cours de session** : une commande qui écrit
    `kit.toml` coupe un contrôle dès le hook suivant, et `kit_status.py` ne le
    dit qu'au prochain démarrage ; piste : un signalement par
    `conversation_guard.py` d'une coupure apparue depuis le démarrage ;
  - **règles Semgrep remplacées par la PR qu'elles analysent** :
    `ci.regles_semgrep` se change dans la même PR que le code, sans ligne de
    risque ni affichage ; piste : une ligne au démarrage et dans `--check`
    quand une règle du kit est retirée ;
  - et, accepté par la spécification, l'état des hooks (mode boosté en cours,
    suite des PR) perdu quand le préfixe change ;
- première mesure du rapport `skills` étendu sur de vraies conversations, puis
  décision sur un rappel de `DEPOT.md` par un hook ;
- texte du rappel du comptage qui suive `comptage_jours` ; découplage éventuel
  de `verification_version` ;
- un dépôt du poste équipé par la procédure « équiper », et la procédure « mettre
  à jour » suivie une première fois ;
- attribution des coûts de l'accueil à la branche visée plutôt qu'à
  « (accueil) », après un premier usage.

### Revue de sécurité par niveau de risque, à l'essai (03/12/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Le 03/12/2026,
en préparant les revues d'une pile de branches, un membre a posé ce principe à
une conversation du dépôt d'accueil de son poste : une revue de sécurité vérifie
ce que Claude a produit, donc son modèle suit ce que le code protège ; et l'on
ne dépense pas plus que ce niveau de risque ne demande. La règle qui en sort est
déduite, sans essai, et proposée par une conversation sur Fable 5.2, qui se juge
donc elle-même : le document le dit. Plan rendu par une première session, validé
par le membre, écrit par une seconde. Écrit sur
`docs/revue-de-securite-par-risque`, sixième branche locale, posée sur
`docs/inventaire-consignes-du-depot`. Repères : 98 lignes dans 40 fichiers de
`modeles/`, 12 lignes dans 6 fichiers de `accueil/`, inchangés.

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/docs/choix-des-modeles.md` | la règle, écrite ici seulement. Section 3.3, nouvelle : principe en deux moitiés, tableau par niveau de risque, modèle de repli, deux leviers (périmètre, une seule passe), ce qui est établi et d'où, ce qui n'est qu'un raisonnement. Section 3 : ligne « Revue de sécurité » à part ; « La revue de sécurité reste en Extra » sort de la ligne des relectures. Section 3.1 : la lancer dans une session ouverte sur le modèle du tableau, pas dans un sous-agent de la session qui a écrit le code. Section 4.4 : trois phrases de consigne. Section 6 : Fable contre Sonnet au prix de l'API, coûts constatés sur un poste le 02/12/2026. Section 8 : troisième question et étape 10 du second essai. En-tête, « En bref » et sources à jour |
| `modeles/CLAUDE.md` | « Sécurité et données personnelles » : une puce sans condition de module (les hooks, la CI et les réglages de Claude Code sont aussi une zone sensible ; les réglages sont `.claude/settings.json` et ses variantes locales, sans `CLAUDE.md` ni les skills) et une puce du module (modèle, effort et périmètre de la revue) ; la puce de la liste n'est pas modifiée |
| `modeles/docs/securite.md` | la même phrase sous la liste, en tête du document ; un paragraphe du module à la fin de « Revue de sécurité de tout le code » |
| `modeles/.github/pull_request_template.md` | la même phrase à la suite de la case `/security-review` (un point ajouté à la fin de la ligne qui la précède) |
| `modeles/.claude/skills/preparer-la-pr/SKILL.md` | section 2, étape 3 : six lignes ajoutées, aucune modifiée ni retirée : la même phrase, puis le renvoi du module, qui porte sa condition (« si `docs/choix-des-modeles.md` est dans le dépôt »), un skill étant copié sans retouche |
| `modeles/docs/guide-prompting.md` | « Sous-agents » : une phrase dans le paragraphe du module. La règle de base (grille, repère « Revue de sécurité : Extra », exemple, « Exception : une relecture indépendante ») n'est pas modifiée |
| `modeles/docs/questions-ouvertes.md`, `modeles/docs/index-des-documents.md` | ligne du module : ce que l'étape 10 du second essai doit trancher, et l'essai à faire d'un agent qui fixe le modèle de la revue ; contenu du document |
| `README.md` | statut, ligne du module, retrait du module, date ; tableau des repères inchangé |
| `BONNES-PRATIQUES.md` | une phrase dans la pratique du module ; la même phrase sur les hooks, la CI et les réglages à la suite de la liste de l'ordre des revues ; date |
| `INVENTAIRE.md` | section 8 (ajouts à l'essai) et cette entrée |

Décisions du membre :

| Question | Décision |
|---|---|
| Où vit la règle | une seule fois, dans `choix-des-modeles.md` ; ailleurs, des renvois |
| Dépôt sans le module | garde la règle de base du guide, inchangée : le modèle, l'effort et le périmètre de la revue sont sous la forme « Avec le module … » |
| Hooks, CI et réglages de Claude Code en zone sensible | règle de sécurité, écrite sans condition de module, par une phrase à côté de chaque copie de la liste ; dans un skill, une phrase ajoutée, jamais une ligne modifiée |
| Zones sensibles que le tableau ne nomme pas | la première ligne du tableau vaut pour toute la liste de `CLAUDE.md`, par renvoi, sans la recopier |
| Fable a écrit le code, ou n'a plus de quota | un modèle de repli, marqué « déduit » : `modeles/docs/choix-des-modeles.md`, section 3.3 |
| Ce que sont « les réglages de Claude Code » | `.claude/settings.json` et ses variantes locales ; ni `CLAUDE.md` ni les skills (décidé après la relecture) |
| Mesuré ou déduit | chaque fait porte sa source ; les montants entrent comme « constaté sur un poste » |
| Agent qui fixe le modèle de la revue | pas dans cette PR : essai à faire |

Contradiction levée dans le module : le guide dit de lancer la revue de sécurité
« dans son sous-agent », et un sous-agent prend le modèle de sa session
(section 3.1 du document). Avec le module, la revue se lance donc dans une
session ouverte sur le modèle du tableau ; sans lui, « relecture indépendante »
veut dire un autre contexte, pas un autre modèle, et rien ne change.

Après une question du membre, qui ne comprenait pas « le modèle suit ce que le
code protège », le titre de la section 3.3 et la puce de « En bref » disent
« plus le code est exposé, plus le modèle est capable » (commit à part) ;
l'ancienne formulation reste là où elle renvoie à la section 3.3.

Relecture indépendante du 03/12/2026, à l'aveugle et en lecture seule, par un
autre modèle que celui qui a écrit la branche (session ouverte sur Sonnet 5.5,
effort Élevé, grille de dix points fixée avant) : aucune remarque à corriger
avant fusion, cinq « à corriger de préférence », huit suggestions. Corrections
validées par le membre, dans un commit à part :

| Remarque | Correction |
|---|---|
| « Deux leviers pèsent plus que le choix du modèle » : contredit par les prix (un tiers du périmètre contre quatre fois le prix) | « compensent en grande partie », avec le calcul, dit comme une estimation (section 3.3) |
| Sonnet et la fidélité au comportement réel, rangé sous « ce qui est établi » | passé sous « ce qui n'est qu'un raisonnement », avec le fait qui joue contre la règle : dans l'essai, le contrôle écrit par Fable manquait 9 cas |
| Cas sans modèle : le garde-fou refuse la revue ; Sonnet a écrit le reste du code | la revue attend, et le membre décide, marqué « déduit » (sections 3.3 et 4.4) |
| « Les réglages de Claude Code » n'était défini nulle part | défini dans `modeles/CLAUDE.md` (tableau des décisions ci-dessus) |
| Deux effets annoncés trop fort dans la section 8 : la CI en avancée express, le mode boosté | les deux lignes de la section 8 disent ce que les skills garantissent, et ce qui reste à trancher |
| Rédaction : citation inexacte du guide, « de ce document » ambigu dans le skill, réglages comparés par le second essai non nommés, repli recopié ici, règle rangée parmi les faits, ligne du tableau des rôles sans la raison de Sonnet sur le reste du code | corrigées ; dans le skill, seules des lignes ajoutées par cette branche changent |

Non repris de la relecture : deux phrases jugées lourdes, dont le principe, qui
reprend les mots du membre. Non vérifié par aucune des sessions : le fait sur le
garde-fou de cybersécurité, relu par la seule session du plan ; aucun seuil ne
dit quand Fable « n'a plus de quota ».

Après la relecture structurelle de la pile (06/12/2026), décision du membre :
la ligne du tableau qui nommait « hooks, CI, réglages de Claude Code »
s'écrit par son critère, tout code lancé sur un poste ou en CI sur une entrée
venue d'un dépôt, pour que les scripts des skills et les outils de l'accueil y
entrent. La liste reste dans ce seul tableau ; `modeles/CLAUDE.md`,
`docs/securite.md`, le modèle de PR, le skill `preparer-la-pr`,
`BONNES-PRATIQUES.md` et `README.md` disent le critère. Effet : ces scripts et
outils passent aussi par `/security-review`.

Laissé à plus tard :

- skills `relire-une-pr` et `travailler-en-mode-booste` : un renvoi vers la
  section 3.3 pour le modèle de la revue qu'ils lancent (section 8) ;
- ligne 11 de la grille du skill `avancer-en-express` : la sixième copie de la
  liste, sans la phrase, et avec elle la CI en avancée express (section 8) ;
- « secrets », dans la seule copie de `docs/securite.md` (section 8) ;
- un agent qui fixe le modèle de la revue de sécurité : essai à faire ;
- l'étape 10 du second essai, qui dira si la règle se garde ;
- `/simplify`, relecture structurelle et `/security-review` : non lancés, c'est
  une PR de documents, qui ne touche ni hook, ni CI, ni réglage de Claude Code ;
  relecture humaine et PR, après accord du membre.

### Remerciements réunis dans un seul fichier, à l'essai (30/11/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Décision humaine
du 30/11/2026 (revue des ressources « Vidéos à traiter », décision D28) : réunir
tous les crédits du kit dans un seul fichier, pour la lisibilité ; le gain en
jetons est faible. Écrit sur `docs/remerciements`, posée sur `main` (`782665b`).
Repères, que cette PR ne change pas : 147 lignes dans 64 fichiers de
`modeles/` à l'écriture, 98 lignes dans 40 fichiers depuis la fusion de `main`
(`b7a63f9`) dans la branche ; 12 lignes dans 6 fichiers de `accueil/`.

| Fichier | Ce qui a été fait |
|---|---|
| `modeles/REMERCIEMENTS.md` | nouveau : 18 sources, une entrée chacune (auteur, dépôt ou support, licence, idées reprises, fichiers où elles servent) ; procédures sans source extérieure |
| 13 skills de `modeles/.claude/skills/` | rubrique « Sources d'inspiration » retirée ; `concevoir-un-ecran` (section 6) et `revue-des-ressources` (section 1) renvoient au nouveau fichier ; `revue-des-ressources`, section 6 : crédits écrits dans `REMERCIEMENTS.md`, et mention de copyright dans `LICENCES-TIERCES.md` pour une traduction proche d'une source MIT |
| `modeles/docs/guide-prompting.md`, `modeles/docs/listes-de-controle.md` | rubrique retirée |
| `modeles/CLAUDE.md` | fin de « Procédures » : renvoi au nouveau fichier |
| `modeles/docs/index-des-documents.md` | ligne du fichier |
| `accueil/README.md` | rubrique remplacée par un renvoi qui garde le nom de l'auteur |
| `README.md` | date, tronc commun, section « Mettre en place un dépôt d'accueil », section « Origine » |
| `BONNES-PRATIQUES.md` | date, pratique « Créditer ses sources », revue de veille, rubrique remplacée par un renvoi |
| `INVENTAIRE.md` | date, section 8 et cette entrée |

Gardés tels quels : `modeles/LICENCES-TIERCES.md` ; les mentions de licence
écrites dans `modeles/CLAUDE.md`, le modèle de PR et `relecture-structurelle` ;
la rubrique « Sources » de `modeles/docs/choix-des-modeles.md` (sources des
chiffres) ; les entrées datées de cette section qui citent les anciennes
rubriques. Liste des crédits avant et après, auteur par auteur, et résultats des
vérifications dans la description de la PR.

### Création d'un dépôt depuis l'accueil, à l'essai (15/12/2026)

Hors des mises à jour : aucun état du projet d'origine n'est lu. Demande préparée
dans le dépôt d'accueil d'un poste, d'après la création d'un dépôt le 13/12/2026,
et confiée à une session du kit ; plan validé par le membre (emplacement, méthode
`git init` seul, règles `Read` et `Edit`, suivi des outils de l'accueil). Écrit
sur `claude/skill-creer-un-depot-b5e10e`, posée sur `main` (`c397697`). Repères,
que cette PR ne change pas : 98 lignes dans 40 fichiers de `modeles/`, 12 lignes
dans 6 fichiers de `accueil/`.

| Fichier | Ce qui a été fait |
|---|---|
| `accueil/.claude/skills/creer-un-depot/SKILL.md` | nouveau : cinq étapes (questions et accord, `git init` ou arrêt si le dossier existe, inscription, commit de l'inscription seule, ouverture du dossier), ce que l'accueil ne fait jamais, raison du choix contre le précédent |
| `accueil/CLAUDE.md` | exception de la première règle réduite au `git init -b main` d'un dossier neuf ; puce des procédures : créer par le skill |
| `accueil/README.md` | introduction : renvoi à l'exception ; contenu : `.claude/skills/` ; mise en place : commit du kit des outils de l'accueil ; « Créer un dépôt » renvoie au skill ; « Équiper un dépôt existant » devient « Équiper un dépôt, nouveau ou existant » et reprend les étapes de contenu de l'ancienne procédure « créer » |
| `accueil/outils/README.md` | tableau « Liste » : outils propres à l'accueil ; « Tenir les copies à jour » : vaut aussi pour eux |
| `accueil/outils/tests/test_skills_accueil.py` | nouveau : forme des descriptions des skills de l'accueil |
| `README.md` | date, renvoi de la mise en place d'un projet, section « Mettre en place un dépôt d'accueil » |
| `INVENTAIRE.md` | date, section 8 et cette entrée |

Gardés tels quels : `README.md`, « on n'y modifie jamais un autre dépôt », et
`modeles/REMERCIEMENTS.md`, qui décrivent l'idée générale (le `git init` d'un
dossier neuf ne modifie aucun dépôt existant) ; les entrées datées qui citent
l'ancienne procédure « créer ».

## 11. Mise à jour 4 (21/11/2026)

### Source

| | |
|---|---|
| État lu par les lots 1 à 3 | commit `112d92c` du projet d'origine (haut de sa pile, sa PR #86) |
| État lu pour la mise à jour 4 | haut de la pile du projet d'origine au 21/11/2026 : commit `41e5cc5` (sa PR #125), qui contient ses PR #87 à #131, la plupart pas encore fusionnées |
| Ce qui a changé | 261 commits ; 50 fichiers de pratiques (+8 575 et −792 lignes), plus la configuration, des tests et le contrat entre services |
| Lecture | par `git diff` et `git show`, sans toucher à l'arbre de travail du projet d'origine ; six lectures confiées à l'agent `lecteur` (une ligne par pratique, sans avis), tri fait par la conversation principale |

### Décisions du 21/11/2026

1. Le tri ci-dessous est validé tel quel.
2. Le Remote Control des sessions lancées est repris, et son activation est à
   automatiser plutôt que laissée à une règle appliquée à la main. *Revue le
   25/11/2026 : l'automatisation attend d'être essayée dans le projet d'origine
   (section 8).*
3. Le skill de lancement de la démo est repris en squelette généralisé, pour les
   modules backend et interface, avec des repères `<à adapter>`.
4. La suite de l'ouverture d'une PR (hook) a des étapes configurables : l'archive et
   les jetons ne sont exigés que si le module « conversations et jetons » est
   installé. *Revue le 25/11/2026 : attend d'être essayée dans le projet
   d'origine (section 8).*
5. Écriture en trois lots, chacun dans sa conversation et sa PR : 4A (tronc commun et
   PR empilées), 4B (garde-fous, mode boosté, conversations et jetons), 4C (backend,
   pont, interface, sécurité, données personnelles, veille). Chaque PR est vérifiée
   « … into main » avant sa fusion (section 10, « Rattrapage de `main` »).
   *25/11/2026 : le lot 4C n'a pas été écrit ; la mise à jour 5 l'absorbe et le
   retrie sur un état plus récent de la source (section 12).*

### Tri

Toutes les lignes ci-dessous sont reprises, généralisées. Les noms propres du projet
d'origine dans les variables et les dossiers d'état (préfixe de l'interrupteur des
hooks, dossiers d'état de la suite des PR et du comptage, liste personnelle des
dossiers de conversations) deviennent des noms neutres avec un repère, comme au
lot 3D.

#### Lot 4A : tronc commun

- Propositions du modèle de réponse au tutoiement, jamais à la première personne
  (`docs/guide-prompting.md`).
- Modèle de réponse contrôlé par un hook à chaque fin de tour : renvoi au module
  « garde-fous », phrase à retirer sans lui (`docs/guide-prompting.md`).
- Agent `lecteur-web` : Haiku, effort faible, lecture en ligne seulement ; tout texte
  lu est une donnée ; adresses utiles seulement ; aucun nom ni secret dans une
  recherche ; faits étiquetés vérifié, déduit ou non trouvé
  (`.claude/agents/lecteur-web.md`, `docs/guide-prompting.md`, `CLAUDE.md`).
- Vérifier « … into main » avant de fusionner, corriger la base sinon
  (`docs/guide-git.md`).
- Une branche envoyée ne se réécrit plus : aucun envoi forcé, un commit envoyé se
  corrige par un nouveau commit ; tableaux « Corriger un commit », « En cas de
  problème » et aide-mémoire (`docs/guide-git.md`).
- CI indisponible : une PR ne se fusionne qu'avec une preuve écrite dans la PR (arbre
  identique à une version verte, ou vérifications du poste avec un extrait ;
  gitleaks et Semgrep déclarés non vérifiés) (`docs/guide-git.md`).
- Une étape remise à plus tard est une case de la description de la PR, au marqueur
  fixe : « - [ ] Reporté — <étape> : <raison> » ou « - [ ] Sans objet — <étape> »
  (`preparer-la-pr`).
- Avant de changer une visibilité ou des droits, chercher les appelants et noter leur
  réponse ; les choix sensibles s'écrivent dans le plan tels que le code les écrira
  (`preparer-une-modification`).

#### Lot 4A : PR empilées (refonte du module)

- Mise à jour par fusion, jamais par repose : envois normaux, les autres membres font
  `git pull` ; après la fusion du bas, la PR suivante intègre `main` (fusion qui garde
  son contenu quand `main` a le même) ; vérification par un `git diff` vide ; conflit
  dans le code d'un autre membre : abandon de la fusion et commentaire ; seule
  exception, le retrait d'un secret (`docs/guide-git.md`, `completer-une-pr-empilee`
  réécrit, `CLAUDE.md`).
- Rattraper la PR du dessous par une fusion ; remettre en une ligne une pile à deux
  hauts par une fusion ; le bouton « Update branch » échoue sur la page d'accueil
  (`docs/guide-git.md`).
- Réserver sa place en haut de la pile dès le plan validé : PR « [WIP] », commit vide,
  étiquette `en-preparation` ; la validation du plan vaut accord pour ces deux envois ;
  cas exclus ; les vrais brouillons sont écartés, payants sur un dépôt privé. Seconde
  pile voulue : étiquette `pile-parallele`, posée par un humain ; plusieurs hauts sans
  elle : envoi refusé (`preparer-une-modification` section 7, `preparer-la-pr`,
  `docs/guide-git.md`, `docs/outils.md`, `CLAUDE.md`, étape de réservation de
  `revue-des-ressources`).
- Lire les skills et les documents dans leur version du haut de la pile
  (`git show origin/<haut>:<fichier>`) (`CLAUDE.md`).
- `preparer-la-pr`, code 1 du contrôle : repose pour une branche jamais envoyée,
  fusion sinon ; cas des plusieurs hauts ; l'accord porte sur le passage en « prête à
  relire » d'une PR réservée.
- Scripts `stack_status.py` et `stack_check.py`, avec leurs tests : étiquettes lues,
  PR de tous états, plusieurs hauts (code 1), copie locale en retard, divergente ou
  réécrite (commande sûre, jamais `git pull`), `main` à intégrer, fusion pour une
  branche envoyée, archives comparées par contenu et non par commit.

#### Lot 4B : garde-fous de Claude Code

- Contrôles de fin de tour (`turn_guard.py`) : liste de contrôles, format de réponse,
  un seul refus par tour, interrupteur, silence pendant l'attente d'un travail en
  arrière-plan ; limite connue : le hook est lu dans le dossier principal.
- Suite de l'ouverture d'une PR (`pr_followup.py`, `pr_followup_guard.py`, refus du
  second envoi par `push_guard.py`), étapes configurables (décision 4).
- `hook_support.py` : un seul lancement par appel d'outil, remplacement de fichier
  retenté (Windows), lanceur de programmes ; délais des hooks portés à 30 s.
- `push_guard.py` et ses modules : tout envoi forcé refusé en mode boosté ; rappels de l'application
  retirés avant de lire la phrase de validation ; passage en « prête à relire »
  compté ; commandes qui nomment l'étiquette de réservation lues ; forme exacte des
  envois (`git -C`, jamais `cd … &&`).
- `conversation_guard.py` : rappel du comptage au premier message si le dernier date
  de plus de 7 jours (exige le module « conversations et jetons ») ; `stack_guard.py` :
  avertit aussi pour plusieurs hauts.
- `.claude/settings.json` : bloc `Stop`, filtres de l'étiquette de réservation,
  `PostToolUse` de la suite des PR.
- Remote Control des sessions lancées, à automatiser (décision 2) ; risque accepté
  dans `docs/securite.md`.

#### Lot 4B : mode boosté et avancée express

- Claude tranche seul (option la plus prudente, test, commit à part, ligne « à
  valider » en tête du bilan), sauf les cas de la liste des arrêts ; un test rouge
  après deux essais laisse la PR en préparation et la chaîne continue.
- Pause fixée par le plan (« Pause : toutes les N PR », N de 1 à 10, 5 par défaut) ;
  empreinte du plan calculée en fins de ligne LF ; sections « Outils requis » et
  fichiers générés ; contrôle de la pile refait juste avant la validation ; le plan
  s'écrit dans une conversation, la publication se fait dans une autre.
- Réservation de toute la chaîne à l'activation ; intégration par fusion ; consignes
  des sessions (aucune question sur les étapes prévues, modèle de réponse, rapport par
  message, copie de la branche réservée) ; contrôles de la CI refaits avant
  publication ; lancement de la session suivante quand l'application refuse.
- Avancée express : journal gardé d'office, « annuler Dn » possible jusqu'à la fusion.
- Questions ouvertes : bilans « une session par PR » et avancée express ; sessions
  lancées et modèle de réponse.

#### Lot 4B : conversations et jetons

- Comptage au moins une fois par semaine, dans une petite PR dédiée s'il n'y a pas de
  PR en cours ; branches `discussion/…` pour une discussion sans PR ; `--by-branch`
  interroge GitHub ; liste personnelle des dossiers hors dépôt ; non comptés : les
  conversations en ligne et les sessions dans le cloud.
- Scripts : comptage découpé en trois fichiers par sujet, repère du dernier comptage
  (date seule, hors dépôt), tests.

#### Lot 4C : backend

- Une base de test par dossier, pour que deux copies de travail ne se gênent plus,
  avec ses tests.
- Jamais de date ni d'heure calculée dans les paramètres d'un test ni au niveau du
  module (`ecrire-des-tests`).
- Aucune saisie ne produit d'erreur 500 : pagination bornée (`offset` jusqu'à
  1 000 000), caractère nul refusé sur son champ, message « Valeur trop grande ».
- Délai par type d'appel vers un service extérieur : paramètre obligatoire, sans
  valeur par défaut, réglable par variable d'environnement.
- Parent lu sous verrou avant d'y rattacher un enfant ; verrou `FOR NO KEY UPDATE`
  quand il est tenu pendant un appel extérieur.
- Jeu de données fictif : refus de toute base qui n'est pas locale.
- Revue de sécurité complète avant le MVP : plusieurs relectures, chaque constat
  reproduit par un test sur une base locale fictive, `pip-audit`, une PR de
  correction par sujet.
- Connexion, pratiques du catalogue sans code : compteurs d'essais en base, limite
  stricte par email et poste, plafond par email, changement de mot de passe limité en
  échecs et tracé ; adresses IPv6 regroupées par bloc /64.
- Listes de contrôle : RLS vérifiée sur toutes les tables par un test ; clés
  étrangères composées (`id`, `tenant_id`) ; démarrage refusé si le compte de la base
  est trop puissant ; règles Semgrep figées ; numéros fictifs dans les plages
  réservées ; même réponse à la création d'un compte, que l'email existe ou non ;
  durée du mot de passe provisoire ; limite de débit et compte de base limité pour
  chaque service.
- Skill de lancement de la démo, en squelette (décision 3) : migrations avec le compte
  propriétaire, comptage par `psql` (la RLS cache des lignes à l'application), mot de
  passe tapé par le membre, jamais `docker compose down -v`, tout arrêter, diagnostic
  d'une connexion qui échoue.

#### Lot 4C : pont et lien entre services

- Schéma exact de l'API : propriétés d'une réponse toutes obligatoires, sans valeur
  par défaut ; champ à choix déclaré en liste fermée ; aucun schéma à la fois saisie
  et réponse ; vraies réponses validées contre le schéma ; valeur hors liste refusée
  en 400 ; schéma produit une fois par processus de test.
- Contrat entre deux services surveillé par des exemples JSON que lisent les deux
  suites de tests (forme et bornes) ; ce test n'est jamais sauté.

#### Lot 4C : interface

- Un seul cas de refus de session pour les écrans ; liste fermée des erreurs et
  `switch` exhaustif ; chargement par un hook commun (réponses dépassées ignorées,
  « Réessayer », contenu gardé pendant un rechargement, rechargement au retour de la
  session, état par élément) ; une seule `Page` dans tous les états ; jamais de nom
  dans le titre de l'onglet ; `ui/` n'importe ni le cadre ni les modules ; adresses
  construites par chaque module ; dépendances permises entre dossiers.
- Recherche gardée dans l'état de l'écran, jamais dans l'adresse ; identifiant vérifié
  avant l'appel ; montants et dates formatés sans conversion en nombre ; longueur
  maximale lue dans le schéma généré ; avertissement avant la fin de la session
  (WCAG 2.2.1) ; `aria-busy` pendant une demande.
- « Réduire les animations » arrête tout, fondus compris.
- Fausse API des tests d'écran : réponses typées par les types générés, pannes
  programmées, réponses retenues pour tester les réponses dépassées.

#### Lot 4C : données personnelles et veille

- Refus tracés au journal sans le texte refusé, limités par utilisateur ;
  consultation d'un dossier tracée, listes comprises ; un texte cherché placé dans une
  adresse part vers tous les outils qui enregistrent les adresses.
- Transcription locale hors ligne (variables `HF_HUB_*`), PyAV (licence, poste
  seulement), Pillow 13.0.0 ou plus ; `lecteur-web` pour recueillir les faits sur un
  outil.

### Non repris, et pourquoi

| Élément de la source | Raison |
|---|---|
| Valeurs des variables d'environnement, seuils, valeurs admises par la recherche de données personnelles | propres au projet d'origine |
| Constats de sa revue de sécurité | propres à son code ; la méthode de la revue est reprise |
| Styles visuels écartés, focus du titre d'un écran | goûts et choix propres à son produit |
| Tâches repoussées de ses scripts (« Outillage » de ses listes de contrôle) | arriéré interne ; reprises comme limites connues seulement si le script est repris tel quel |
| Blocage de sa CI par la facturation | incident propre ; la règle de fusion quand la CI est indisponible est reprise |
| Page d'accueil | aucun changement de forme |

### À recomparer en écrivant chaque lot

- PR encore en brouillon dans le projet d'origine : sa #122 (CI bloquée, règle
  provisoire de fusion ; relue au lot 4A), sa #128 (interface), sa #131 (hook qui
  signale les branches de la pile à récupérer).
- Sa PR #125 (autonomie du mode boosté, pause fixée par le plan) : ouverte, pas
  encore relue.
- Contrôles demandés mais pas encore faits dans le projet d'origine : schéma de l'API
  changé sans types régénérés, version de Node du poste.
- Le point « À vérifier à la repose sur le lot 3C » du lot 3D (section 10) : clos
  au lot 4A.

## 12. Mise à jour 5 (25/11/2026)

### Source

| | |
|---|---|
| État lu par la mise à jour 4 | commit `41e5cc5` du projet d'origine (sa PR #125) |
| État lu pour la mise à jour 5 | commit `08c8731` (haut de sa pile, sa PR #150), figé pour tout le tri |
| Ce qui a changé | 433 commits (230 hors fusions) ; 75 fichiers de pratiques (`.claude/`, `CLAUDE.md`, `README.md`, `.gitattributes`, `.pre-commit-config.yaml`, `docs/` hors archives et fichiers de jetons), plus le code d'application qui porte des pratiques (tests, composants communs de l'interface, fausse API des tests d'écran) |
| PR qui apportent ces changements | ses #108, #114 à #117, #128, #129, #131 (sous la #125 dans sa pile, complétées depuis) et #132 à #150 ; ses #122 et #135, en préparation, n'apportent rien |
| État de ces PR | **aucune n'est fusionnée** : toutes les PR de la source de la #66 à la #150 sont ouvertes (`gh pr list`, 25/11/2026), comme pour la mise à jour 4 |
| Lecture | par `git diff 41e5cc5 08c8731` et `git show 08c8731:…`, sans changer de branche dans la source ; six lectures confiées à l'agent `lecteur` (hooks ; scripts d'archivage ; skills et règles ; documents de méthode ; documents du projet ; lignes du lot 4C revérifiées), une ligne par pratique, sans avis ; chaque fichier rattaché à ses PR par script (commits de `41e5cc5..08c8731` attribués à la PR qui les apporte) ; tri et contrôles ponctuels faits par la conversation principale |

Le lot 4C (section 11), jamais écrit, est absorbé ici et retrié sur `08c8731`.

### Décisions du 25/11/2026

1. Le tri ci-dessous est validé tel quel, retraits (R−) compris, avec la ligne du
   lot 4C sur les listes corrigée.
2. Écriture en cinq lots, dans cet ordre, chacun dans sa conversation et sa PR :
   5A, 5B, 5C, 5D, 5E (« Découpage en lots d'écriture »).
3. Les pratiques du lot 4C qui ne sont que des cases non cochées dans la source
   passent en section 8.
4. Le kit s'écrit à partir des PR ouvertes de la source, comme à la mise à jour 4 ;
   chaque lot recompare ses fichiers avec le haut de la pile de la source au moment
   de l'écrire.
5. L'inventaire est commité seul, avant le premier lot.

### Tri

Codes : **R** repris, généralisé (noms neutres avec repère `<à adapter>`) ;
**N** non repris, avec la raison ; **R−** retrait : la source a retiré ou déplacé
une règle que le kit contient encore (à retirer du kit, sinon il la garderait
seul) ; **8** attend le projet d'origine (section 8) ; **=** déjà dans le kit,
inchangé. Toutes les PR citées sont des PR de la source, **ouvertes** ; « ≤ #125 » :
une PR de la pile sous sa #125, non attribuée une à une.

#### Lot 5A : tronc commun

| Pratique | Source | PR | Code |
|---|---|---|---|
| Index des documents : un seul tableau (contenu, quand lire, quand mettre à jour), importé par `CLAUDE.md` ; le plan et les décisions ne gardent que le projet, les modules et la feuille de route | `docs/index-des-documents.md` (nouveau), `CLAUDE.md`, `README.md`, `docs/plan-et-decisions.md` | #139 | R |
| Tableau « Documents du projet » de `plan-et-decisions.md`, et les renvois vers lui | `docs/plan-et-decisions.md`, skills `preparer-la-pr`, `revue-des-ressources` | #139 | R− (remplacé par l'index) |
| Descriptions des skills centrées sur l'usage (« À suivre quand… »), sans le nom du projet ; un test vérifie qu'elles disent quand s'en servir | en-têtes des 17 `SKILL.md`, `.claude/hooks/tests/test_skill_descriptions.py` | #139 | R |
| Questions ouvertes et points à valider : recherche ciblée par mots-clés au lieu de « toujours lire », recherche citée dans le plan | `preparer-une-modification`, section 1 | #139 | R ; « Toujours lire » : R− |
| Modèle de réponse dans chaque réponse, sans exception (la question de la suite peut proposer de clore) ; message d'attente : travail pas encore revenu, lancé à ce tour ou au précédent | `docs/guide-prompting.md` | #145, #148 | R ; dispense « réponse sans aucune question » : R− |
| Remote Control d'une session lancée : actif seulement à la fin de son premier tour, réactivé à la première note | `docs/guide-prompting.md`, `travailler-en-mode-booste` | #148 | R |
| Erreur constatée : session lancée qui rend la main sans rapport | `docs/guide-prompting.md`, « Erreurs de Claude constatées » | #149 | R |
| Page d'accueil : une ligne par PR (environ 40 mots), quel que soit l'auteur ; lignes déjà lues par l'auteur retirées dans le même commit ; au-delà de 1 000 mots, regroupement des plus anciennes, les 5 dernières entières ; mode d'emploi en tête | `docs/bienvenue.md`, `CLAUDE.md`, `preparer-la-pr` sections 4 et 6 | #137 | R ; règle « deux ajouts » : R− |
| `corriger-un-bug` couvre aussi un problème d'outil, de poste ou de CI qui résiste | description du skill | #139 | R |
| CI : panne réseau d'un téléchargement (npm, Go) : relancer seulement le travail en échec (`gh run rerun --failed`) | `docs/outils.md`, « Limites connues de la CI » | #146 | R |
| Durée des tests, piste `force_login` appliquée | `docs/outils.md`, « Durée des tests » | #108 | = ; mesures : N (propres) |
| Relecture : un membre relit et fusionne ses propres PR, son avis fait foi | `CLAUDE.md`, `docs/guide-git.md`, `docs/plan-et-decisions.md` | #147 | N : organisation propre à l'équipe d'origine ; le kit garde « qui relit quoi » à remplir |

#### Lot 5B : PR empilées, conversations et jetons

| Pratique | Source | PR | Code |
|---|---|---|---|
| Autres branches de PR à récupérer : listées au démarrage (5 au plus, `--limit 0` pour tout), avec une commande sûre, rien récupéré sans accord ; historique des branches lu en un seul appel à Git | `branch_copies.py` (nouveau), `stack_status.py` (`--other-branches`, `--limit`), tests ; `docs/guide-git.md`, « Récupérer les branches mises à jour » ; `completer-une-pr-empilee` | #131, #140 | R (point « recomparer la #131 » du lot 4B, clos ici) |
| `stack_check.py` allégé : le contrôle avant écriture part dans le pilote ; aides communes (`safe_names`, `fork_point`) | `stack_check.py`, `stack_status.py`, tests | #131, #140 | R ; refus « archives absentes d'une autre PR ouverte » (appel à GitHub) et ses 12 tests : R− |
| Archive et comptage sur la branche de la PR publiée, à chaque publication, même au milieu de la pile ; la cascade les porte vers le haut | skill `archiver-les-conversations`, sections 1, 2 et 5 ; `preparer-la-pr`, section 6 ; `completer-une-pr-empilee` ; `docs/guide-git.md` ; `docs/outils.md` | #140 | R ; « un seul export par PR, après l'ouverture » et « archive sur la PR du haut » : R− |
| Pilote de fusion des archives et des comptages : version la plus complète (dernier message le plus tardif, puis la plus longue ; conflit laissé à Git si les mots masqués diffèrent ; par conversation, le côté qui a le plus de jetons) ; réglé une fois par poste, après accord ; branche ou poste sans pilote : écriture refusée ; jamais de résolution à la main | `merge_archives.py` (nouveau), `.gitattributes`, `usage_files.merge_usage`, `count_tokens.py`, tests ; skill, section 2 ; `docs/guide-git.md`, « Conflits » | #140 | R (nom du pilote : repère) ; « relancer le comptage ou l'export » en cas de conflit : R− |
| Export : nom de fichier stable `<date>_<identifiant>.md`, titre en première ligne, ancien nom gardé ; plus rien d'effacé (fichiers « Non réécrit » nommés au bilan, retirés après accord) ; ancien nom qui contient un mot masqué : refus sans rien écrire | `export_conversations.py`, tests ; skill, sections 2 et 3 | #140 | R ; effacement des anciens fichiers : R− |
| Masquage : chaque mot cherché aussi sous sa forme « nom de fichier » (minuscules, sans accent, tirets) | `redaction.py`, test | #140 | R |
| Faux positif connu de la recherche de données personnelles : signalé dans la PR, liste inchangée | skill, section 3 ; `valeurs-ignorees.txt` (2 lignes) | #143, #147 | R pour la règle ; valeurs : N (propres aux conversations d'origine) |
| Mesure des lectures de Claude : lectures, contexte de départ, skill attendu ouvert ou non, sans aucun contenu affiché | `measure_reads.py` (878 lignes), tests ; skill, section 5 | #139 | R ; limite connue : découpage prévu dans la source |
| Audit des jetons : méthode (ce qui est chargé avant la première réponse ; lectures en cours de route ; skill attendu ouvert ; consigne « toujours lire » ; pistes et suite donnée ; refaire la mesure) | `docs/consommation-ia/audit-2026-11-21.md` | #139 | R dans `docs/consommation-ia/modele-audit.md` (structure) ; mesures et conclusions : N |
| `completer-une-pr-empilee` : archive et jetons sur la PR complétée (deux commits) ; trois causes de conflit et la conduite à tenir | skill | #140, #150 | R |
| Étape faite sur une autre PR : case cochée qui la nomme (« Archivé — sur la PR #N », « Jetons — comptés sur la PR #N ») au lieu d'une case « Reporté » ; cases écrites hors bloc de code et commentaire | `preparer-la-pr`, section 6 ; `docs/outils.md` | #150 | R (PR la plus récente : recomparer avant d'écrire) |

#### Lot 5C : garde-fous de Claude Code et mode boosté

| Pratique | Source | PR | Code |
|---|---|---|---|
| Nouveautés de la page d'accueil au démarrage : une notice par jour ou par nouvelle PR d'un autre membre, ses propres PR jamais montrées, lecture notée par une commande ; état sur le poste seulement ; limite de mots contrôlée au commit (`pre-commit`) | `welcome.py` (nouveau), `stack_guard.py`, `.pre-commit-config.yaml`, `CLAUDE.md`, `accueillir-un-membre`, `docs/outils.md`, tests | #137 | R (« l'autre membre » devient « les autres membres » ; dossier d'état : repère) ; le contrôle au commit peut servir sans le module |
| Dossier du projet au démarrage : avertit quand la session prend hooks et skills dans une autre copie du dépôt dont `.claude/` diffère ; silence sinon ; ne bloque jamais | `project_guard.py` (nouveau), `settings.json`, `docs/outils.md`, tests | #146 | R |
| Rappel du skill attendu après une modification (tests : `ecrire-des-tests` ; modèles et migrations : `modeliser-les-donnees` ; autre code : `preparer-une-modification`), une fois par skill et par conversation, pas si le skill a été ouvert | `skill_reminder.py` (nouveau), `settings.json`, `docs/outils.md`, tests | #139 | R (dossiers surveillés : repère, liés au module backend) |
| Fin de tour d'une session lancée refusée une fois sans rapport envoyé (`SendMessage` « Rapport de la PR … ») ; attente reconnue pour un travail lancé au tour précédent | `turn_guard.py`, `docs/outils.md`, tests | #145, #149 | R |
| Suite de l'ouverture d'une PR jugée sur le commit envoyé (commit introuvable : refus) ; preuves seulement dans les commits de la branche elle-même ; ligne de la page d'accueil cherchée entre la base et ce commit ; seules les cases visibles comptent | `pr_followup.py`, `pr_followup_guard.py`, `push_guard.py`, `push_guard_commands.py`, `hook_support.py`, tests | #136, #140, #150 | R |
| Rapport de démarrage borné en longueur ; avertissement si le pilote de fusion déclaré n'est pas réglé sur le poste ; délai porté à 100 s | `stack_guard.py`, `settings.json`, tests | #137, #140 | R |
| `settings.json` : `project_guard` au démarrage (20 s), `skill_reminder` après une modification ou la lecture d'un skill (15 s) | `.claude/settings.json` | #137, #139, #146 | R |
| Le détail du mode boosté et de l'avancée express quitte `CLAUDE.md`, qui renvoie aux skills (déjà complets) | `CLAUDE.md` | #139 | R− (le `CLAUDE.md` du kit garde ce détail) |
| Mode boosté : libérer la dernière branche réservée (`git switch --detach`) ; série complète des tests une seule fois, sur le dernier commit, hash dans le rapport ; pas relancée avant publication si la branche n'a pas changé ; session sans rapport relancée une fois par `SendMessage` | `travailler-en-mode-booste` | #148, #149 | R |
| Plans du mode boosté écrits par la source (deux chaînes) | `docs/plans-boost/` | #134, #141 | N : exemples métier ; leur forme suit le gabarit déjà dans le kit |

#### Lot 5D : backend, pont, données personnelles (ex-4C)

| Pratique | Source | PR | Code |
|---|---|---|---|
| Une base de test par dossier ; base créée et supprimée par le compte propriétaire | `backend/tests/conftest.py` et module des noms de base | ≤ #125 | R (inchangé depuis le 4C) |
| Données Faker identiques sur le poste et en CI (graine fixe, fixture) ; une recherche sur données Faker ne compare que les fiches créées par le test, champs cherchés fixés | `backend/tests/conftest.py`, `ecrire-des-tests` ; journal des problèmes | #143 | R |
| Jamais de date ni d'heure calculée dans les paramètres d'un test ni au niveau du module | ligne du lot 4C | ≤ #125 | à recomparer : pas retrouvée sous cette forme au `08c8731` |
| Aucune saisie ne produit d'erreur 500 : pagination bornée, caractère nul refusé sur son champ, « Valeur trop grande » | configuration de la pagination et des erreurs | ≤ #125 | R (inchangé) |
| Délai par type d'appel extérieur, sans valeur par défaut, réglable par variable d'environnement | service d'appel au service distant, réglages | ≤ #125 | R |
| Parent lu sous verrou ; `FOR NO KEY UPDATE` quand le verrou est tenu pendant un appel extérieur ; verrous pris dans un ordre fixe (parent, puis ligne) | services, `docs/architecture.md` | #115, #144 | R |
| Contrôles communs avant une écriture (version, enregistrement archivé, 409) dans un module partagé ; chaque module garde ses verrous et ses messages | `docs/architecture.md`, « Contrôles communs » | #141 | R |
| Réponse à choix : une colonne en liste fermée vérifiée par la base plutôt qu'un JSON ; totaux et scores calculés par le service, jamais saisis ; champ en trop refusé (400) ; une seule fonction de règles pour le service, la base et les données fictives | `docs/architecture.md` | #134, #142 à #144 | R |
| Lecture inscrite au journal dans la transaction (si l'inscription échoue, rien n'est lu) ; un refus nomme le champ, jamais la valeur ; aucune réponse écrite dans un journal | `docs/architecture.md` | #134 | R (module données personnelles) |
| Jeu de données fictif : refus de toute base qui n'est pas locale | commande du jeu de données fictif | ≤ #125 | R |
| Revue de sécurité complète avant le MVP : plusieurs relectures, chaque constat reproduit par un test, `pip-audit`, une PR de correction par sujet | `docs/securite.md`, listes de contrôle | ≤ #125 | R (méthode ; constats : N) |
| Connexion, pratiques du catalogue sans code : compteurs d'essais en base, limite par email et poste, plafond par email, changement de mot de passe limité et tracé | service des essais de connexion, listes (cases cochées) | ≤ #125 | R |
| Neuf pratiques du lot 4C (IPv6 par /64, RLS sur toutes les tables par énumération, clés étrangères composées, démarrage refusé, règles Semgrep figées, numéros fictifs réservés, même réponse à la création d'un compte, durée du mot de passe provisoire, limite de débit et compte limité par service) | listes de contrôle de la source : **cases non cochées** | ≤ #125 | **8** (décision 3) |
| Schéma exact de l'API : propriétés d'une réponse obligatoires, liste fermée, valeur hors liste refusée en 400, vraies réponses validées contre le schéma | `backend/config/openapi.py`, `tests/test_openapi.py`, `docs/architecture.md` | #121 | R (inchangé) ; « aucun schéma à la fois saisie et réponse » et « schéma produit une fois par processus de test » : à recomparer, pas retrouvés en texte |
| Contrat entre deux services par exemples JSON, lus par les deux suites de tests, jamais sauté | exemples JSON du contrat, tests de contrat des deux services | ≤ #125 | R (inchangé) |
| Donnée envoyée au service distant contrôlée avant l'envoi, puis à nouveau par le service qui la reçoit | `docs/securite.md` | #128 | R (pont) |
| Refus tracés au journal sans le texte refusé, limités par utilisateur | services, modèle du journal | #115 | R |
| Consultation d'une fiche tracée ; **une liste n'est pas une consultation** | service des clients, `docs/architecture.md` | ≤ #125 | R ; **ligne du lot 4C corrigée** : elle disait « listes comprises », déjà faux au `41e5cc5` |
| Un texte placé dans une adresse part dans les journaux des serveurs et des outils | `docs/securite.md` | ≤ #125 | R ; le raccourci de la source qui le fait encore : N |
| Skill de lancement de la démo, en squelette : comptage par `psql`, mot de passe tapé par le membre, jamais `docker compose down -v`, diagnostic d'une connexion qui échoue ; vérifier que tout est arrêté (conteneurs, ports, mémoire), sans arrêter le processus d'une autre session ni les bases des tests | `lancer-la-demo` | #129, #139 | R (décision 3 de la section 11) ; conteneurs, ports et mémoire : repères |
| Points à valider : tableau « ce que le code applique en attendant », avec fichiers, migration et version à reprendre si la réponse diffère | document des points à valider | #134, #142 à #144 | R (le kit a le principe ; forme à comparer) |
| Reprise d'un logiciel existant : défauts de l'ancien logiciel à ne pas reproduire, datés, avec fichier, fonction et case qui les traite ; constat erroné corrigé et daté | inventaire du logiciel repris | #134, #142 à #144 | R (module « reprise ») |
| Décisions de produit, transposition des écrans, contenu des points à valider | documents du produit | #132 à #134, #142 à #144 | N : métier |
| Cases de l'arriéré interne (découper un fichier, mettre en commun une vérification, refaire une mesure, relancer la CI d'office) | `docs/listes-de-controle.md` | #139 à #149 | N : arriéré propre (comme au 4C) |

#### Lot 5E : interface et veille (ex-4C)

| Pratique | Source | PR | Code |
|---|---|---|---|
| Un seul cas de refus de session ; liste fermée des erreurs, `switch` exhaustif | client de l'API | ≤ #125 | R (inchangé) |
| Chargement par un hook commun : réponse dépassée ignorée, « Réessayer », refus de session relancé une fois, contenu gardé, résultat d'une action sans relecture | `useScreenRequest.ts` | ≤ #125, #128 | R (complété depuis le 4C) |
| Une seule `Page` ; le titre `h1` reçoit le focus après un changement de page ; titre de l'onglet sans nom, masqué pendant la reconnexion ; `ui/` n'importe ni le cadre ni les modules | `ui/Page.tsx`, `ecrire-du-typescript` | ≤ #125, #128 | R |
| Fenêtre commune (focus piégé, page inerte, Échap ; une confirmation ne se ferme pas au clic à côté) ; liste de choix simple en `<select>` natif | `ui/Dialog.tsx`, `concevoir-un-ecran` section 4, `ecrire-du-typescript` | #128, #133 | R |
| Formulaires : libellé, aide et erreur reliés au champ à un seul endroit ; messages sous les champs, focus sur la première erreur ; un refus ne vide jamais la saisie ; une seule zone `role="status"` | `ui/FieldFrame.tsx`, `ui/formFeedback.ts`, `docs/architecture.md` | #132, #133 | R |
| Confirmation avant de quitter une saisie modifiée ; aucune saisie gardée dans le navigateur | `ui/LeaveConfirmation.tsx` | #132 | R |
| Saisie gérée par des fonctions pures testées par Vitest ; montant réaffiché avant envoi et refusé plutôt que deviné ; date incomplète refusée avant l'appel ; montants et dates mis en forme sans conversion en nombre | `ui/format.ts`, `docs/architecture.md` | #132, #133 | R |
| Actions : la version affichée est envoyée ; une lecture partie avant l'action et arrivée après est ignorée ; conflit : la saisie est gardée et les champs changés des deux côtés signalés | `docs/architecture.md` | #128, #132 | R (point « recomparer la #128 » du lot 4B, clos ici) |
| Recherche gardée dans l'état de l'écran, jamais dans l'adresse de la page ; identifiant vérifié avant l'appel ; longueur maximale lue dans le schéma généré ; avertissement avant la fin de la session (WCAG 2.2.1) ; `aria-busy` pendant une demande | module des clients, avertissement de session, skills | ≤ #125 | R (inchangé) |
| Adresses de l'API construites par chaque module ; dépendances permises entre dossiers | ligne du lot 4C | ≤ #125 | à recomparer : pas retrouvées en texte |
| « Réduire les animations » arrête tout, fondus compris | `concevoir-un-ecran`, feuille de style | ≤ #125 | R |
| Fausse API des tests d'écran : typée par les types générés, pannes programmées (500, 401, 403), réponses retenues ; aides communes des vérifications d'écran | `e2e/fakeApi.ts`, `e2e/screens.ts` | ≤ #125, #128, #132, #133 | R |
| Horloge simulée : attendre la réponse qui programme le délai avant d'avancer l'horloge ; échec qui ne se reproduit pas seul : relancer sous charge (`--repeat-each`), jamais de nouvelles tentatives automatiques | `verifier-dans-l-application`, sections 3 et 4 | #138, #139 | R |
| Veille : transcription locale hors ligne, PyAV (poste seulement), Pillow 13.0.0 ou plus, `lecteur-web` pour recueillir les faits | `revue-des-ressources`, `docs/outils.md` | ≤ #125, #139 | R (laissé par le lot 4B) |
| Choix visuels propres au produit | `concevoir-un-ecran`, `docs/architecture.md` | — | N : goûts propres (comme au 4C) |

### Couverture des fichiers

Contrôle fait par script : chacun des 75 fichiers de pratiques changés entre
`41e5cc5` et `08c8731` a au moins une ligne ci-dessus.

| Fichiers de la source | Lots |
|---|---|
| hooks `hook_support`, `pr_followup`, `pr_followup_guard`, `push_guard`, `push_guard_commands`, `stack_guard`, `turn_guard`, `welcome`, `project_guard`, `skill_reminder`, et `settings.json` ; tests `guard_helpers`, `test_pr_followup_guard`, `test_project_guard`, `test_skill_reminder`, `test_stack_guard`, `test_turn_guard`, `test_turn_guard_report`, `test_welcome` | 5C (`test_skill_descriptions` : 5A) |
| scripts d'archivage (11) ; tests `test_export_conversations`, `test_measure_reads`, `test_merge_archives`, `test_redaction`, `test_stack_check`, `test_stack_status` | 5B |
| `SKILL.md` (17) | descriptions : 5A ; corps : 5A (`preparer-une-modification`, `corriger-un-bug`, `revue-des-ressources`), 5B (`archiver-les-conversations`, `completer-une-pr-empilee`, `preparer-la-pr`), 5C (`accueillir-un-membre`, `travailler-en-mode-booste`, `avancer-en-express`), 5D (`ecrire-des-tests`, `lancer-la-demo`, `modeliser-les-donnees`), 5E (`concevoir-un-ecran`, `ecrire-du-typescript`, `verifier-dans-l-application`) ; `relire-une-pr`, `relecture-structurelle` : description seule |
| `CLAUDE.md`, `README.md`, `.gitattributes`, `.pre-commit-config.yaml` | 5A, 5B, 5C |
| documents de méthode : index, plan et décisions, guide Git, guide-prompting, outils, page d'accueil, questions ouvertes, sécurité, journal des problèmes, audit des jetons | 5A à 5E ; journal : ses leçons sont dans les lignes des skills, ses entrées sont l'histoire propre de la source (N) ; questions ouvertes : N (durée des tests, propre) |
| documents du projet : architecture, listes de contrôle, décisions de produit, et quatre documents nommés d'après le projet d'origine (transposition des écrans, inventaire du logiciel repris, points à valider, deux plans du mode boosté) | 5C, 5D, 5E |

### Contrôle « le kit ne devance pas la source »

- Les six points de la section 8 sont toujours absents de la source au
  `08c8731` (Remote Control automatisé ; étapes configurables ; leçons
  « appelants » hors mode boosté ; seconde branche « à reposer », encore écrite
  dans son `stack_status.py` ; cases de la réservation ; CI indisponible, sa #122
  encore en préparation) : ils y restent.
- Les règles que la source a retirées depuis `41e5cc5` et que le kit contient
  encore sont les lignes **R−** (présence dans le kit vérifiée par `git grep`) :
  chacune se retire dans le lot qui la porte.
- Les neuf pratiques du lot 4C qui ne sont que des cases non cochées dans la
  source passent en section 8 (décision 3).

### Découpage en lots d'écriture

Dans cet ordre, chacun dans sa conversation et sa PR de ce dépôt, empilées :

1. **5A tronc commun** (index, descriptions des skills, guide-prompting, page
   d'accueil, recherche ciblée) : les autres lots s'appuient sur l'index.
2. **5B PR empilées, conversations et jetons** (scripts et skills) : avant les
   hooks, qui importent `branch_copies.py` et dont un test lit les cases montrées
   par les skills.
3. **5C garde-fous et mode boosté** (hooks, `settings.json`, `CLAUDE.md`).
4. **5D backend, pont, données personnelles** (ex-4C).
5. **5E interface et veille** (ex-4C).

Avant chaque lot : recomparer ses fichiers avec le haut de la pile de la source à
ce moment-là (décision 4 ; ses #149 et #150 sont les plus récentes).

### Limites de cet inventaire

- Le code a été lu par ses en-têtes et ses définitions (`measure_reads.py`,
  `merge_archives.py`, `branch_copies.py`, corps de `push_guard.py`) : lecture
  complète à l'écriture de chaque lot.
- Les lignes « ≤ #125 » ne sont pas attribuées une à une à leur PR.
- Aucun test lancé ; la comparaison du code du kit ligne à ligne se fait à
  l'écriture (section 9, scénario 7).
