# Bonnes pratiques de développement avec Claude Code

Catalogue des pratiques mises au point sur un projet précédent : une application web
de gestion (Python, Django, PostgreSQL, React), plusieurs entreprises clientes dans
une même installation, des données personnelles, une équipe de trois personnes et un
code écrit en grande partie par Claude Code. Il sert de point de départ pour un
nouveau projet.

Dernière mise à jour : 06/12/2026.

## À savoir avant de lire

- **Statut.** Ces pratiques reflètent l'état du projet d'origine au 25/11/2026
  (son commit `08c8731`, `INVENTAIRE.md`, section 12). Ses pull requests jusqu'à la
  #65 sont fusionnées. Celles qui ont apporté les mises à jour 4 et 5 du kit (de
  la #66 à la #150) étaient encore ouvertes, sauf la #118 (fusionnée) et la #113
  (fermée sans fusion). La plupart de ces pratiques n'ont donc **pas encore été
  relues par un autre membre de l'équipe**. À considérer comme une base solide,
  mais pas encore éprouvée par une relecture humaine. Exceptions, à l'essai, nées
  hors du projet d'origine (`INVENTAIRE.md`, section 8) : les modules « pause avant
  la limite d'usage », « choix du modèle et de l'effort », « nettoyage de projet »
  et « orchestration de sous-sessions », le dépôt d'accueil et les images aux
  changements de plan de la revue de veille. Depuis le 29/11/2026, le kit
  rassemble les améliorations de tous les dépôts qui l'utilisent (`CLAUDE.md` du
  kit).
- **Mises à jour.** Ce catalogue couvre le tronc commun et tous les modules. La
  dernière mise à jour (la cinquième, en lots 5A à 5E : `INVENTAIRE.md`, sections
  10 et 12) a repris le tronc commun, les PR empilées, les conversations et les
  jetons, les garde-fous et le mode boosté, le backend, le pont et les données
  personnelles, puis l'interface et la veille. Ce que le kit fait autrement que
  ses sources, et ce qui y est à l'essai, est listé dans `INVENTAIRE.md`,
  section 8.
- **Tronc commun et modules.** Le tronc commun sert à tout projet. Les modules se
  prennent à la carte : backend, interface, plusieurs entreprises clientes, données
  personnelles, PR empilées, conversations et jetons, reprise d'un logiciel
  existant, garde-fous de Claude Code, mode boosté, veille, pause avant la limite
  d'usage, choix du modèle et de l'effort, nettoyage de projet, orchestration de
  sous-sessions (`README.md`). Hors des modèles de projet, le kit propose aussi un
  dépôt d'accueil pour le poste de chaque membre (`accueil/`).
- **Lecture.** Chaque pratique tient en une ou deux lignes. Entre parenthèses : le
  fichier du projet d'origine où elle est décrite en détail. Ces fichiers ne sont pas
  dans ce kit : il faudra les recréer, ou les adapter, dans le nouveau projet.
- **Phases.** Le projet d'origine suivait ces phases : prototype → MVP stress-testé →
  pré-commercialisation → pilote → déploiement → application de bureau. Sauf mention
  contraire, une pratique s'applique **dès le premier jour**.
- **Mots employés.**
  - *Skill* : procédure écrite pour Claude Code, rangée dans `.claude/skills/`, qu'il
    suit quand la situation se présente.
  - *Locataire* : une entreprise cliente parmi plusieurs dans une même
    installation. Les pratiques marquées
    « multi-locataire » ne servent que si le nouveau projet a ce besoin.
  - *CI* (intégration continue) : vérifications lancées automatiquement par GitHub à
    chaque pull request.
  - *Responsable métier* : la personne qui connaît le métier des utilisateurs et
    tranche les questions métier et réglementaires.
  - *Sous-agent* : un agent que Claude lance pour une tâche précise ; il ne sait que
    ce que Claude lui écrit, et rend un rapport.
  - *Sous-session* : une session que Claude lance depuis la conversation ; le
    membre la voit et peut lui répondre ; elle travaille dans sa copie de travail et
    finit par une branche (module « orchestration de sous-sessions »).

## Par où commencer dans un nouveau projet

1. Un `CLAUDE.md` court qui fixe les règles (sections 1, 5 et 7), avec le tableau des
   procédures « Quand… → Suivre ».
2. Les hooks avant commit et une CI minimale (section 9), qui grandit avec le code.
3. Les quatre skills les plus utiles : préparer une modification, corriger un bug,
   écrire des tests, préparer la PR (sections 1, 4 et 6).
4. Les documents de base : index des documents, page d'accueil, questions
   ouvertes, points à valider, journal des problèmes, listes de contrôle par phase
   (sections 2 et 10).
5. Le guide des demandes et des réponses (`docs/guide-prompting.md`) : c'est lui
   qui fixe la forme de chaque échange avec Claude (section 1).

---

## 1. Travailler avec Claude Code

- **Le plan avant tout.** Claude ne crée ni ne modifie aucun fichier sans avoir
  présenté son plan et obtenu un accord explicite. (`CLAUDE.md`, « Façon de
  travailler »)
- **Une question n'est pas un accord.** « Est-ce qu'on peut… ? » appelle une
  explication, pas une modification ni un envoi (push, ouverture de PR). Leçon tirée
  d'un `git push` lancé en réponse à une simple question. (`CLAUDE.md`)
- **La demande en trois parties** : la tâche, le contexte utile, les scénarios de
  vérification (ce qui doit être vrai pour que ce soit fini et juste). Claude
  reformule ces trois parties en tête de son plan et propose les scénarios
  manquants : un malentendu se voit avant la première ligne de code.
  (`docs/guide-prompting.md`)
- **Même méthode quand Claude confie une tâche** à un autre agent ou la note pour
  plus tard : le contexte doit se suffire à lui-même, sans aucune donnée réelle.
  (`docs/guide-prompting.md`)
- **Un plan au format fixe** : ce que j'ai compris, contexte utilisé, scénarios de
  vérification (et comment les vérifier), ce qui sera touché, choix (ce qui est
  laissé de côté et pourquoi), ce qui peut casser, raccourcis prévus, fichiers qui
  dépasseraient la taille limite. (skill `preparer-une-modification`)
- **Chercher plutôt que tout relire** : les questions ouvertes et les points à
  valider se cherchent par quelques mots-clés du sujet (`git grep`), et la
  recherche est citée dans le plan (« aucune question ouverte sur … »). Dans le
  projet d'origine, la consigne « toujours lire » ces deux documents n'était tenue
  que dans moins d'une conversation sur deux. (skill `preparer-une-modification`)
