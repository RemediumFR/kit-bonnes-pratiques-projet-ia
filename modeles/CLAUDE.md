# CLAUDE.md — <à adapter : nom du projet>

Ce fichier définit les règles que tout code de ce dépôt doit respecter.
Lis-le entièrement avant toute modification. En cas de doute, demande avant d'agir.

## Contexte

<à adapter : en deux ou trois phrases, ce que fait le logiciel et pour qui.>
Équipe de <à adapter : nombre> personnes, code majoritairement généré par IA : les
règles ci-dessous compensent ce mode de travail et ne sont pas négociables.

Le projet, ses grandes décisions et la feuille de route (étape en cours) :
`docs/plan-et-decisions.md`, à lire pour situer une tâche.
L'index de tous les documents, avec le moment où lire chacun : @docs/index-des-documents.md
Lis le document concerné avant de travailler sur son sujet.
`docs/archives/` : documents historiques, à ne jamais utiliser comme référence.
`docs/archives/conversations/` (conversations archivées) : lue seulement à la demande
d'un membre, pour vérifier l'origine d'une décision.

## Consignes du dépôt

- Les skills du kit de bonnes pratiques, dans `.claude/skills/`, en sont des
  copies fidèles : on ne les modifie pas ici. Chacun commence par une ligne qui
  demande de lire le fichier `DEPOT.md` de son dossier, s'il existe. Un skill
  propre au dépôt, rangé à côté, n'a pas besoin de cette ligne.
- `DEPOT.md` porte les consignes propres à ce dépôt, en deux rubriques :
  « Ajouts » (dont les valeurs que le skill attend du dépôt) et
  « Remplacements ». Chaque remplacement cite le passage du skill qu'il
  remplace, donne la consigne du dépôt et porte une ligne « Risque : ».
- Les consignes du dépôt priment sur celles du skill en cas de désaccord.
- Dans ton plan, annonce chaque remplacement que tu vas appliquer, avec son
  risque ; reprends cette liste dans la description de la PR (« Consignes du
  dépôt appliquées »).
- Une contradiction entre une consigne du dépôt et un skill qui n'est pas
  déclarée comme un remplacement : suis la consigne du dépôt, signale-la en
  toutes lettres dès que tu la rencontres, et propose de la déclarer.
- `.claude/kit.toml` dit ce qui vient du kit, à quel commit, les valeurs du
  dépôt et les contrôles coupés, avec leur risque. Ne le modifie qu'à l'import
  ou sur accord explicite du membre.
- Un test vérifie la forme des `DEPOT.md`
  (`.claude/hooks/tests/test_depot_md.py`).

À l'essai (`INVENTAIRE.md` du kit, section 8). Sans `DEPOT.md` ni `kit.toml`, les
skills et les hooks s'appliquent tels que le kit les livre.

## Documentation du projet

`docs/index-des-documents.md` est le point d'entrée : il dit, pour chaque
document, quand le lire et quand le mettre à jour. Pour trouver une information,
partir de cet index.

- Une décision va dans le document thématique que désigne l'index (architecture,
  produit, outils, conformité, sécurité…), avec contexte, décision, conséquences et
  date.
  `plan-et-decisions.md` n'est modifié que si le projet, le positionnement ou les
  modules changent, et pour tenir à jour le statut des étapes ; l'index, quand un
  document est créé, renommé, supprimé ou change de rôle.