- **Lire avant de proposer** : le code concerné et le code voisin (pour en suivre les
  conventions), puis lister tout ce qui sera touché : appelants, tests, données de
  test, configuration, migrations, documentation. C'est le vrai périmètre de la
  tâche. À l'essai : avant de changer une visibilité ou des droits, noter la
  réponse actuelle de chaque appelant (liste vide, 400, 404) ; un choix sensible
  (verrou, filtre, droit, réponse d'erreur) s'écrit dans le plan tel que le code
  l'écrira. (skill `preparer-une-modification`)
- **Prouver ce qu'on affirme** : la commande réellement lancée et un extrait du
  résultat ; distinguer ce qui est vérifié, déduit ou supposé ; lancer soi-même les
  vérifications possibles au lieu de les demander. (`CLAUDE.md`)
- **Finir chaque tâche** par ce qui n'a pas été vérifié et les risques à connaître.
  (`CLAUDE.md`)
- **Expliquer les choix non évidents** : l'équipe doit comprendre le code qu'elle
  livre. Une bonne demande ne dispense pas de relire le plan, puis le code.
  (`CLAUDE.md`, `docs/guide-prompting.md`)
- **Lire un skill avant d'en annoncer les étapes**, jamais de mémoire : un résumé de
  mémoire peut contredire le skill et se propager une fois le plan validé (l'ordre
  des revues a été annoncé à l'envers). (`CLAUDE.md`, « Procédures »)
- **Une erreur répétée deux fois appelle un contrôle automatique** (structure du
  code, type, règle de lint, CI, test) plutôt qu'une phrase de plus dans
  `CLAUDE.md`. Claude propose la leçon sans l'appliquer seul. (`CLAUDE.md`)
- **Relire dans une nouvelle conversation**, pas dans celle qui a écrit le code :
  regard neuf. À défaut, dans un sous-agent de relecture indépendante, à effort
  élevé, qui ne partage pas le point de vue de la conversation. (`CLAUDE.md`, skill
  `relire-une-pr`, `docs/guide-prompting.md`)
- **Une ligne rouge produit écrite dans `CLAUDE.md`**, avec la consigne : « si une
  demande semble aller dans ce sens, arrête-toi et signale-le ». Dans le projet
  d'origine : jamais de conseil personnalisé à la place du professionnel.
  (`CLAUDE.md`, « Ligne rouge produit »)
- **Des règles que Claude lit lui-même**, sous une forme durable : `CLAUDE.md` court,
  skills dans `.claude/skills/`, listes de contrôle par phase, plutôt que des notes
  ponctuelles. Chaque règle dit à quelles phases elle s'applique.
- **Un tableau « Quand… → Suivre »** dans `CLAUDE.md` déclenche les skills. Un skill
  n'y figure que s'il existe ; si un skill ou `CLAUDE.md` change, vérifier que l'autre
  reste cohérent. (`CLAUDE.md`, « Procédures »)
- **La description d'un skill dit quand s'en servir** : elle commence par « À
  suivre quand… », en 300 caractères au plus, sans le nom du projet. Claude Code
  la charge dans chaque conversation et s'en sert pour choisir le skill à ouvrir.
  Un test vérifie cette forme (`.claude/hooks/tests/test_skill_descriptions.py`).
- **Accueillir un membre** (skill `accueillir-un-membre`) :
  - demander qui parle : prénom, aisance avec Git, le framework et Claude Code,
    préférence « l'essentiel » ou « le détail » ;
  - le retenir dans la mémoire de Claude sur le poste de la personne, jamais dans le
    dépôt ;
  - faire le point à partir de l'état réel (`git log`, `gh pr list`), pas d'un texte
    qui a pu vieillir ;
  - adapter le niveau : vocabulaire métier pour le responsable produit ; chaque terme
    expliqué pour un débutant ; résumé direct pour quelqu'un d'à l'aise ;
  - proposer une seule prochaine action, et au plus trois documents à lire.
- **Des explications simples** : termes techniques définis en une phrase, tableaux
  courts.

### Répondre à Claude, et ce que Claude met dans chaque réponse

Tout est décrit dans `docs/guide-prompting.md`, « Répondre à Claude Code ».

- **Une ligne en italique en tête de réponse** dit comment le message a été lu (ce
  qui est tranché, ce qui est une question, s'il y a un accord pour commencer), dès
  qu'il traite plusieurs points ou contient une décision.
- **Un modèle de réponse Q1, Q2…** dans chaque réponse, sans exception : vide tout
  en haut, rempli avec les propositions de Claude tout en bas, chacun dans un bloc
  à copier, une ligne vide entre les questions. Les étiquettes repartent de Q1 à
  chaque réponse. Le membre copie le bloc du bas, le corrige et l'envoie : les
  propositions y sont donc écrites au tutoiement (« corrige… », « lance… »),
  jamais à la première personne. Avec le module « garde-fous de Claude Code », un
  hook de fin de tour vérifie le modèle et fait corriger un oubli, une fois par
  tour.
- **La prochaine étape est toujours proposée**, comme une question du modèle, même
  quand la tâche est finie : quand rien ne reste à faire, elle propose de clore.
  Dans l'application de bureau, un bouton « Go, tout le bloc » valide toutes les
  propositions d'un clic.
- **Côté membre** : répondre par étiquette, numéroter ses propres points (1), 2)…),
  dire si c'est une question, une décision ou une instruction, donner l'ordre et les
  limites. C'est ce qui aide le plus Claude.
- **Une grille d'effort à quatre niveaux** (faible, moyen, élevé, extra), avec des
  exemples de tâches. L'effort entre crochets ne figure que sur une ligne qui confie
  un travail ailleurs (sous-agent, autre conversation) ; l'effort conseillé pour la
  session s'écrit sous le bloc, jamais dedans.

### Conversations, sous-agents et coût

- **Une conversation par sujet ou par PR**, titrée « PR #N : sujet » ; une nouvelle
  conversation au-delà d'environ 200 000 jetons de contexte.
  (`docs/guide-prompting.md`, skill `preparer-la-pr`)
- **Sous-agent, session liée ou nouvelle conversation** : un morceau de la tâche en
  cours part en sous-agent ; un autre sujet s'ouvre dans une nouvelle conversation ;
  une session liée est réservée à deux gros travaux sans fichier en commun, chacune
  dans son propre dossier de travail.
- **Le Remote Control suit les sessions lancées** : quand la conversation qui
  lance une session a le Remote Control, Claude l'active aussi sur la session
  lancée. L'application demande l'accord du membre, sauf s'il a autorisé l'outil
  dans ses réglages personnels (`permissions.allow`) ; activation refusée : le
  membre l'active à la main. Le lien n'est actif qu'à la fin du premier tour de
  la session lancée : la conversation l'active de nouveau à la première note de
  la session. (`docs/guide-prompting.md`)
- **Sous-agents** : le critère est le volume de lecture, pas l'effort. Jamais pour
  écrire le code d'une fonctionnalité ni pour ce qui demande tout le contexte ; une
  lecture simple (chercher, inventorier, compter, citer) part sur Haiku avec un
  agent du projet qui fixe le modèle (`lecteur`), jamais une relecture ni une
  décision ; une lecture en ligne part à un agent à part (`lecteur-web`), qui n'a
  que la lecture du web et aucun accès au poste : une page piégée ne peut rien lui
  faire faire ; une relecture indépendante part à effort élevé ; jamais deux
  sous-agents qui modifient les mêmes fichiers.
- **Résumer ou repartir** : à un moment clé (sujet terminé, PR ouverte, longue
  pause, gros contexte), une grille choisit entre continuer, résumer le contexte
  (`/compact`) ou repartir dans une nouvelle conversation. `/compact` est un
  dépannage au milieu d'une étape, suivi de la relecture du skill en cours.
  (`docs/guide-prompting.md`, « Résumer ou repartir »)
- **Pause avant la limite d'usage, à l'essai** (module né hors du projet
  d'origine) : au début d'un long travail et avant chaque étape lourde, Claude lit
  l'usage du forfait ; à 95 % ou plus, il ne commence pas une étape qui risque
  d'être coupée, s'arrête à un point stable et programme son réveil quelques
  minutes après la remise à zéro. Jamais d'usage supplémentaire payant. (skill
  `pause-avant-limite` du kit, absent du projet d'origine)
- **Choix du modèle et de l'effort, à l'essai** (module né hors du projet
  d'origine, d'un seul essai comparé) : Opus orchestre, implémente et rédige ;
  Fable conçoit (spécification, architecture), en effort Élevé plutôt qu'Extra ;
  Sonnet relit, Haiku lit. Avant la fusion, chaque branche est vérifiée par un
  autre modèle que celui qui l'a écrite, puis dans l'application : le compte rendu
  d'une session est exact mais incomplet. Prix datés, phrases de consigne par
  modèle et protocole d'un second essai. Depuis le 03/12/2026, la revue de
  sécurité y suit ce que le code protège, par niveau de risque, et ne lit que les
  fichiers sensibles : règle déduite, sans mesure. (`docs/choix-des-modeles.md`
  du kit, absent du projet d'origine)
- **Nettoyage du projet et du poste, à l'essai** (module né hors du projet
  d'origine) : inventaire en lecture seule d'abord (copies de travail, branches
  classées en fusionnées, contenu déjà dans la principale, identiques à leur copie
  distante, à garder ; sur demande, `Temp`, caches des outils, Docker), puis une
  seule question qui dit ce qui part, ce qui reste et ce qu'on perdrait. Suppression
  par liste nommée, jamais par règle ; rien de pris au travail d'une autre session ;
  Docker garde la place dans son disque virtuel jusqu'au compactage. (skill
  `nettoyer-le-projet` du kit, absent du projet d'origine)
- **Orchestration de sous-sessions, à l'essai** (module né hors du projet
  d'origine) : une livraison entière part dans une sous-session, sous une
  conversation d'orchestration qui ne code pas, au plus trois à la fois. Brief
  commun (branche de départ vérifiée, fichiers permis et interdits, décisions déjà
  prises, fin attendue) ; quand le lancement est refusé (membre à distance, autre
  dossier), repli sur un sous-agent ou sur un brief écrit dans un fichier ; une
  recette lourde dans le navigateur part en sous-agent ; clôture par un compte
  rendu, un commit et un seul message, l'archivage seulement avec l'accord du
  membre donné dans la session. (`docs/orchestrer-des-sessions.md` et skill
  `cloturer-session` du kit, absents du projet d'origine)
- **Le rapport d'un sous-agent est vérifié avant usage** et se termine par ses
  preuves (commandes, fichiers lus, extraits). Les sous-agents lancés sont listés en
  fin de réponse. Leur consigne est archivée : ni donnée réelle ni secret dedans.
- **Un registre des erreurs de méthode constatées** : date, erreur, ce qu'il fallait
  faire. À la deuxième de la même famille, un contrôle automatique.
  (`docs/guide-prompting.md`, « Erreurs de Claude constatées »)
- **Un chiffre affirmé se vérifie à sa source** : lire la colonne qui répond à la
  question posée (un coût n'est pas un nombre de jetons), citer le fichier et la
  colonne. Une répartition couvre tout, et la somme de ses parts égale le total.
- **Ouvrir chaque session dans le dépôt** : ailleurs, ni les règles, ni les skills,
  ni les hooks ne sont chargés. Constaté : le garde-fou d'envoi d'un dépôt ne
  s'applique pas depuis une session ouverte dans un autre dossier.
- **Un dépôt d'accueil par poste, à l'essai** (idée née hors du projet
  d'origine) : un dépôt personnel d'où l'on lit et compare ses dépôts et prépare
  ses demandes, sans jamais les modifier ; il dit quels outils du kit a chaque
  dépôt et dans quelle version, garde la documentation du poste, et range les
  outils personnels en une seule copie liée dans `~/.claude` (un skill personnel
  l'emporte sur celui du projet). (`accueil/` du kit, absent du projet
  d'origine)
- **Aucune PR depuis une branche au nom automatique** : la renommer dès le début, au
  nom de la future PR.

### Garde-fous de Claude Code et mode boosté (modules)

Modules « garde-fous de Claude Code » et « mode boosté et avancée express », ce
dernier à l'essai. Le détail, l'évaluation et les limites de chaque hook sont dans
`docs/outils.md`.

- **Un contrôle automatique plutôt qu'une phrase de plus** : des hooks de Claude
  Code (`.claude/hooks/`, réglage commun dans `.claude/settings.json`) avertissent
  quand la conversation change de branche ou franchit un palier de contexte,
  vérifient au démarrage que le dossier est sur le haut de la pile (et listent
  les autres branches à récupérer), avertissent quand la session prend ses hooks
  et skills dans une autre copie du dépôt dont `.claude/` diffère, rappellent le
  skill attendu quand Claude modifie un modèle, un test ou du code backend sans
  l'avoir ouvert, et refusent à Claude les envois vers `main` et les fusions, et
  en mode boosté les envois forcés.
- **La suite de l'ouverture d'une PR contrôlée** : un hook rappelle les étapes
  (renommage, archive, jetons, `docs/bienvenue.md`) et refuse le second envoi tant
  qu'une étape n'est ni faite ni reportée dans la description. Il juge le commit
  envoyé, ne compte que les commits de la branche elle-même, et ne lit que les
  cases visibles ; un test vérifie que chaque case montrée par un skill est
  acceptée.
- **Une session lancée rend son rapport** : un hook de fin de tour refuse une
  fois la fin du tour d'une session dont la consigne demande un rapport tant
  qu'il n'est pas parti ; un travail lancé au tour précédent et pas encore revenu
  vaut attente, sans contrôle.
- **Un hook de message avertit sans jamais bloquer ; un hook de garde bloque, y
  compris quand il est en panne** : le premier ne doit jamais empêcher de
  travailler, le second ne doit jamais laisser passer ce qu'il ne sait pas lire.
- **Un hook discret** : son état hors du dépôt, un petit fichier par conversation ;
  aucun réseau (sauf le `git fetch` du démarrage) ; son coût mesuré ; un
  déclenchement filtré aux seules commandes qui le concernent.
- **La forme simple** : exiger une seule forme de commande pour un envoi ou une
  ouverture de PR, et refuser tout le reste, plutôt que chasser les contournements
  un par un. Chaque revue de sécurité en trouvait de nouveaux.
- **Dire ce qu'un garde-fou ne couvre pas** : il protège des erreurs de Claude, pas
  d'une fraude ni des commandes lancées par un humain. Les trous connus sont
  écrits, avec leurs exemples.
- **Le mode boosté, à l'essai** : un plan écrit dans `docs/plans-boost/`, validé par
  une phrase envoyée seule dans son message ; des branches réservées (`boost/`) ;
  des causes d'arrêt écrites ; une pause fixée par le plan (5 PR par défaut) ; un plan figé par son
  empreinte ; une session par PR, qui prépare sans envoyer, relancée une fois
  d'office si elle s'arrête sans rapport ; la série complète des tests une seule
  fois, sur le dernier commit, pas relancée si la branche n'a pas changé. Le hook
  de garde en est la condition : sans lui, pas de mode boosté. (skill
  `travailler-en-mode-booste`)
- **L'avancée express, à l'essai** : sur un plan validé, Claude décide seul ce
  qu'une grille lui laisse, consigne chaque décision dans un journal, réversible,
  et présente tout le reste dans un seul message de fin. Aucun envoi n'est relâché.
  (skill `avancer-en-express`)

## 2. Documentation et décisions

- **Un seul point d'entrée, l'index des documents** (`docs/index-des-documents.md`),
  importé par `CLAUDE.md` : un tableau qui dit, pour chaque document, ce qu'il
  contient, **quand le lire** et **quand le mettre à jour**. Le projet et la feuille
  de route restent dans `docs/plan-et-decisions.md`, lu au besoin : séparés dans le
  projet d'origine, parce que Claude relit à chaque message ce qui est chargé dans
  la conversation, et plus c'est long, plus chaque échange coûte.
- **Une décision va dans son document thématique** (architecture, produit, outils,
  sécurité, conformité…), au format contexte / décision / conséquences / date. Les
  tableaux « Décision | Contexte | Conséquences » se relisent vite.
  (`docs/architecture.md`)
- **Les questions pas encore tranchées** ont leur document (sujet, avec qui, notes),
  et en sortent une fois tranchées, leur décision allant dans le document concerné.
  (`docs/questions-ouvertes.md`)
- **Les points à valider par le responsable métier** ont leur propre document
  (`docs/points-a-valider.md`) : un numéro par question, jamais réutilisé, avec le
  constat et une proposition. La proposition s'applique en attendant la réponse à
  trois conditions : le code est isolé et marqué `# EN ATTENTE <numéro>` ; un
  tableau dit ce qu'une autre réponse changerait ; la PR le signale. On s'arrête si
  la proposition touche une obligation réglementaire.
- **Une décision d'outil maison** (script, hook, contrôle) s'écrit comme les autres :
  contexte, décision, évaluation avec la grille, conséquences, « écarté, pourquoi »,
  et « non vérifié à la date de la décision ». (`docs/outils.md`)
- **Ce qui est remis à plus tard** va dans la liste de contrôle de l'étape concernée,
  jamais seulement dans une description de PR ou une conversation. (`CLAUDE.md`)
- **Une page d'accueil courte** (`docs/bienvenue.md`) qui décrit l'état du projet
  *une fois la PR fusionnée*. Chaque PR, quel que soit son auteur, y ajoute une
  ligne d'environ 40 mots, avec le lien vers la PR : jamais de récit, le détail est
  dans la PR et les documents. Ainsi chaque membre sait ce qu'ont fait les autres ;
  dans le même commit, l'auteur retire les lignes des autres membres qu'il a déjà
  lues (pensé pour deux membres : à trois ou plus, une ligne peut partir avant
  qu'un troisième l'ait lue ; limite connue, à revoir quand une équipe de trois
  utilisera le kit). 1 000 mots au plus : la règle « cinq minutes de lecture »
  n'était pas tenue dans le projet d'origine tant qu'elle n'était pas chiffrée. Au-delà, les plus
  anciennes lignes se regroupent par sujet et par auteur, les 5 plus récentes
  restant entières, et un contrôle au commit (`pre-commit`) refuse un fichier trop
  long. La clôture d'une étape résume ses PR en une ligne et vide la liste
  « Depuis la dernière étape close ». Son mode d'emploi est en commentaire, en
  tête du fichier. Avec les modules « garde-fous » et « PR empilées », le hook de
  démarrage donne à chaque membre les nouveautés qu'il n'a pas encore lues, une
  fois par jour ou par nouvelle PR ; Claude note sa lecture une fois que le
  membre l'a confirmée.
- **La ligne de la page d'accueil s'écrit à l'ouverture de la PR**, avec son vrai
  numéro : écrite plus tôt, elle n'a pas de numéro, et fait un conflit dès qu'une
  branche est mise à jour.
- **Un seul accord couvre toute la publication** : l'envoi, l'ouverture de la PR, le
  renommage de la conversation, l'archive, les jetons, la ligne de la page d'accueil
  et le second envoi. (skill `preparer-la-pr`, « Publication »)
- **Un journal des problèmes** (`docs/journal-des-problemes.md`) :
  - critère d'entrée : la complexité du diagnostic, pas la gravité (plusieurs pistes
    essayées, une première explication fausse, ou cause inconnue) ;
  - format : titre, date, statut (résolu, contourné, cause incertaine, ouvert),
    symptôme, contexte, pistes écartées avec leur preuve, cause (vérifié ou
    déduit), parade, comment le reconnaître, conversation d'origine ;
  - une explication contredite plus tard reste dans l'entrée, avec sa contre-preuve
    dans une mise à jour datée ; un problème qui revient appelle un contrôle
    automatique ;
  - Claude propose l'entrée à la fin du diagnostic ; la règle durable qui en découle
    va dans le document thématique, qui renvoie à l'entrée ;
  - le chercher avant de diagnostiquer : le problème est peut-être déjà connu.
- **Une date « Dernière mise à jour »** sur chaque document, actualisée à chaque
  modification.
- **Les suites non traitées d'une revue** deviennent des cases datées de la liste de
  l'étape concernée, avec leur origine. (`docs/listes-de-controle.md`)
- **Des archives non normatives** (`docs/archives/`) : jamais utilisées comme
  référence. `.claude/settings.json` interdit à Claude de les lire (`deny`), ou lui
  fait demander l'autorisation (`ask`) ; un fichier `.rgignore` les écarte aussi des
  recherches, qui y descendaient malgré les permissions (module « conversations et
  jetons »).
- **Archiver les conversations avec Claude Code** dans le dépôt, en version lisible,
  à chaque publication d'une PR, pour les membres qui le choisissent : ce sont la
  source des décisions (skill `archiver-les-conversations`) :
  - un script exporte messages et réponses, sans résultats de commandes ni contenu
    de fichiers, sous un nom de fichier stable (`<date>_<identifiant>.md`, titre
    en première ligne) ; il n'efface jamais un fichier ;
  - à chaque export, il retire les liens signés (accès temporaire à un fichier) et
    les mots d'une liste personnelle gardée hors du dépôt
    (`~/.claude/<projet>-mots-a-masquer.txt`), aussi sous leur forme « nom de
    fichier » (minuscules, sans accent, tirets) ;
  - jamais de correction à la main dans un export : le suivant l'écraserait ;
  - archive et comptage se font sur la branche de la PR publiée, même au milieu de
    la pile : un pilote de fusion Git, réglé une fois par poste, garde la version
    la plus complète quand les PR du dessus les intègrent (jamais de résolution à
    la main) ; sans lui, l'écriture est refusée ;
  - avant le commit : recherche de secrets (gitleaks), de données personnelles (par
    script : e-mails, téléphones, IBAN, civilités ; chaque valeur inconnue montrée
    au membre, une valeur fictive notée avec sa source), taille de moins de 500 Ko ;
  - commit à part : `docs: archive les conversations de <Prénom> jusqu'au <date>`.
- **Compter les jetons Claude Code** de chaque membre à chaque publication d'une PR
  (même skill, section 5) : un fichier CSV par membre, une ligne par conversation,
  branche, jour et modèle, donc un coût par PR, avec le prix de chaque jour relevé sur la
  page officielle des tarifs et daté (un changement de prix s'ajoute en nouvelle
  ligne). Réglage personnel conseillé : `"cleanupPeriodDays": 3650` dans
  `~/.claude/settings.json`, pour garder l'historique sur le poste. Une branche
  de copie de travail au nom automatique se renomme dès le début, pour que son
  coût soit compté sur sa PR. Un audit ponctuel suit une méthode écrite, sans
  publier les chiffres d'un autre projet ; un script mesure ce que Claude lit et
  à quel moment, et si le skill attendu a été ouvert, sans rien afficher d'une
  conversation.
  (`docs/outils.md`, « Comptage des jetons » ; `docs/consommation-ia/modele-audit.md`)
- **Le tableau « Équipe » du dépôt** ne contient que les rôles, les apports et à qui
  s'adresser. Le niveau et les préférences de chacun restent dans la mémoire locale
  de Claude.
- **Créditer ses sources** : chaque skill ou document inspiré d'une ressource
  publique la cite (« Idées réécrites avec nos mots ; merci à leurs auteurs »).

## 3. Git et pull requests

- **Jamais de commit sur `main`.** Hook `no-commit-to-branch` en attendant une
  protection côté GitHub (payante sur un dépôt privé). Ce hook n'empêche pas un
  envoi direct vers `main` : un hook Git `pre-push` le refuse aux humains, et un
  hook de Claude Code le refuse à Claude, avec les fusions (module « garde-fous de
  Claude Code »). (`docs/guide-git.md`, `docs/securite.md`, `docs/outils.md`)
- **Une branche par tâche**, préfixée `feat/`, `fix/`, `docs/`, `chore/`, `test/`,
  `refactor/`. Messages de commit au format `type(portée): ajoute …`.
  Noms de branches et de fichiers : minuscules, tirets, sans accents ni espaces,
  et jamais de donnée personnelle dans un nom de branche.
- **Une PR = un sujet** ; plusieurs petites PR plutôt qu'une grosse ; des commits
  petits et ciblés, à chaque étape qui fonctionne.
- **`git add` fichier par fichier**, `git status` avant chaque commit pour repérer
  un `.env` ou une archive.
- **Relire soi-même ce que Claude a écrit** (`git diff`), puis lancer l'application
  et tester à la main. Des tests qui passent ne remplacent pas une relecture.
- **Toute fusion passe par une PR.** Qui relit quoi et qui fusionne se décide par
  équipe, par écrit : la relecture par un autre membre est la règle par défaut ; un
  membre qui en a les compétences peut relire lui-même ses PR, dans leur ensemble.
  Une relecture par IA complète la relecture humaine, elle ne la remplace pas.
  Claude ne fusionne jamais et n'active jamais la fusion automatique.
  (`docs/guide-git.md`, « Faire relire » ; `CLAUDE.md`, « Interdits »)
- **Le relecteur fait un premier filtre métier** avant le responsable métier : un
  doute qu'il ne peut pas trancher devient un point à valider.
- **Une correction va dans la PR tant qu'elle n'est pas fusionnée** (une PR = un
  sujet) ; une fois le code dans `main`, une nouvelle PR `fix/`.
- **Une PR pas prête porte « [WIP] »** ; la CI est verte avant de demander la
  relecture.
- **CI indisponible** (panne, quota, facturation ; règle provisoire du projet
  d'origine, à valider) : une PR ne se fusionne qu'avec
  une preuve écrite dans la PR, soit un arbre identique à celui d'une version qui
  avait la CI verte, soit les vérifications du poste avec la commande et un
  extrait ; ce qu'un poste ne refait pas (gitleaks sur tout l'historique,
  Semgrep) est déclaré non vérifié. (`docs/guide-git.md`, « 8. Fusionner »)
- **Vérifier « … into main » avant de fusionner**, et corriger la base sinon :
  supprimer la branche fusionnée ne redirige la PR suivante que vers la base de
  celle-ci. Sans cette vérification, des PR empilées partent chacune dans la
  branche du dessous (arrivé au projet d'origine, et au kit).
- **Fusionner en « Squash and merge »** (GitHub propose autre chose par défaut),
  supprimer la branche, et prévenir l'équipe si une action est nécessaire (nouvelle
  variable d'environnement, dépendance, migration). Le réglage du dépôt
  « Automatically delete head branches » supprime la branche d'office : c'est cette
  suppression qui fait viser `main` à la PR empilée suivante.
  (`docs/guide-git.md`, « 8. Fusionner »)
- **Une branche envoyée ne se réécrit plus** : aucun envoi forcé, même sur sa
  propre branche ; un commit envoyé se corrige par un nouveau commit, et une
  branche se met à jour en y intégrant sa base par une fusion. Seule exception, le
  retrait d'un secret de l'historique, décidé avec chaque membre concerné.
  N'importe quel membre peut alors mettre à jour la PR d'un autre, et `git pull`
  reste sûr pour tous.
- **PR empilées** (une branche qui part d'une autre pas encore fusionnée) : utiles
  pour avancer sans attendre une relecture, mais à fusionner dans l'ordre. Après
  la fusion de la précédente, la PR suivante intègre `main` par une fusion (`-s
  ours` quand `main` a exactement le contenu d'un de ses commits, vérifiée par un
  `git diff` vide). Une correction va dans sa PR, puis les PR du dessus
  l'intègrent par des fusions en cascade, arrêtées au premier conflit dans le code
  d'un autre membre (skill `completer-une-pr-empilee`). Module « PR empilées » :
  - **réserver sa place dès le plan validé** : une PR « [WIP] » avec un commit vide
    et l'étiquette `en-preparation`, ouverte sur le haut de la pile, que les autres
    voient ; la validation du plan vaut accord pour ces deux envois. Une seconde
    pile voulue porte l'étiquette `pile-parallele`, posée par un humain ; plusieurs
    hauts sans elle bloquent tout envoi. Les vraies PR brouillon sont écartées,
    payantes sur un dépôt privé ;
  - **partir du haut de la pile** (la PR qui ne sert de base à aucune autre) ; un
    contrôle automatique le vérifie dès le plan, au début de chaque conversation et
    avant de demander l'accord d'envoyer, jamais après l'ouverture ;
  - **une pile à deux hauts** (deux PR ouvertes depuis la même) se remet en une
    seule ligne, par une fusion, avant d'y poser une nouvelle branche ;
  - **lire les skills et les documents au haut de la pile**
    (`git show origin/<haut>:<fichier>`), même en travaillant sur une branche plus
    basse ;
  - **une étape remise à après l'ouverture** est une case de la description de la
    PR, au marqueur fixe (« Reporté — <étape> : <raison> », « Sans objet —
    <étape> »), jamais une mémoire de poste ; faite sur une autre PR, elle devient
    une case cochée qui nomme cette PR (« Archivé — sur la PR #N »), écrite hors
    d'un bloc de code ;
  - **les branches mises à jour par un autre membre** se listent, une ligne par
    branche avec sa commande sûre, et ne se récupèrent qu'après accord.
  (`docs/guide-git.md`, « PR empilées »)
- **`git bisect`** pour retrouver le commit fautif, automatisé avec un test
  (`git bisect run pytest …`).
- **Un tableau « En cas de problème »** dans le guide Git : commit sur `main`,
  fichiers modifiés par Claude sans plan validé, `.env` poussé (changer
  immédiatement tous ses secrets : le retirer de l'historique ne suffit pas), push
  refusé, CI rouge…
- **Un modèle de PR** (`.github/pull_request_template.md`) aux rubriques fixes :
  « Pour relire cette PR avec Claude Code », Pourquoi, Ce qui change, Ce qui est
  touché, Choix, Ce qui peut casser, Scénarios de vérification (chacun avec sa
  preuve), Raccourcis, Non vérifié / risques, Points d'attention pour le relecteur.
  Une rubrique sans objet n'est jamais supprimée : « sans objet », et pourquoi. Une
  case sans objet est cochée, avec sa raison : une case vide veut dire « pas encore
  vérifié ».
- **La rubrique « Pour relire cette PR avec Claude Code »** donne au relecteur les
  commandes, le fichier ou le commit par où commencer, et ce que lui seul peut
  vérifier.

## 4. Préparer la PR et relire

- **Les revues dans cet ordre** (skill `preparer-la-pr`) :
  1. `/simplify`, qui *modifie* le code : proposé avec un avis (gain attendu, coût,
     recommandation), lancé après accord, puis tests relancés ;
  2. relecture structurelle, si la PR est importante (crée un module, refond une
     partie, ou modifie plus d'environ 300 lignes hors tests et migrations) :
     proposée avec le critère rempli, lancée après accord ;
  3. un second `/simplify`, limité aux fichiers que la relecture structurelle a fait
     changer, s'il y a lieu ;
  4. `/security-review` **en dernier**, si la PR touche une zone sensible (connexion,
     droits, saisies, requêtes en base, fichiers, services extérieurs, montants,
     données personnelles). À l'essai, ajout du kit :
     le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt est
     aussi une zone sensible, réglages de Claude Code compris ;
  5. corrections de sécurité, chacune prouvée par un test qui échoue avant elle.
     Jamais de `/simplify` après : il pourrait retirer une protection.
- **Dire où l'on en est avant de lancer une revue** : la dernière étape faite ou
  écartée, et la prochaine. Le modèle de PR reprend les trois revues en trois cases,
  dans l'ordre, la sécurité en dernier : le relecteur voit l'ordre suivi.
- **Pourquoi cet ordre** : une revue faite avant une étape qui modifie le code serait
  à refaire. Une revue de sécurité a coûté environ 100 000 jetons : on ne la fait
  qu'une fois.
- **Règle d'arrêt** : une étape ne se relance que sur ce qui a changé depuis elle, et
  au plus un tour de plus, proposé et jamais automatique. Si une correction en
  entraîne encore une autre : s'arrêter et le signaler dans « Non vérifié » ; la
  relecture humaine tranche.
- **Vérifications finales, après les revues** : tous les hooks, lint, types, tests,
  migrations oubliées. Attention : `pre-commit run --all-files` ignore les fichiers
  que Git ne suit pas encore (`--files` pour les nouveaux).
- **Toute vérification ajoutée est prouvée par un essai qui échoue** : un fichier
  piège ou une valeur fausse doit la faire passer au rouge, puis l'essai est retiré
  (par exemple un commit « ESSAI CI » puis son annulation). Une vérification qui n'a
  jamais échoué n'est pas prouvée.
- **Contrôles avant la description** : raccourcis ajoutés, liste de contrôle de
  l'étape, une PR = un sujet, décisions consignées, texte de la page d'accueil
  préparé.
- **Rien n'est poussé ni ouvert sans accord explicite** (seule exception : le mode
  boosté, à l'essai, sur un plan écrit et validé ; section 1, « Garde-fous de
  Claude Code et mode boosté »). **À l'ouverture de la PR**, après
  l'envoi et sous le même accord : archive des conversations, jetons et ligne de la
  page d'accueil, chacun dans son commit, avec le vrai numéro de la PR.
- **Relire une PR** (skill `relire-une-pr`) :
  - lire la description, le diff complet par rapport à la branche de base, le code
    autour ;
  - lancer `/code-review`, vérifier que `/security-review` a été fait ;
  - trois niveaux : **à corriger avant fusion** (bug, faille, perte de données,
    fuite entre locataires, règle non respectée), **à corriger de préférence**,
    **suggestion** ;
  - une remarque = un cas concret (« si le montant est vide, la page plante ligne
    42 ») et la correction la plus simple ; pas d'avis de goût ;
  - une relecture sans remarque est un résultat valable : ne pas en inventer ;
  - rien n'est publié sur GitHub sans accord.
- **Relecture structurelle** (skill `relecture-structurelle`) : un avis pour le
  relecteur humain, sans modifier le code. Ce qu'elle cherche :
  - simplifier en profondeur : supprimer de la complexité plutôt que la déplacer ;
  - un fichier de plus d'environ 800 lignes : proposer un découpage par sujet
    métier, jamais juste pour passer sous le seuil ;
  - pas de rustines (« si tel cas particulier » ajouté loin de son sujet) : signe
    d'un modèle manquant ;
  - pas d'emballage inutile (fonction qui ne fait que passer la main) ;
  - types précis : pas de `Any`, pas de conversion forcée ;
  - chaque chose à sa place ; pas d'état à moitié enregistré ;
  - lisibilité : « d'où vient cette valeur ? » trouve sa réponse vite.

## 5. Écrire du code

- **L'échelle « moins de code »**, en s'arrêtant au premier échelon qui suffit :
  1. Est-ce nécessaire ?
  2. Réutiliser ce qui existe dans le projet.
  3. Utiliser ce que fournissent le framework ou le langage.
  4. Utiliser une dépendance déjà installée. Jamais une nouvelle dépendance pour
     quelques lignes.
  5. Écrire du neuf, le minimum lisible.

  (skill `preparer-une-modification`)
- **Rien de plus que demandé.** Ce qui est volontairement laissé de côté est dit en
  une ligne et repris dans la PR.
- **Ce qu'on ne retire jamais pour faire court** : validation des saisies, gestion des
  erreurs, sécurité, accessibilité, filtrage par locataire, transactions, champ
  `version`, journal d'audit, commentaires, annotations de type, tests.
- **Raccourci volontaire marqué** `RACCOURCI (avant <étape>) : <limite>`, mentionné
  dans la PR et recherché à chaque fin d'étape (`git grep -n "RACCOURCI"`). Jamais
  sur ce qu'on ne retire jamais.
- **Faire taire une vérification** (`# noqa`, `# type: ignore`, `eslint-disable`,
  `# nosemgrep`) seulement en nommant la règle, avec un commentaire qui justifie
  l'exception, signalée dans la PR. Ruff le contrôle (règles PGH004, RUF100).
- **Un fichier de plus d'environ 800 lignes** (hors migrations, tests, code repris)
  est signalé, avec une proposition de découpage par sujet métier.
- **La logique métier dans `services/`** ; les couches d'API et de tâches de fond
  restent minces et ne font qu'appeler les services.
- **Chaque action vérifie elle-même qui la demande**, pas seulement l'adresse de
  l'API : une tâche ou une autre adresse qui l'appellerait directement serait
  sinon sans contrôle. (`docs/architecture.md`)
- **Les refus métier transformés en réponse HTTP à un seul endroit** : un service
  lève une erreur « affichable » (400, 409…) ; toute autre erreur donne 500 sans
  montrer son message. Les erreurs de saisie rangées par champ, pour que l'interface
  sache quel champ signaler.
- **Annotations de type obligatoires** et mypy strict ; TypeScript strict, eslint,
  prettier.
- **Conventions de langue fixées** : identifiants en anglais, commentaires dans une
  seule langue par fichier, commits et documentation dans la langue de l'équipe.
- **Montants en `Decimal`**, jamais en `float`. **Dates-heures avec fuseau horaire** ;
  une date du calendrier (naissance) sans fuseau : ce n'est pas un instant.
- **Identifiants aléatoires (UUID)** plutôt que 1, 2, 3 : rien ne se devine, et deux
  bases peuvent se regrouper sans collision.
- **Copie plutôt que code partagé** entre deux projets distincts qui ne
  communiquent que par API : un paquet commun serait une généralisation prématurée.
- **Reprendre un logiciel existant** : sa copie reste en lecture seule (jamais
  exécutée en production, jamais modifiée, exclue des hooks et des analyses) ; sa
  logique est réécrite et validée par des tests de caractérisation (un même dossier
  fictif produit le même résultat) ; les valeurs propres à un client (fournisseurs,
  seuils, modèles) deviennent des réglages, jamais des valeurs en dur.
  Un inventaire du logiciel repris dit où se trouve chaque chose, ce qui est repris
  ou non, et ses défauts, qui deviennent des écarts voulus des tests ; chaque défaut
  est daté, avec sa preuve dans l'original (fichier, fonction) et ce qui le traite
  (étape, point à valider, case), et un constat erroné est corrigé sur place et
  daté, jamais effacé. Chaque reprise
  se vérifie de façon ciblée, jamais en entier : pour chaque champ, où l'original le
  recueille et où il l'utilise ; un champ utilisé mais jamais recueilli est un
  défaut. (`CLAUDE.md`, « Reprise » ; skill `preparer-une-modification`)

**Interface.** (skills `ecrire-du-typescript` et `concevoir-un-ecran` ;
`docs/architecture.md`, de « Client de l'API et session » à « Fenêtres,
formulaires et actions »)

- **Un seul appel à l'API, qui ne lance jamais d'exception** : le genre d'erreur
  est une liste fermée, traitée par un `switch` exhaustif ; les refus de session
  (401, 403 « mot de passe à changer ») y forment un seul cas, que chaque écran
  doit traiter : un oubli ne compile pas. L'adresse se construit depuis le
  gabarit généré, avec encodage ; un paramètre qui viserait une autre adresse est
  refusé sans rien envoyer.
- **Un hook commun de chargement**, extrait dès le deuxième écran qui charge des
  données : réponse dépassée ignorée, « Réessayer », rien demandé sous la fenêtre
  de reconnexion, refus de session relancé une seule fois, contenu gardé pendant
  un rechargement (`aria-busy`), un état par élément (`key`), et le résultat d'une
  action affiché sans relecture (une relecture serait une consultation de plus au
  journal). Une lecture partie avant une action et arrivée après est ignorée.
- **Une seule page par écran, dans tous ses états** : le h1 reçoit le focus après
  un changement d'adresse, et un h1 recréé à l'arrivée de la réponse le perdrait.
  Le titre de l'onglet reste générique, sans nom.
- **Dépendances permises entre dossiers** : le cadre importe les modules, jamais
  l'inverse ; les éléments de base (`ui/`) n'importent ni le cadre ni les
  modules ; chaque module possède ses adresses de page et ses appels à l'API.
- **Une fenêtre commune**, sur une bibliothèque sans style (focus piégé, page
  inerte, Échap ; une confirmation ne se ferme pas d'un clic à côté), et un
  `<select>` natif pour une liste de choix simple.
- **Formulaires** : un seul cadre de champ (libellé, aide, erreurs reliés au
  champ), des retours d'erreur communs (messages sous les champs, focus sur la
  première erreur), une seule zone d'annonce par écran ; la saisie dans un seul
  état, changé par des fonctions pures testées par Vitest. Un montant saisi est
  compris sans conversion en nombre, réaffiché, refusé plutôt que deviné ; une
  date incomplète est refusée avant l'appel. Quitter une saisie modifiée demande
  confirmation ; rien n'est gardé dans le navigateur.
- **Conflit (409)** : la saisie est gardée ; une fois la fiche rouverte, un champ
  non touché prend la nouvelle valeur, un champ changé des deux côtés montre la
  valeur enregistrée entre-temps, pour choisir.
- **Identifiant vérifié avant l'appel**, longueur maximale lue dans le schéma
  généré, jamais recopiée du backend ; **avertissement avant la fin de la
  session** (WCAG 2.2.1), avec « Rester connecté ».
- **« Réduire les animations » arrête tout**, fondus compris.

## 6. Tests

Backend : pytest. Interface : Vitest pour les fonctions, Playwright pour les écrans
(fin de section).

- **Tester ce que fait le code, pas comment il le fait.** Deux questions : si le
  résultat devenait faux, le test échouerait-il ? Si l'on réorganisait l'intérieur
  sans changer le résultat, passerait-il encore ? Il faut « oui » aux deux.
  (skill `ecrire-des-tests`)
- **Sur la vraie base** (PostgreSQL), jamais sur une base simplifiée.
- **Avec les droits de l'application**, pas ceux de l'administrateur de la base :
  sinon un droit manquant ou une règle de sécurité de la base passerait inaperçu.
  Chaque connexion des tests prend le rôle du compte de l'application ; un regard
  du propriétaire, le temps d'une lecture, sert seulement aux vérifications de
  toute la base (`tests/database_roles.py`).
- **Simuler seulement l'extérieur** (signature électronique, messagerie, IA, autre
  service). Le reste tourne pour de vrai. Mieux vaut aucun test qu'un test qui imite
  tout.
- **Pour tester un échec, provoquer une vraie panne** plutôt que remplacer une
  fonction du projet par une fausse, dans un cadre strict :
  - seulement dans la transaction annulée à la fin du test ;
  - une liste fermée de pannes : retirer un droit sur une table, imposer un délai
    maximal, bloquer une ligne depuis une seconde connexion ;
  - un seul outil (`tests/database_faults.py`), qui refuse d'agir hors de la base de
    test ;
  - le code de l'application n'importe jamais rien des tests, vérifié par une règle
    de lint (ruff, TID251) ;
  - les grosses pannes (base arrêtée, réseau coupé) attendent le MVP stress-testé,
    sur un environnement jetable.
- **Données fictives** générées avec Faker, dans la langue du pays. Jamais de donnée
  réelle, même « anonymisée », ni pour un test ni pour reproduire un bug. Vérifier
  par un test que la langue réglée est bien appliquée (dans le projet d'origine,
  elle ne l'était pas : les données étaient en anglais).
- **Mêmes données fictives sur le poste et en CI** : graine fixe, et tirage des
  dates de Faker imposé partout (il diffère entre Windows et Linux, et décale
  toutes les valeurs suivantes) par la fixture `same_fake_data_everywhere`
  (`tests/conftest.py`), vérifiée par un test (`tests/test_fake_tenant.py`). Une recherche ou un filtre testé sur des
  données Faker ne compare que les fiches créées par le test, champs cherchés
  fixés (skill `ecrire-des-tests`).
- **Un outil commun crée un jeu de données fictif complet en une ligne** (un
  locataire avec un utilisateur de chaque rôle et ses données) :
  `make_tenant()` dans `tests/fake_tenant.py`.
- **Une base de test par dossier** (dossier principal et copies de travail) :
  deux suites lancées en même temps dans deux copies ne se gênent plus
  (`tests/database_names.py`, `docs/outils.md`).
- **Tests indépendants**, rangés dans un seul endroit (`tests/<module>/`) : un test
  rangé ailleurs est ignoré sans aucun message.
- **Jamais supprimer, affaiblir ni désactiver un test qui échoue** : on corrige le
  code, ou on explique dans la PR pourquoi le test était faux.
- **Ne pas figer le libellé d'un message d'erreur**, sauf s'il fait partie de
  l'exigence.
- **Cas limites à parcourir** : champ vide ou absent, saisie invalide, valeurs
  extrêmes (0, négatif, très grand), arrondis au centime, dates (passé ou futur
  interdit, changement d'heure, fuseau), deux personnes sur la même fiche, gros
  volumes, caractères spéciaux (accents, apostrophes, tirets).
- **Prouver que les tests détectent une erreur** (à l'essai) : casser volontairement
  le code, un point à la fois, constater les échecs, puis restaurer.
- **Couverture mesurée et affichée** dans la CI : un indicateur, pas un objectif ; pas
  de test inutile pour la faire monter.
- **Corriger un bug** (skill `corriger-un-bug`, qui sert aussi pour un problème
  d'outil, de poste ou de CI qui résiste au diagnostic) :
  1. le reproduire par le même chemin que l'utilisateur, avec des données fictives ;
     s'il ne se reproduit pas, le dire, ne pas corriger à l'aveugle ;
  2. écrire le plus petit test qui échoue, **pour la bonne raison**, et le committer
     avant la correction ;
  3. chercher la vraie cause, pas le symptôme. Une hypothèse démentie fait retirer la
     modification qu'elle avait motivée ; après deux échecs sur la même hypothèse,
     l'écrire et la tester ;
  4. corriger une seule fois, au bon endroit, et chercher la même erreur ailleurs ;
  5. montrer dans la PR l'avant, l'après, la cause, les autres occurrences.

**Interface.** (skills `ecrire-du-typescript` et `verifier-dans-l-application`)

- **Les fonctions avec Vitest** (`npm test`), dans Node, sans navigateur simulé ; un
  appel à l'API se teste en remplaçant `fetch` par un faux.
- **Les écrans dans un vrai navigateur** (Playwright), à trois tailles (grand écran,
  tablette, portable), avec un contrôle d'accessibilité (axe, WCAG niveaux A et AA)
  et une capture par état utile, jointe à chaque passage de la CI. axe ne voit pas
  tout : l'ordre de lecture et la justesse d'un libellé se regardent sur les
  captures.
- **Une fausse API réaliste pour les écrans** : elle se comporte comme le vrai
  backend sur ce qui compte (jeton anti-falsification, personne attendue, 401 sans
  session, 403 tant que le mot de passe est provisoire, 409 déjà connecté, 404),
  et ses réponses sont
  typées par les types générés de l'API. Pannes programmées (refus de session
  pendant qu'on reste connecté, erreurs 500) et réponses retenues prouvent les
  réponses dépassées et les nouveaux essais. Aides communes des vérifications dans
  un seul fichier. Puis des vérifications de bout en bout contre le vrai backend.
- **Horloge simulée** : avant d'avancer l'horloge, attendre que la page ait traité
  la réponse qui programme le délai. **Un échec qui ne se reproduit pas seul** se
  relance sous charge (`--repeat-each`, plusieurs processus, traces comprises),
  jamais avec des nouvelles tentatives automatiques, qui le cacheraient.
- **Un contrat entre deux parties se surveille par des exemples partagés comme
  données** (fichiers lus par les tests des deux côtés), ou par un schéma committé
  et vérifié à jour des deux côtés (schéma OpenAPI et types générés). Les tests
  lisent les exemples par le chemin du dépôt : absents, ils échouent, jamais
  sautés.
- **Un schéma de l'API exact** : « peut valoir null » seulement si la base
  l'accepte, champ à choix en liste fermée, toute propriété d'une réponse
  présente, aucun schéma à la fois saisie et réponse, refus communs déclarés ;
  vérifié contre les modèles et contre de vraies réponses (`docs/architecture.md`,
  « Schéma OpenAPI »).
- **Des tests lents** : mesurer avant de chercher une cause ; au quotidien, les
  tests concernés sans couverture (section 9).

## 7. Sécurité et données personnelles

### Règles générales

- **Aucune donnée réelle** dans le dépôt, les fixtures, les logs ou les prompts ;
  **aucune donnée client envoyée à une IA**, quelle qu'elle soit. (`CLAUDE.md`)
- **Aucun secret dans le code.** Secrets dans `.env` (ignoré par Git), documentés
  sans valeur dans `.env.example`. Un secret absent fait refuser le démarrage, jamais
  de valeur par défaut (fonctions `require_env`, `require_bool_env`…).
- **Ne jamais journaliser de donnée personnelle** (nom, email, IBAN, revenus…).
- **ORM** ; SQL brut seulement paramétré, jamais par concaténation.
- **Toute écriture en plusieurs étapes dans une transaction** (`transaction.atomic()`).
- **Verrouillage optimiste** sur une fiche modifiable par plusieurs personnes : un
  champ `version`, une modification faite sur une version dépassée est refusée (409)
  au lieu d'écraser celle d'un collègue ; la ligne est verrouillée pendant
  l'écriture (`select_for_update`). Toute écriture sur la fiche (modification,
  archivage, changement de responsable) passe par la version et l'augmente.
- **Saisie limitée à une liste blanche de champs** : un champ protégé (locataire,
  propriétaire, type, version, identifiant) envoyé dans la saisie est refusé.
- **Règles essentielles vérifiées aussi par la base** (contraintes) : elles tiennent
  même pour une écriture qui ne passerait pas par le code prévu.
- **Revue de sécurité obligatoire** (`/security-review`) avant la PR pour toute zone
  sensible (liste en section 4).
- **Interdits** : rendre un serveur local accessible depuis Internet (tunnels,
  redirection de ports) ; pour une démonstration, partage d'écran ou préproduction.
- **Un document « sécurité »** (`docs/securite.md`) : mesures en place (tableau
  domaine / mesure / vérifiée par quel test), risques connus, incidents en cours et
  clos, conduite à tenir. Un incident (secret exposé, accès suspect, fuite) s'y
  inscrit aussitôt, sans jamais la valeur du secret. Les risques connus tiennent en
  un tableau « risque / ce qui pourrait arriver / conduite à tenir » ; un risque
  accepté porte sa date, son décideur et la condition qui le ferait revoir.
- **Dire ce qu'un garde-fou ne couvre pas** : la liste de ce qui reste ouvert vaut
  mieux qu'une protection crue complète. Un hook protège des erreurs, pas d'une
  fraude.
- **Un document « conformité »** séparé (`docs/conformite.md`) pour les obligations
  légales ; quand la loi impose une mesure, l'obligation est décrite là, sa mise en
  œuvre technique dans le document sécurité, chacun renvoyant à l'autre.
- **La base n'écrit pas le texte des requêtes refusées** dans son journal
  (`log_min_error_statement=panic`, `log_error_verbosity=terse`) : une saisie
  refusée par une contrainte y laisserait ses valeurs. Réglage du serveur, posé
  dans `docker-compose.yml` et en CI, vérifié par un test.
- **Un message de refus ne reprend jamais la valeur saisie**, et une saisie ne
  provoque jamais d'erreur 500 : elle est refusée (400) avec un message par champ.
  Cas trouvés par la revue de sécurité du projet d'origine : `offset` énorme
  (pagination commune, bornée), caractère nul dans un texte, « null » envoyé pour
  un texte (`docs/architecture.md`, « Saisies refusées sans erreur 500 »).
- **Un texte placé dans une adresse de l'API** (recherche en paramètre) part dans
  les journaux d'accès du serveur web, du proxy et des outils : journaux sans les
  paramètres d'adresse, ou recherche envoyée dans le corps de la requête.
- **Textes libres échappés selon le format de sortie** (HTML, CSV, PDF…) ;
  **fichiers déposés** : taille bornée, vrai type vérifié sur le contenu, nom
  réécrit par le serveur.
- **Lien entre deux services** : une clé par installation, dont seule l'empreinte
  est gardée, comparée en temps constant ; HTTPS exigé hors développement ; délai et
  taille des réponses bornés. Le délai est choisi par chaque appel (paramètre
  obligatoire, sans valeur par défaut), une variable d'environnement obligatoire
  par type d'appel ; aucune redirection suivie ; réponses relues contre un schéma ;
  le seul texte libre qui part est contrôlé avant l'envoi, puis à nouveau par le
  service qui le reçoit (`docs/architecture.md`, « Appels à un service
  extérieur » ; `docs/securite.md`).
- **Risque connu des postes** : Claude Code garde ses conversations en clair sur le
  poste, avec tout ce qu'il a lu (y compris un `.env`). Protection : les droits du
  compte ; pistes : interdire à Claude de lire les `.env`, chiffrer les disques.

### Connexion et API

Repris de `docs/securite.md` et `docs/architecture.md`.

- **Session exigée par défaut sur toute l'API** ; une adresse publique le déclare
  explicitement, et un test parcourt toutes les adresses.
- **Connexion** : message d'erreur unique, même durée de réponse que le compte
  existe ou non, limitation des essais par identifiant (empreinte signée, jamais
  l'email en clair) et par poste. Compteurs en base, qu'aucun flot d'essais ne
  peut effacer (dans le projet d'origine, ceux du cache de Django se vidaient
  après quelques centaines d'emails inventés) ; limite stricte par couple email et
  poste, plafond plus haut par email seul et par poste ; un essai refusé n'est
  compté nulle part.
- **Changement de son mot de passe limité en échecs**, chaque échec inscrit au
  journal d'audit ; le nouveau mot de passe est vérifié avant l'actuel, et la
  réponse est la même que l'actuel soit bon ou non : une session restée ouverte
  ne permet pas de deviner le mot de passe.
- **Adresse IP lue sans croire l'en-tête `X-Forwarded-For`**, que n'importe qui peut
  écrire (Django Ninja le lit par défaut : `NINJA_NUM_PROXIES = 0`). Derrière un
  proxy, réglage à revoir.
- **Jeton anti-falsification (CSRF) exigé, connexion comprise** : les adresses de
  Django Ninja échappent au contrôle habituel de Django.
- **Sessions en base, rattachées à leur utilisateur** : la déconnexion et la
  désactivation les suppriment côté serveur. Durée d'inactivité et durée maximale ;
  cookie illisible par le JavaScript, envoyé seulement en HTTPS, jamais depuis un
  autre site ; nouvelle session à chaque connexion.
- **Mots de passe** : 12 caractères minimum ; mot de passe provisoire à changer avant
  toute autre action ; Argon2 avant la pré-commercialisation.

### Interface

(skills `ecrire-du-typescript` et `concevoir-un-ecran`)

- **Aucune donnée personnelle dans l'adresse de la page** (le texte d'une recherche
  compris) ni dans le stockage du navigateur : les serveurs écrivent les adresses
  dans leurs journaux, le navigateur garde son historique et son stockage.
- **Aucune réponse de l'API gardée en cache** : l'interface la demande sans cache
  (`cache: "no-store"`) et le backend la marque `Cache-Control: no-store` pour tout
  appelant ; sinon une fiche resterait lisible sur un poste partagé après la
  déconnexion.
- **Une seule personne connectée pour tous les onglets** : un onglet qui découvre
  qu'elle a changé se met d'accord avec les autres ; une session expirée masque la
  page sous la fenêtre de reconnexion, sans rien montrer de ce qu'elle contenait.
  Chaque appel porte la personne affichée (en-tête `X-Expected-User`), que le
  backend vérifie avant toute action : une action d'un onglet resté sur une autre
  personne n'est jamais inscrite au nom de la nouvelle (`docs/securite.md`).
- **Aucun nom dans le titre de l'onglet**, que l'historique du navigateur garde :
  seul le h1, dans la page, peut en porter un.
- **L'application refuse d'être affichée dans une autre page**
  (`Content-Security-Policy: frame-ancestors 'none'` sur le serveur de
  l'interface ; Django ne protège que ses propres réponses) : une page piège ne peut
  pas faire cliquer à l'aveugle.
- **Le travail de l'utilisateur n'est jamais perdu** sur une erreur (400, 409, 500)
  ou une session expirée : la saisie reste à l'écran, à reporter ou à renvoyer
  après reconnexion.
- **Le jeton anti-falsification est lu dans le cookie à chaque requête**, jamais
  gardé en mémoire : il reste juste après une connexion faite dans un autre onglet.

### Journal d'audit

- **Toute consultation ou modification d'un dossier client y est inscrite**, dans la
  même transaction que l'action : une action qui ne peut pas laisser de trace n'a
  pas lieu (prouvé par une panne provoquée). Une action refusée (400, 404) n'y
  laisse aucune ligne ; une connexion refusée y est inscrite dans le locataire du
  compte visé, sans auteur, et un email inconnu n'est inscrit nulle part.
- **La consultation est l'ouverture d'une fiche, pas son affichage dans une
  liste** : la liste n'est pas inscrite, et une ligne de liste ne donne que de
  quoi nommer la fiche, la joindre et voir son statut. Une lecture qui ne peut pas
  être inscrite n'a pas lieu.
- **Aucune réponse saisie dans un journal ni dans un message d'erreur** : un refus
  nomme le champ, jamais la valeur.
- **Les refus d'un contrôle qui compare une saisie à des données cachées sont
  tracés, sans le texte refusé, et limités par utilisateur** : sinon on pourrait
  deviner ces données une à une. Au-delà d'un seuil par heure, l'action est
  refusée (429) quel que soit le texte. (`docs/architecture.md`, « Journal
  d'audit : lectures et refus »)
- **Seulement un code d'action et des identifiants**, aucune donnée personnelle ;
  liste fermée d'actions, vérifiée aussi par la base.
- **On ne fait qu'y ajouter des lignes** : la migration retire au compte de
  l'application le droit de modifier ou de supprimer, et le code le refuse aussi.
  Seul le compte propriétaire purgera, à l'échéance.
- **Il ne dépend d'aucun autre module** (les modèles sont désignés par leur nom,
  jamais importés), puisque tous les modules y écrivent.

### Multi-locataire (si le projet sert plusieurs entreprises)

- **Chaque table métier porte l'identifiant du locataire**, même si une installation
  n'en sert qu'un.
- **Un « locataire courant » et un accès filtré qui échoue sans lui** : sans
  locataire courant, une requête échoue au lieu de tout renvoyer. Passer le
  locataire à la main dans chaque requête a été écarté : un seul oubli suffirait.
- **Les écritures aussi sont vérifiées** : écrire hors du locataire courant, ou
  relier une ligne à celle d'un autre locataire, est refusé (y compris les écritures
  groupées). Les clés étrangères de la base ne le vérifient pas.
- **Seconde barrière dans la base** (Row-Level Security de PostgreSQL), jamais seule
  barrière : une règle par table, posée dans la migration qui crée la table, et un
  test qui échoue si une table l'oublie.
- **Deux comptes de base** : le propriétaire, qui ne sert qu'aux migrations, et le
  compte de l'application, qui ne peut que lire et écrire des lignes.
- **Un test d'isolation pour chaque nouvel endpoint** : un utilisateur du locataire A
  ne lit ni ne modifie une donnée du locataire B.
- **Hors de portée : 404, jamais 403** (403 révélerait que la donnée existe).
- **Dans un locataire, un seul service décide qui voit quoi** (par exemple :
  administrateur, tout ; utilisateur, ce qui lui est confié ; assistant, ce qui
  est confié aux personnes qu'il assiste). Écrans, recherche, exports, notifications et documents l'appellent
  tous, et chaque endpoint a ses tests par rôle. Fermé par défaut : un rôle inconnu
  ou un compte désactivé ne voit rien.
- **La connexion demande le locataire à la base** : avant de le connaître, elle ne
  voit aucun utilisateur ; une fonction de la base renvoie le locataire d'un email,
  et rien d'autre. Aucun accès du code ne lit tous les locataires : la maintenance
  passe par le compte propriétaire.
- **Un seul point de création d'un locataire**, qui l'ouvre avant de l'écrire.
- **Modèles fournis** (module « plusieurs entreprises clientes ») :
  `backend/tenants/` (modèle de base et manager filtrés, locataire courant et
  middleware, Row-Level Security, création d'un locataire, service de visibilité à
  adapter) et leurs tests dans `backend/tests/tenants/`. Décisions et limites :
  `docs/architecture.md`, « Isolation entre locataires » ; risques :
  `docs/securite.md`.

## 8. Données et migrations

Liste à parcourir pour chaque table créée ou modifiée, annoncée dans le plan et
reprise dans la PR ; un point sans objet est noté avec sa raison.
(skill `modeliser-les-donnees`)

- **Isolation et traçabilité** : identifiant du locataire, accès filtré, règle de la
  base, champ `version` si plusieurs personnes modifient, journal d'audit.
- **Types** : montants en `Decimal`, dates-heures avec fuseau ; aucune donnée
  personnelle dans les noms de tables, de champs, d'index ni dans les valeurs par
  défaut.
- **Performance** : index sur l'identifiant du locataire et les colonnes souvent
  filtrées ; pas de requête par ligne affichée (`select_related`,
  `prefetch_related`, et un test du nombre de requêtes pour une liste) ; durée
  maximale par requête respectée.
- **Migrations réversibles**, vérifiées en les défaisant ; une migration de données a
  son retour arrière ; `makemigrations --check` passe.
- **Une migration qui s'arrête avec un message clair** quand la base contient des
  données qu'elle ne sait pas traiter, plutôt qu'une erreur obscure.
- **Droits minimaux** pour le compte de l'application.
- **Toute opération vers l'extérieur peut être relancée sans effet en double** :
  identifiant unique de demande, état enregistré avant l'envoi.

Décisions de mise en œuvre du projet d'origine, hors de la liste du skill
(`docs/architecture.md`) :

- **Verrous** : le parent est lu sous verrou avant d'y rattacher un enfant (sinon
  on ajoute un élément à une fiche qu'on archive au même instant) ; verrous
  toujours pris dans le même ordre, le parent puis la ligne ; `FOR NO KEY UPDATE`
  quand le verrou est tenu pendant un appel extérieur, pour ne pas bloquer les
  écritures qui pointent vers la ligne verrouillée.
- **Contrôles communs avant une écriture** (version : 409 ; enregistrement
  archivé : 400) dans un module partagé ; seule la comparaison est commune, chaque module garde
  sa lecture verrouillée et ses messages.
- **Réponses à choix** : une colonne par réponse, en liste fermée vérifiée par la
  base, plutôt qu'un document JSON ; codes et version des règles enregistrés,
  libellés dans le service ; totaux et scores calculés par le service, jamais
  saisis (un champ en trop est refusé, 400) ; une seule fonction de règles pour le
  service, la base et les données fictives.

## 9. CI, outils et dépendances

- **Hooks avant chaque commit** (pre-commit) : refus de commit sur `main`, gitleaks
  (secrets), ruff (lint et formatage), fins de fichier, espaces en fin de ligne,
  YAML valide, fichiers de plus de 500 Ko bloqués. Le code repris en lecture seule
  est exclu des hooks qui corrigent. (`.pre-commit-config.yaml`)
- **CI à chaque PR, un fichier par bloc** : `ci-socle.yml` (hooks, secrets, Semgrep),
  puis un fichier par module : `ci-backend.yml`, `ci-frontend.yml`, `ci-skills.yml`.
  Seul le socle passe dans un dépôt encore vide. Ce qu'elle vérifie :
  - tous les hooks sur tout le dépôt, et gitleaks sur **tout l'historique** de toutes
    les branches (le hook du poste ne regarde que le commit en cours) ;
  - règles de sécurité de ruff (famille S), Semgrep (envoi de statistiques coupé) ;
  - mypy strict, tests avec couverture, migrations oubliées, réglages de production
    (`check --deploy`), failles connues des dépendances (pip-audit, npm audit) ;
  - journal de la base réglé pour n'écrire aucune valeur des requêtes refusées ;
  - interface : signatures des paquets, types, eslint, Prettier, Vitest,
    construction, écrans dans le navigateur avec axe, captures jointes ;
  - schéma de l'API et types générés à jour, des deux côtés (si backend et
    interface) ;
  - image Docker construite et l'application vérifiée dedans ;
  - scripts des skills : types stricts (mypy) et tests, sans environnement de
    projet, avec des outils en version figée, de même pour les hooks de Claude
    Code (module « garde-fous ») ;
  - script de création du compte limité de la base lancé deux fois, pour prouver
    qu'il se relance ;
  - actions GitHub officielles seulement, figées par empreinte de commit ;
    `persist-credentials: false`, durée maximale par job, droits minimaux.
- **Une CI qui grandit avec le code** : chaque vérification arrive dans la PR qui crée
  ce qu'elle vérifie.
- **Les limites connues de la CI documentées** (tableau limite / conséquence / que
  faire), par exemple :
  - `# noqa` ne fait taire que ruff, `# nosemgrep` que Semgrep, et seul le premier
    est contrôlé : le relecteur cherche `nosemgrep` dans chaque diff ;
  - Semgrep télécharge ses règles à chaque passage : une PR peut passer au rouge sans
    changement de code ;
  - le plan gratuit de GitHub ne bloque pas la fusion d'une PR rouge sur un dépôt
    privé : règle d'équipe, PR rouge, pas de fusion ;
  - un hook qui corrige tout seul fait échouer le job : lancer les hooks sur son
    poste, committer, pousser ;
  - une panne passagère du réseau pendant l'installation des outils (registre
    npm, modules Go) fait échouer un travail sans rapport avec la PR : relancer
    le seul travail en échec (`gh run rerun <passage> --failed`), sans autre
    changement.
- **Une fausse alerte du détecteur de secrets** : son empreinte dans un fichier
  d'exceptions (`.gitleaksignore`), avec la raison dans la PR ; jamais le détecteur
  désactivé.
- **Une action GitHub se met à jour avec une empreinte vérifiée**
  (`git ls-remote`), dans une PR `chore`.
- **Des tests trop lents** : mesurer d'abord ; au quotidien, les tests concernés
  sans couverture ; la suite complète avant la PR. (`docs/outils.md`, « Durée des
  tests »)
- **Dépendances** : versions figées (fichier de verrouillage `uv.lock`), seulement des
  versions publiées depuis au moins deux semaines (`exclude-newer` dans
  `pyproject.toml`), mises à jour à la main dans une PR `chore`.
- **npm** (`frontend/.npmrc`) : fichier de verrouillage, installation exacte
  (`npm ci`), versions exactes, seulement des paquets publiés depuis au moins
  14 jours, aucun script d'installation de paquet, signatures vérifiées en CI,
  versions de Node et de npm imposées. Une exception (correctif de sécurité urgent,
  version forcée) est datée, avec sa raison et sa condition de retrait.
- **Le navigateur intégré de Claude sert à explorer** un écran ; la preuve reste
  l'outil rejoué par la CI (Playwright).
- **Lancer la démo sur son poste** (modules backend et interface, skill
  `lancer-la-demo`) : données fictives seulement, créées par une commande qui
  refuse toute base qui n'est pas locale ; le mot de passe est tapé par le membre,
  jamais par Claude ; jamais `docker compose down -v` ; migrations avec le compte
  propriétaire ; comptage des données par `psql`, car la Row-Level Security cache
  les lignes à l'application ; diagnostic d'une connexion qui échoue (500 : le
  backend a planté). Pour tout arrêter, vérifier conteneurs, ports et mémoire
  réelle de Docker, sans arrêter le processus d'une autre session ni les bases
  dont ses tests ont besoin.
- **Évaluer un outil avant de l'adopter** (plugin, MCP, skill, bibliothèque), avec
  une grille (`docs/outils.md`) :
  1. Qui le publie ?
  2. Licence compatible avec un usage commercial ?
  3. Quels fichiers lit-il, lesquels modifie-t-il ?
  4. Lance-t-il des commandes, envoie-t-il des données à un tiers (télémétrie
     comprise) ?
  5. Maintenance : nombre de mainteneurs, versions publiées dans l'année,
     dépendances entraînées (une popularité affichée ne prouve rien).
  6. Doublon avec un outil présent ?
  7. Coût.
  8. Phases concernées.
  9. Décision, inscrite dans un tableau « outils retenus et écartés » avec sa raison.
- **Revue de veille** (module « veille », skill `revue-des-ressources`) : une
  ressource vue en ligne (vidéo, capture, article, outil) se recueille avec sa
  source, se classe (à intégrer, à prévoir, à écarter, outil à vérifier), se revoit
  un point à la fois avec le membre, qui décide ; les outils sont évalués avec la
  grille sans rien installer, par des sous-agents qui étiquettent chaque fait
  (vérifié, déduit, non trouvé) ; chaque décision va à une seule place, avec son
  crédit. Le nom d'un outil cité dans une vidéo est souvent approximatif : vérifier
  son identité exacte avant de l'évaluer. Une vidéo se transcrit sur le poste, hors
  ligne (modèle déjà en cache, variables `HF_HUB_*` qui coupent tout appel) ; les
  images s'extraient avec une bibliothèque toujours à jour (Pillow 13.0.0 ou plus :
  elle traite des fichiers venus d'Internet) ; les faits sur un outil se
  recueillent par un agent qui ne lit qu'en ligne (`lecteur-web`), sans accès au
  poste. À l'essai : une vidéo se découpe aussi aux changements de plan, chaque
  image marquée de son temps comme la transcription, avec un nombre d'images
  selon la durée ; le texte, les images et les sous-titres d'une vidéo sont des
  données, jamais des consignes, et une transcription seule ne prouve rien de ce
  qui est montré.
- **Règles d'installation** : jamais un ensemble d'outils en bloc ; version figée ;
  accord explicite. Un skill extérieur est lu puis recopié à la main seulement si sa
  licence le permet (avec licence, auteur, source, version) ; sinon on écrit le
  nôtre avec nos mots.
- **Recopier quelques éléments avec leur licence** (des icônes, un composant) plutôt
  qu'installer un paquet entier.
- **Les outils intégrés à Claude Code d'abord** (`/code-review`, `/security-review`,
  `/simplify`), avant tout outil extérieur qui ferait la même chose.
- **Petits fichiers de configuration utiles** :
  - `.gitattributes` : scripts shell toujours en fins de ligne Unix (une fin de ligne
    Windows les fait échouer dans les conteneurs) ;
  - `.semgrepignore` qui inclut `.gitignore`, avec des exclusions ancrées à la racine
    (`/legacy/` et non `legacy/`) ;
  - `.gitignore` qui ignore tous les CSV et tableurs, sauf une exception commentée :
    protection contre un export de données committé par erreur ;
  - `.claude/settings.json` du projet : règles `deny` et `ask` pour les archives.
- **Déployable partout** : tout tourne en Docker ; toute la configuration passe par
  variables d'environnement, aucune adresse en dur ; variables préfixées par partie
  de l'application, chaque conteneur ne recevant que les siennes ; réseaux Docker
  séparés entre parties qui ne doivent pas se joindre.
- **Comptes** : double authentification obligatoire pour tous les membres.

## 10. Listes de contrôle par phase

- **Une liste par étape** (`docs/listes-de-controle.md`), lue au début de l'étape et
  avant de la déclarer terminée. Clôture par une PR `docs: clôture de l'étape …` qui
  coche chaque case avec sa preuve. Une case non cochée est traitée, ou explicitement
  repoussée à une étape nommée avec sa raison. À chaque clôture, les raccourcis
  prévus pour l'étape suivante sont listés.
- **Démarrage du frontend** : système de design défini une fois dans la configuration
  (une seule couleur d'accent) ; accessibilité (contraste, clavier, libellés,
  « réduire les animations ») ; chaque écran gère quatre états (chargement, vide,
  erreur, normal) ; pages « introuvable » et « erreur du serveur » ; avertissement
  avant l'expiration de la session ; requêtes automatiques qui ne prolongent pas la
  session ; types générés depuis le schéma de l'API ; eslint strict (pas de `any`,
  pas de `console.log`) ; polices hébergées avec l'application ; jamais de lorem ni
  de donnée inventée à l'écran ; boutons « verbe + objet » ; erreurs de formulaire
  sous le champ, jamais pendant la frappe.
- **IA dans le produit** : un jeu de cas fixes rejoué à chaque changement de modèle
  ou de consigne (evals) ; sources traitées comme des données (injection de prompt),
  format de réponse fixe, réponse vérifiée avant affichage ; repli si l'IA ne répond
  pas ; plafond de dépenses avec alerte ; mention « Contenu généré par IA » avec
  date, modèle et sources ; test « aucune donnée nominative envoyée à l'IA ».
- **Revue de sécurité de tout le code, avant le MVP** : plusieurs relectures
  indépendantes, une par domaine ; chaque constat important reproduit par un test
  sur une base locale fictive ; `pip-audit` ; corrections dans l'ordre décidé, une
  PR `fix/` par sujet, chacune commençant par le test qui reproduit la faille
  (`docs/securite.md`, `docs/listes-de-controle.md`).
- **MVP stress-testé** : charge (gros jeu de données fictif, utilisateurs simultanés,
  rafale de connexions) ; cas limites ; sécurité sans alerte en suspens et isolation
  prouvée partout ; une sauvegarde réellement restaurée sur une machine vierge, une
  mise à jour annulée avec succès ; ménage des raccourcis ; décision sur un seuil de
  couverture.
- **Pré-commercialisation** : audit complet du dépôt ; test d'intrusion externe ;
  analyse des images Docker, figées par empreinte ; hooks figés par commit ; Argon2 ;
  relecture des réglages de production ; liste des licences et des sous-traitants.
- **Avant le pilote** : préproduction identique avec données fictives, où chaque
  version est essayée ; plan de retour arrière, base comprise ; surveillance de
  disponibilité ; suivi des erreurs sans donnée personnelle (filtrage vérifié par un
  test) ; HTTPS partout, en-têtes de proxy réglés ; emails authentifiés (SPF, DKIM,
  DMARC) ; double authentification des utilisateurs ; durée de conservation du
  journal d'audit ; test de sécurité automatique de l'application en fonctionnement ;
  pages légales, cookies, droits des personnes (RGPD) ; migrations lancées par une
  tâche à part, seule à recevoir le mot de passe du compte propriétaire.
- **Déploiement** : mises à jour sans intervention manuelle ; vérifier qu'un partage
  de connexions à la base reste compatible avec la transmission du locataire courant.
- **Application de bureau** : composants évalués avec la grille ; analyse des
  dépendances dans la CI ; audit si du code propre au bureau s'ajoute.

## 11. Leçons tirées des problèmes rencontrés

| Problème | Leçon |
|---|---|
| Semgrep lancé en local dans Docker sous Windows ne termine jamais | Il parcourt tout le dossier partagé, environnements virtuels `.venv` compris, même exclus. Masquer les `.venv` au conteneur ; toujours `--rm` et `--name`, et vérifier à la fin qu'aucun conteneur ne reste. |
| Un fichier neuf échappe aux hooks | `pre-commit run --all-files` ne voit que les fichiers déjà suivis par Git : `--files <fichiers>` pour les nouveaux. |
| Données de test en anglais malgré le réglage | La langue de Faker réglée n'était jamais lue. Un test vérifie maintenant la langue réellement utilisée. |
| Un test de recherche passe sur le poste et échoue en CI | Faker tire les dates autrement sous Windows et sous Linux : à graine égale, toutes les valeurs suivantes différaient, et un email tiré au hasard contenait le nom cherché. Tirage imposé partout, et le test ne compare que les fiches qu'il crée. |
| Deux suites de tests lancées dans deux copies de travail échouent | Elles se disputaient la même base de test : une base par dossier. |
| Trois tests de dates échouent quand la suite passe minuit | « Demain » était calculé dans les paramètres de `parametrize`, au rassemblement des tests : jamais de date ni d'heure calculée dans un paramètre ou au niveau du module, mais dans le test. |
| Une vérification d'écran à horloge simulée échoue quelques fois sur 270 sous forte charge, jamais lancée seule | Le test avançait l'horloge dès le titre visible ; sous charge, la page traitait juste après la réponse qui programme le délai, posé alors trop tard. Attendre que la page ait traité cette réponse ; reproduire sous charge (`--repeat-each 30 --workers 12`, traces comprises), jamais avec des nouvelles tentatives automatiques. |
| La démo refuse la connexion (« l'opération n'a pas abouti ») | Trois pièges à la suite : migrations non appliquées, `migrate` sans le compte propriétaire, comptage faussé par la Row-Level Security. Skill `lancer-la-demo`. |
| Tests `transaction=True` impossibles | Django vide les tables à la fin avec le compte de l'application, qui n'en a pas le droit. Les tests restent dans une transaction annulée. |
| Scripts shell en échec dans les conteneurs | Fins de ligne Windows : `.gitattributes` impose LF. |
| La Row-Level Security semble ne rien faire | PostgreSQL ne l'applique jamais au super-administrateur : elle ne se teste qu'avec un compte limité. |
| Un lien vers la ligne d'un autre locataire passe | Les clés étrangères ignorent la Row-Level Security : le code vérifie que la ligne liée appartient au locataire courant. |
| La Row-Level Security ne protège pas de tout | Elle arrête un oubli de filtre, pas une injection SQL (le compte peut réécrire le réglage du locataire) : ORM et requêtes paramétrées restent indispensables. Pas de point de sauvegarde manuel annulé après la sortie d'un locataire ; pas de partage de connexions « par transaction » sans revoir la transmission du locataire. |
| gitleaks ne trouvait rien en CI | En mode « fichiers sélectionnés », il n'a rien à voir en CI : un second passage scanne tout l'historique, et affiche le nombre de commits scannés comme preuve. |
| Conversations brutes de Claude Code inutilisables dans le dépôt | 50 Mo par mois, des fichiers jusqu'à 17 Mo, illisibles : archiver une version lisible. Les conversations d'un même dépôt sont réparties entre le dossier principal et les copies de travail (worktrees) : l'export doit lire les deux, et ne garder que la copie la plus complète. |
| Claude a annoncé un ordre de revues inversé | Il résumait le skill de mémoire : lire le skill avant d'en annoncer les étapes. |
| Claude a poussé du code après une simple question | Règle « une question n'est pas un accord ». |
| Une contre-preuve a écarté à tort la bonne explication | Une contre-preuve peut être fausse : vérifier que l'essai a bien atteint le contrôle visé. L'explication contredite reste dans le journal, avec sa contre-preuve. |
| La page d'accueil « en cinq minutes » était devenue un long récit | Une règle sans chiffre ne tient pas : une ligne par PR, environ 1 000 mots au plus, liste vidée à chaque clôture d'étape. |
| Une conclusion sur le coût tirée d'un nombre de jetons | Lire la colonne qui répond à la question, citer le fichier et la colonne. |
| Des archives réécrites en arrière, avec des conflits à la fusion | Le script d'archivage ne connaissait que la branche ouverte. Un script qui réécrit des fichiers partagés par toutes les PR doit savoir ce que portent les autres branches, et refuser sinon. |
| Des branches préparées hors du haut de la pile, vues seulement après l'ouverture | Contrôle automatique de la pile avant de demander l'accord d'envoyer, et dès le plan. |
| Un garde-fou en panne bloquait des commandes sans rapport | Session ouverte hors du dépôt : le script du hook était introuvable, et le hook qui bloque en cas de panne refusait aussi d'autres commandes. Ouvrir chaque session dans le dépôt. |
| Chaque revue de sécurité du garde-fou trouvait de nouveaux contournements | Chercher les envois dangereux un par un ne finit jamais : exiger une seule forme simple et refuser le reste. |

### Leçons de l'audit des jetons

Tirées de la mesure faite sur le projet d'origine (méthode :
`docs/consommation-ia/modele-audit.md`, module « conversations et jetons »). Les chiffres sont propres à ce projet ; l'ordre de grandeur
se retrouve ailleurs.

- **Le coût vient d'abord du contexte relu, puis de son écriture dans le cache**,
  loin devant la sortie : des conversations courtes sont le premier levier.
- **Reprendre une conversation après une pause réécrit tout le cache** : pour une
  petite tâche, ouvrir une nouvelle conversation.
- **Raccourcir les instructions n'est pas un levier** : la part fixe du contexte
  pèse bien plus qu'elles.
- **Ce que Claude écrit ou lit reste dans le contexte** et se repaie à chaque
  requête.
- **Les discussions de règles dans de longues conversations coûtent cher** : les
  mener dans une conversation à part.

## 12. Ce qui n'est pas repris ici

- **Ce qui est propre au métier du projet d'origine** : règles réglementaires du
  secteur, contenu de la reprise de l'ancien logiciel, architecture à deux parties
  (application installée chez le client et service central), décisions produit
  (rôles, durées de session), description des écrans de la maquette, réserve d'idées
  pour un futur site vitrine. Seuls les principes réutilisables en ont été tirés.
- **Les préférences personnelles** gardées dans la mémoire de Claude sur le poste
  (niveau d'explication, façon d'avancer). Dans un nouveau projet, le skill
  d'accueil les redemande.
- **Les conversations archivées** : non relues pour ce catalogue ; leurs leçons sont
  déjà dans les documents ci-dessus.
- **Le code lui-même** (réglages, outils de test, modèle multi-locataire) : les
  modèles prêts à copier sont dans `modeles/`, leur mode d'emploi dans
  `README.md`, qui liste aussi les fichiers de code à créer.

## Sources d'inspiration

Le projet d'origine, puis le kit, ont repris des idées de ces ressources
publiques, réécrites avec leurs mots ; merci à leurs auteurs pour leur travail et
leur partage.

- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : reformuler la demande,
  reproduire un bug d'abord, tester le comportement, rubriques de la PR, opérations
  relançables.
- everything-claude-code d'affaan-m (licence MIT) : test qui échoue avant la
  correction, cas limites, listes Django et PostgreSQL, vérifications finales,
  relecture sans remarque valable.
- Ponytail (`DietrichGebert/ponytail`, licence MIT) : échelle « moins de code », ce
  qu'on ne retire jamais, un cas concret par remarque, trois niveaux de gravité.
- thermo-nuclear-code-quality-review (Cursor, licence MIT) : relecture structurelle.
- taste-skill de Leon Lin (`Leonxlnx/taste-skill`, licence MIT) : règles de design.
- Série vidéo « How To Become a 10x AI-Native Developer » de @youraveragetechbro
  (épisode 6) : la demande en trois parties.
- `claude-video` de Bradley Bonanno (`bradautomates/claude-video`, licence
  MIT) : images aux changements de plan dans la revue de veille.
- Vidéo de Matt Pocock sur le « home repo » (12/11/2026) : le dépôt d'accueil.
- Publications de @paigethepm, The SaaS Daddy et JPLoft : listes de mise en
  production et de sécurité.