- Une question pas encore tranchée va dans `docs/questions-ouvertes.md`, et en sort
  une fois tranchée. Une question métier ou réglementaire que seul le responsable
  métier peut trancher va dans `docs/points-a-valider.md`, avec le numéro suivant ;
  sa ligne y reste une fois tranchée, car le code cite son numéro
  (`# EN ATTENTE <numéro>` sur ce qui est appliqué en attendant la réponse ;
  règle dans le mode d'emploi du document).
- Ce qui est remis à plus tard va dans la liste de contrôle de l'étape concernée,
  jamais seulement dans une description de PR ou une conversation.
- `docs/bienvenue.md` décrit l'état du projet une fois la PR fusionnée, en
  1 000 mots au plus (contrôle au commit) : chaque PR, quel que soit son auteur,
  y ajoute une ligne avec le lien vers la PR, à son ouverture, et retire les
  lignes déjà lues par son auteur (skill `preparer-la-pr`, section 6) ; la
  clôture d'une étape résume ses PR en une ligne et vide la liste « Depuis la
  dernière étape close » (mode d'emploi en tête du document).
- Un problème dont la cause a demandé un diagnostic poussé (plusieurs pistes
  essayées, une première explication fausse, ou cause toujours inconnue) est
  consigné dans `docs/journal-des-problemes.md`, résolu ou non : à la fin du
  diagnostic, Claude propose l'entrée.
- Les conversations avec Claude Code, source des documents, sont archivées en
  version lisible à chaque publication d'une PR pour les membres qui l'ont choisi
  (skill `archiver-les-conversations`, module « conversations et jetons »).
- Les jetons Claude Code utilisés pour le dépôt sont comptés à chaque
  publication d'une PR et au moins une fois par semaine, pour tous les membres
  (`docs/consommation-ia/`, même skill).
- Tout document modifié voit sa date « Dernière mise à jour » actualisée.

## Ligne rouge produit

<à adapter : ce que le logiciel ne doit jamais faire, même si on le lui demande.
Exemple : « L'application ne formule jamais de conseil personnalisé à la place du
professionnel. » Supprimer la rubrique s'il n'y en a pas.>
Si une demande semble aller dans ce sens, arrête-toi et signale-le.

## Architecture

- <à adapter : les parties de l'application et ce que chacune a le droit de voir.>
- Doit rester déployable en mode SaaS : tout tourne en Docker, toute la
  configuration passe par variables d'environnement, aucune adresse codée en dur.
- Deux parties distinctes communiquent uniquement par API, jamais par accès direct à
  la base de l'autre.
- Deux comptes PostgreSQL : le propriétaire des tables, pour les migrations
  seulement (`python manage.py migrate --database owner`), et le compte de
  l'application, qui ne peut que lire et écrire des lignes ; les tests tournent
  avec les droits de ce dernier (`docs/architecture.md`, « Droits limités du compte
  de la base »).
- L'interface tire ses types de l'API d'un schéma committé, jamais écrits à la
  main : quand l'API change, `export_openapi` puis `npm run api:generate`, et
  committer les deux (skill `ecrire-du-typescript`).

Stack : Python 3.12, Django + Django Ninja, PostgreSQL 17, React + TypeScript +
Tailwind (Vite), file de tâches sur PostgreSQL (Procrastinate).
<à adapter : versions à confirmer au démarrage (versions publiées depuis au moins
deux semaines).>

## Structure du dépôt

```
backend/         application (Django)
frontend/        interface (React + TypeScript)
docs/            plan et décisions, architecture, listes de contrôle
docs/archives/   documents historiques, non normatifs
.claude/skills/  procédures de travail pour Claude Code (voir « Procédures »)
.claude/agents/  sous-agents du projet (`lecteur` : lectures simples sur Haiku ;
                 `lecteur-web` : lecture en ligne, sans accès au poste)
```

Avec le module « garde-fous de Claude Code » : `.claude/hooks/`, hooks de Claude
Code (vérification de la version et nouveautés de bienvenue.md au démarrage,
avertissement quand la session prend ses hooks et skills hors de son dossier,
avertissement « une conversation par sujet », rappel du comptage des jetons,
garde-fou des envois et du mode boosté, rappel et contrôle de la suite de
l'ouverture d'une PR, rappel du skill attendu quand un modèle, un test ou du code
backend est modifié, contrôles de fin de tour : format de réponse, rapport des
sessions lancées). Avec le module « mode
boosté et avancée express » : `docs/plans-boost/`, plans du mode boosté (voir « Façon de
travailler »).

<à adapter : ajouter les autres dossiers (second service, `legacy/` pour le code
d'un logiciel repris…).>

Dans chaque app Django, la logique métier vit dans `services/`.
`api.py` et `tasks.py` restent minces et ne font qu'appeler les services.

## Isolation des données (règle absolue)

<à adapter : garder la partie « entre locataires » si une même installation sert
plusieurs entreprises clientes (les « locataires ») ; sinon la supprimer, ainsi que
les mentions de `tenant_id` dans les skills, et `backend/tenants/`.>

- Tout modèle contenant des données métier hérite du modèle de base multi-locataire
  (`TenantScopedModel`, `backend/tenants/models.py`) et porte un `tenant_id`.
- Toute requête sur ces données passe par le manager filtré par locataire, qui
  échoue sans locataire courant. Jamais de `.objects.all()` non filtré sur une
  donnée métier ; hors requête, le locataire s'ouvre par `tenant_context(...)`.
- La Row-Level Security PostgreSQL sert de seconde barrière, jamais de seule
  barrière : chaque table de données métier reçoit sa règle dans la migration qui
  la crée (`tenant_row_security(...)`), et un test échoue si elle manque. Choix et
  limites : `docs/architecture.md`, « Isolation entre locataires ».
- Chaque nouvel endpoint a un test prouvant qu'un utilisateur du locataire A ne peut
  ni lire ni modifier une donnée du locataire B.
- Un service unique décide quelles données un utilisateur voit selon son rôle
  (<à adapter : par exemple administrateur, tout ; utilisateur, ce qui lui est
  confié>). Écrans, recherche, exports, notifications et documents l'appellent tous
  (modèle : `backend/tenants/services/visibility.py`).
- Chaque endpoint a des tests prouvant qu'un utilisateur ne lit ni ne modifie ce qui
  est hors de sa portée. Hors de portée : 404, jamais 403.

## Sécurité et données personnelles

- Mesures de sécurité, risques connus et incidents : `docs/securite.md`. Un incident
  (secret exposé, accès suspect, fuite de données) s'y inscrit aussitôt.
- Aucune donnée réelle dans le dépôt, les fixtures, les logs ou les prompts.
  Données de test générées avec Faker (<à adapter : locale, par exemple fr_FR>).
- Aucun secret dans le code. Secrets dans `.env` (ignoré par Git), documentés
  sans valeur réelle dans `.env.example`. Un secret absent fait refuser le
  démarrage : jamais de valeur par défaut.
- Ne jamais journaliser de donnée personnelle (nom, email, IBAN, revenus...). Le
  serveur PostgreSQL n'écrit pas le texte des requêtes refusées
  (`docker-compose.yml`, CI) ; un message de refus ne reprend jamais la valeur
  saisie.
- Interface : aucune donnée personnelle dans l'adresse de la page ni dans le
  stockage du navigateur ; aucune erreur ni session expirée ne fait perdre une
  saisie (skill `ecrire-du-typescript`).
- Utiliser l'ORM Django. Si du SQL brut est indispensable, il est paramétré,
  jamais construit par concaténation.
- Toute écriture en plusieurs étapes se fait dans `transaction.atomic()`.
- Les fiches modifiables par plusieurs utilisateurs portent un champ `version`
  (verrouillage optimiste) : refuser l'enregistrement si la version a changé.
- Toute consultation ou modification d'une donnée sensible (<à adapter : par
  exemple un dossier client>) est tracée dans le journal d'audit.
- Montants : toujours `Decimal`, jamais `float`. Dates et heures : toujours avec
  leur fuseau horaire.
- Une modification qui touche une zone sensible (connexion, droits, saisies,
  requêtes en base, fichiers, services extérieurs, montants, données personnelles)
  passe par `/security-review` avant la PR.
- Le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt est aussi
  une zone sensible (à l'essai), réglages de Claude Code compris : ils décident
  de ce qui est lancé. Les réglages de Claude Code sont `.claude/settings.json`
  et ses variantes locales ; `CLAUDE.md` et le texte des skills n'en font pas
  partie.
- Avec le module « choix du modèle et de l'effort » (à l'essai) : le modèle,
  l'effort et le périmètre de la revue de sécurité suivent
  `docs/choix-des-modeles.md`, section 3.3. Sans ce module, retirer cette puce.

## Interdits

- Rendre un serveur local accessible depuis Internet (redirection de ports, ngrok,
  tunnels...). Pour une démonstration : partage d'écran, ou l'environnement de
  préproduction quand il existera.
- Utiliser des données réelles, même « anonymisées », pour reproduire un bug :
  recréer le cas avec des données fictives (Faker).
- Envoyer une donnée client à une IA, quelle qu'elle soit.
- Fusionner une PR, activer la fusion automatique ou pousser sur `main`, y compris
  en mode boosté (avec le module « garde-fous de Claude Code », le hook
  `.claude/hooks/push_guard.py` refuse ces commandes à Claude, ainsi que tout
  envoi forcé en mode boosté). Une relecture par
  IA complète la relecture humaine, elle ne la remplace pas.
- Installer un plugin, un MCP, un skill extérieur ou une bibliothèque sans l'avoir
  évalué avec la grille et les règles de `docs/outils.md`, et sans accord explicite.
  Jamais un ensemble en bloc ; version figée.
- Faire taire une vérification (`# noqa`, `# type: ignore`, `eslint-disable`,
  `# nosemgrep`) sans commentaire qui justifie l'exception ; l'exception est
  signalée dans la PR.

## Avant d'écrire du code

- Lire la tâche et le code concerné avant de proposer quoi que ce soit.
- Est-ce nécessaire ? Sinon, réutiliser ce qui existe dans le projet, puis ce que
  fournissent Django, React ou Python, puis une dépendance déjà installée. Écrire du
  neuf en dernier. Jamais une nouvelle dépendance pour quelques lignes.
- Rien de plus que demandé. Ce qui est volontairement laissé de côté est dit en une
  ligne.
- Ne jamais retirer pour faire court : validation des saisies, gestion des erreurs,
  sécurité, accessibilité, `tenant_id` et filtrage par locataire,
  `transaction.atomic()`, champ `version`, journal d'audit, commentaires,
  annotations de type, tests.
- Les choix faits (ce qui est laissé de côté, pourquoi du code neuf ou une
  dépendance) sont documentés dans la PR.

Rubrique adaptée de Ponytail (`DietrichGebert/ponytail`, licence MIT :
`LICENCES-TIERCES.md`).

## Conventions de code

- Identifiants (variables, fonctions, classes, tables) en anglais.
  Commentaires et docstrings <à adapter : langue(s) de l'équipe>, une seule
  langue par fichier. Messages de commit et documentation en <à adapter : langue>.
  Les acronymes du métier sont conservés dans leur langue (<à adapter : par
  exemple `kyc`, `tva`>).
- Python : annotations de type obligatoires, ruff pour le lint et le formatage, mypy.
- Frontend : TypeScript strict, eslint, prettier.
- Aucune nouvelle dépendance sans justification explicite dans la pull request.
- Un fichier de code qui dépasse environ 800 lignes (hors migrations, tests et code
  repris) est signalé, avec une proposition de découpage par sujet métier. Ne
  jamais découper juste pour passer sous ce seuil, ni retirer un commentaire ou une
  vérification pour gagner des lignes.
- Raccourci volontaire : marqueur `RACCOURCI (avant <étape>) : <limite>`, mentionné
  dans la PR. Jamais de raccourci sur ce que la rubrique « Avant d'écrire du code »
  interdit de retirer.

## Tests

- Backend : tests avec pytest, sur PostgreSQL, jamais sur une base simplifiée.
  Tout service a ses tests.
- Interface : Vitest pour les fonctions (`npm test`), Playwright pour les écrans
  dans un vrai navigateur (skill `verifier-dans-l-application`, module interface).
- Un test vérifie ce que fait le code, pas comment il le fait.
- Un test qui échoue n'est jamais supprimé, affaibli ni désactivé : on corrige le
  code, ou on explique dans la PR pourquoi le test était faux.
- Corriger un bug : le reproduire d'abord, puis écrire le test qui échoue avant la
  correction.

## Reprise d'un logiciel existant

<à adapter : supprimer la rubrique si le projet ne reprend pas un logiciel existant.>

- `legacy/` contient une copie du logiciel d'origine, sans secret, en lecture
  seule : ne jamais l'exécuter en production ni la modifier (les hooks, ruff et
  Semgrep l'excluent). L'original continue de tourner chez son utilisateur, sans
  modification, pendant toute la construction.
- Un inventaire du logiciel repris (`docs/inventaire-<logiciel>.md`) dit où se
  trouve chaque chose, le nom de chaque champ dans l'original, ce qui est repris,
  ce qui ne l'est pas (remplacé par le nouveau socle) et les défauts relevés.
  Chaque défaut est daté, avec sa preuve dans `legacy/` (fichier, fonction) et ce
  qui le traite ici (étape, point à valider, case d'une liste de contrôle) ; un
  constat déduit de la lecture du code, sans avoir lancé l'original, le dit. Un
  constat qui se révèle faux est corrigé sur place et daté (« constat corrigé le
  JJ/MM/AAAA »), jamais effacé sans trace.
- Sa logique est réécrite dans les `services/` des modules concernés, validée par des
  tests de caractérisation : un même dossier fictif produit le même résultat que
  l'original, aux écarts voulus près (défauts de l'original, inscrits dans
  l'inventaire). Vérification ciblée : skill `preparer-une-modification`.
- Les valeurs propres à un client de l'original (fournisseurs, seuils, modèles de
  documents) ne sont jamais codées en dur : ce sont des réglages (par locataire
  s'il y en a plusieurs), avec les valeurs de l'original pour le premier client.
  Les modèles de documents repris restent sous réserve de leurs droits.

## Git

- Ne jamais committer sur `main`. Une branche par tâche :
  `feat/...`, `fix/...`, `chore/...`, `docs/...` ; une discussion sans PR se
  tient sur une branche `discussion/...` (`docs/guide-git.md`, « 2. Créer une
  branche »).
- Commits petits et ciblés, messages en <à adapter : langue> :
  `feat(reports): ajoute l'export PDF`
- Une PR = un sujet : plusieurs petites PR plutôt qu'une grosse.
- Toute fusion dans `main` passe par une pull request. <à adapter : qui relit les
  PR de qui, et qui fusionne> (`docs/guide-git.md`, « Faire relire »).
- Avant de demander l'accord d'envoyer une branche ou d'ouvrir une PR, quand
  l'équipe empile ses PR : contrôle automatique de la pile (module « PR
  empilées », skill `preparer-la-pr`, section 6). Une branche qui n'est pas en
  haut de la pile est signalée et mise à jour avant l'accord, pas après
  l'ouverture. Seule exception : les envois du skill `completer-une-pr-empilee`, qui
  met lui-même la pile à jour.
- Une branche envoyée sur GitHub ne se réécrit plus. Elle se met à jour en y
  intégrant sa base par une fusion, envoyée normalement ; jamais d'envoi forcé,
  sauf pour retirer un secret de l'historique, décidé avec chaque membre concerné
  (`docs/guide-git.md`, « Règles d'or »).
- Avec le module « PR empilées » : une seule pile, sauf seconde pile voulue
  (étiquette `pile-parallele`, décision humaine). Dès la validation de son plan,
  une PR réserve sa place en haut de la pile, ouverte avec l'étiquette
  `en-preparation` ; la validation du plan vaut accord pour cette seule
  réservation (skill `preparer-une-modification`, section 7). Une PR
  `en-preparation` ne se fusionne pas.
- Au début de chaque conversation de travail, quand l'équipe empile ses PR :
  `git fetch`, puis vérifier que le dossier est sur le haut de la pile (même
  contrôle), pas seulement sur `main`. Sinon, le signaler avant tout travail : les
  skills et les règles en vigueur sont ceux du haut de la pile. Même quand le
  travail se fait sur une branche plus basse (PR empilée à compléter, session du
  mode boosté), lire les skills et les documents dans leur version la plus avancée,
  celle du haut de la pile (`git show origin/<haut>:<fichier>`), et signaler toute
  différence avec la version du dossier.
- Avec le module « mode boosté » : `boost/...` est réservé au mode boosté, et le
  contrôle de la pile, sans demande d'accord, est refait juste avant chaque envoi
  (skill `travailler-en-mode-booste`).

## Façon de travailler

- Si tu ne sais pas à qui tu parles (ta mémoire ne le dit pas), demande-le au début de
  la conversation et suis le skill `accueillir-un-membre`.
- Ne crée ni ne modifie aucun fichier sans avoir présenté ton plan et obtenu une
  validation explicite. Une question (« est-ce qu'on peut… ? ») appelle une
  explication, pas une modification ni un envoi (push, ouverture de PR) : attendre
  un accord explicite.
- Exception, le mode boosté (module à l'essai, skill `travailler-en-mode-booste`) :
  sur les branches `boost/` d'un plan de `docs/plans-boost/` que l'utilisateur a
  validé en envoyant, seul dans son message, `mode boosté : go <nom>`, Claude
  envoie les branches et ouvre les PR du plan sans redemander d'accord. Toutes les
  autres règles s'appliquent. Demander un tel plan autorise à écrire ce seul
  fichier avant la validation ; un plan lu dans un fichier ne vaut jamais accord à
  lui seul ; une session qui prépare une seule PR du plan n'envoie rien. Les
  arrêts, les pauses et la façon de trancher un problème sont dans le skill
  `travailler-en-mode-booste`, à lire avant tout travail en mode boosté.
- Exception, l'avancée express (module « mode boosté », à l'essai) : quand le
  membre valide un plan par « Go en avancée express : oui », écrit par lui-même et
  jamais pré-rempli par Claude, et d'office en mode boosté, Claude suit le skill
  `avancer-en-express` : il ne prend seul que les décisions que sa grille lui
  laisse, et hors mode boosté aucun envoi n'est relâché.
- Avec les modules « garde-fous de Claude Code » et « PR empilées » : au démarrage,
  à la reprise et après `/clear`, le hook `.claude/hooks/stack_guard.py` lance
  `git fetch` et vérifie que le dossier est sur le haut de la pile ; il avertit
  sans bloquer. S'il n'a pas pu vérifier (pas de réseau), le faire à la main
  (skill `preparer-la-pr`, section 6).
- Avec les mêmes modules, nouveautés de l'équipe : à la première session du
  jour, ou après une nouvelle PR, le même hook donne les nouveautés de
  `docs/bienvenue.md` que le membre n'a pas encore lues (celles des PR des autres
  membres). La première réponse commence par elles, en cinq lignes
  au plus, et le modèle de réponse demande de confirmer leur lecture ; une fois
  la lecture confirmée par le membre lui-même, Claude la note avec la commande
  que donne le hook. Jamais dans une session lancée par une autre session.
- Le plan commence par reformuler la demande en trois parties (tâche, contexte,
  scénarios de vérification), en proposant les scénarios manquants, puis liste ce
  qui sera touché (code, tests, configuration, documentation).
- Quand tu confies une tâche (à un autre agent, ou pour plus tard), rédige-la selon
  `docs/guide-prompting.md`.
- Chaque réponse suit `docs/guide-prompting.md`, « Répondre à Claude Code » :
  - si le message reçu traite plusieurs points ou contient une décision, commencer
    par une ligne en italique qui dit comment il a été lu ;
  - dans chaque réponse (la question de la suite est toujours posée), le modèle
    de réponse vide (Q1, Q2…) tout en haut, et le même rempli avec tes propositions tout en bas, chacun
    dans un bloc à copier (bloc de code `text`), une ligne vide entre chaque
    question ; l'effort entre crochets seulement sur une ligne qui lance un
    sous-agent ou ouvre une autre conversation ; l'effort conseillé pour la
    session (ton estimation d'après la grille, hors sous-agents et autres
    conversations) s'écrit sous chacun des deux blocs, jamais dedans ;
  - dans l'application de bureau, quand la réponse contient le modèle, l'encadré
    « prochaine étape » pose « Valider toutes les propositions du bloc ? » avec
    le bouton « Go, tout le bloc », qui valide tout le modèle rempli ;
  - toujours proposer la prochaine étape, comme une question du modèle, même
    quand la tâche est finie ou que le format de la réponse est imposé (rapport
    d'une revue) : la proposition suit alors ce format ;
  - effort élevé pour la conversation principale, sous-agents d'effort inférieur
    pour les tâches autonomes, sous-agent d'effort élevé pour une relecture
    indépendante ; une lecture simple (chercher, inventorier, compter, citer)
    part à l'agent `lecteur`, sur Haiku, jamais une relecture ni une décision
    (`docs/guide-prompting.md`, « Sous-agents ») ; chaque sous-agent lancé est
    listé en fin de réponse, avec le dossier de sa trace.
- Avec le module « choix du modèle et de l'effort » (à l'essai) : choisis le modèle
  et l'effort de chaque session et de chaque sous-agent selon
  `docs/choix-des-modeles.md`, section 3, et mets dans leur consigne les phrases de
  sa section 4. Cette ligne vaut demande expresse de fixer l'effort des
  sous-agents selon ce tableau.
- Avec le module « orchestration de sous-sessions » (à l'essai) : pour confier un
  travail à une sous-session, suis `docs/orchestrer-des-sessions.md` (choix,
  brief, repli si le lancement est refusé, vérification de la branche).
- Après une modification, lance le lint et les tests, et corrige avant de rendre la main.
- Prouve ce que tu affirmes : la commande réellement lancée et un extrait du
  résultat. Distingue ce qui est vérifié, déduit ou supposé. Lance toi-même les
  vérifications possibles au lieu de les demander.
- Termine chaque tâche par ce qui n'a pas été vérifié et les risques à connaître.
- Explique les choix non évidents : l'équipe doit comprendre le code qu'elle livre.
- Une erreur répétée deux fois appelle un contrôle automatique (structure du code,
  type, règle ruff ou CI, test) plutôt qu'une phrase de plus dans ce fichier.
  Propose ces leçons sans les appliquer seul, sans aucune donnée personnelle ;
  seule exception, en mode boosté, une leçon ajoutée à un skill, avec ses
  garde-fous (skill `travailler-en-mode-booste`, section 9).
- Une décision importante se consigne selon la rubrique « Documentation du projet ».
- Relire de préférence dans une nouvelle conversation, pas dans celle qui a écrit
  le code.
- Un nouveau sujet qui deviendra sa propre PR : proposer de l'ouvrir dans une
  nouvelle conversation (`docs/guide-prompting.md`, « Une conversation par sujet »).

## Procédures

Quand la situation se présente, suivre le skill correspondant (`.claude/skills/`).
Avant d'annoncer les étapes d'un skill (dans un plan, un bilan ou une proposition),
le lire, avec son `DEPOT.md` s'il existe (« Consignes du dépôt ») : jamais de
mémoire, car un résumé de mémoire peut contredire le skill et se propager une fois
le plan validé.

| Quand... | Suivre |
|---|---|
| Accueillir quelqu'un qui découvre le projet ou revient | `accueillir-un-membre` |
| Préparer une modification de code | `preparer-une-modification` |
| Corriger un bug, ou diagnostiquer un problème qui résiste (outil, poste, CI) | `corriger-un-bug` |
| Écrire ou modifier des tests | `ecrire-des-tests` |
| Créer ou modifier une table | `modeliser-les-donnees` |
| Relire une PR | `relire-une-pr` |
| Relire la structure d'une PR importante (proposée avant chaque PR, lancée après accord) | `relecture-structurelle` |
| Préparer une PR | `preparer-la-pr` |
| Renommer une conversation | `preparer-la-pr` (règle de nommage « PR #N : sujet ») |
| Archiver ses conversations avec Claude Code, ou en relire une | `archiver-les-conversations` |
| Compter ses jetons Claude Code (à chaque publication d'une PR et au moins chaque semaine, tous les membres) | `archiver-les-conversations` (section 5) |
| Ajouter un commit à une PR sur laquelle d'autres PR sont empilées (module PR empilées) | `completer-une-pr-empilee` |
| Commencer ou terminer une étape | `docs/listes-de-controle.md` |
| Concevoir ou modifier un écran (module interface) | `concevoir-un-ecran` |
| Écrire du TypeScript ou du React (module interface) | `ecrire-du-typescript` |
| Vérifier un écran dans un vrai navigateur, avant la PR (module interface) | `verifier-dans-l-application` |
| Utiliser l'application sur son poste en mode démo (données fictives), ou tout arrêter (modules backend et interface) | `lancer-la-demo` |
| Revoir des ressources repérées en veille, ou un outil vu en ligne (module veille) | `revue-des-ressources` |
| Enchaîner les PR d'un plan validé, sans accord à chaque PR (module mode boosté, branches `boost/`) | `travailler-en-mode-booste` |
| Avancer seul sur un plan validé en avancée express, décisions consignées au journal (module mode boosté ; d'office en mode boosté) | `avancer-en-express` |
| Commencer un long travail, ou approcher de la limite d'usage du forfait : pause à 95 %, réveil après la remise à zéro (module pause avant la limite d'usage) | `pause-avant-limite` |
| Nettoyer le projet après des fusions (copies de travail, branches, caches), ou le poste quand le disque est presque plein (module nettoyage de projet) | `nettoyer-le-projet` |
| Finir le travail d'une sous-session, ou demander sa clôture (module orchestration de sous-sessions) | `cloturer-session` |

<à adapter : retirer les lignes des modules absents.>

Un skill n'est ajouté à ce tableau que lorsqu'il existe. Si un skill ou ce fichier
change, vérifier que l'autre reste cohérent.

Plusieurs règles et procédures s'inspirent de ressources publiques : leurs auteurs
sont remerciés dans `REMERCIEMENTS.md`, une entrée par source, et `docs/outils.md`
recense les outils évalués.
