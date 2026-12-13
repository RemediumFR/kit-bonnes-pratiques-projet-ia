# Guide : rédiger une demande à Claude Code

Comment confier une tâche à Claude Code, comment lui répondre quand sa réponse traite
plusieurs points, et comment Claude Code confie lui-même une tâche à un autre agent
ou la note pour plus tard. Une seule méthode pour tous.

Dernière mise à jour : JJ/MM/AAAA.

## La méthode : trois parties

1. **La tâche** : ce qu'il faut faire.
2. **Le contexte** : les fichiers, documents et décisions utiles.
3. **Les scénarios de vérification** : ce qui doit être vrai pour que la tâche soit
   terminée. Ils disent à l'avance comment on saura que c'est fini et juste.

Exemple :

> **La tâche** : ajouter la date de naissance à la fiche client.
>
> **Le contexte** : le modèle client est dans `backend/clients/` ; les décisions sur
> la fiche sont dans `docs/decisions-produit.md`.
>
> **Les scénarios de vérification** : une date dans le futur est refusée ; un
> utilisateur ne voit pas la date de naissance d'un client qui ne lui est pas confié ; la date
> s'affiche au format français.

La longueur suit la taille de la tâche : un ou deux scénarios suffisent pour une
petite correction. Les scénarios se retrouvent ensuite dans la PR (rubrique
« Scénarios de vérification »).

## Une conversation par sujet

Un nouveau sujet qui deviendra sa propre PR s'ouvre, quand c'est possible, dans une
nouvelle conversation : chaque conversation reste centrée sur une PR, plus facile à
retrouver et à relire, et ne traîne pas le contexte d'un autre sujet. Claude le
propose quand un tel sujet apparaît. Une conversation qui porte malgré tout
plusieurs PR les liste toutes dans son titre, dans l'ordre d'ouverture
(« PR #19, #38 : export PDF, nommage des conversations » ; skill
`preparer-la-pr`, « Publication »). Avec le module « mode boosté », la règle
s'applique d'elle-même, à l'essai : chaque PR du plan est préparée dans sa propre
session (skill `travailler-en-mode-booste`, section 8).

Une conversation ouverte ailleurs que dans le dossier du dépôt ne charge ni
`CLAUDE.md`, ni les skills, ni les hooks : ouvrir chaque conversation de travail
dans le dépôt. Un membre qui a un dépôt d'accueil (à l'essai : un dépôt personnel
d'où il s'oriente entre ses dépôts, modèle `accueil/` du kit) y lit et y prépare sa demande ; la conversation de
travail s'ouvre, ou se lance, dans le dépôt concerné, car les hooks d'un dépôt ne
s'appliquent pas depuis une autre session.

**Sous-agent, session liée ou nouvelle conversation.** Un morceau de la tâche en
cours part en sous-agent (rubrique « Sous-agents ») : son rapport revient dans le
même tour. Un autre sujet s'ouvre dans une nouvelle conversation, ouverte par le
membre : rien n'en revient dans la conversation de départ. Une session liée (lancée
depuis la conversation, qui lui envoie une note à chaque fin de tour) est réservée à
deux gros travaux sans fichier en commun, que la conversation de départ doit ensuite
assembler. Chaque note relance en effet un tour, qui relit tout le contexte et mêle
un autre sujet à la conversation, et elle ne cite que le début du rapport : le
résultat se vérifie avant usage. Chaque session liée travaille dans son propre
dossier de travail, pour ne pas écraser les fichiers de l'autre.

Avec le module « orchestration de sous-sessions » (à l'essai) : une livraison
entière peut aussi partir dans une sous-session ; vocabulaire, brief, replis et
clôture dans `docs/orchestrer-des-sessions.md`. Sans ce module, retirer ce
paragraphe.

**Le Remote Control suit les sessions lancées.** Quand une conversation qui a le
Remote Control activé lance une session (session liée, session d'une PR en mode
boosté), cette session reçoit elle aussi le Remote Control : sans lui, le membre
qui suit depuis son téléphone ne la voit pas et ne peut pas répondre à ses
demandes d'autorisation. Juste après le lancement, la conversation lit son propre
état (`get_session` avec « self », champ `remoteControlState`) ; s'il vaut « on »,
elle active le Remote Control de la session lancée (`set_remote_control`, avec
l'identifiant rendu au lancement). Le lien n'est actif qu'à la fin du premier
tour de la session lancée, même si `set_remote_control` répond « on » pendant ce
tour : à la première note de la session, la conversation l'active de nouveau et
relit son état (`get_session`, champ `remoteControlActive`). Constaté dans le
projet d'origine, sur une chaîne du mode boosté ; une session qui s'active
elle-même pendant son premier tour l'est aussitôt. L'application demande au
membre d'approuver
chaque activation ; en mode auto, elle peut la refuser. Une règle d'autorisation
de l'outil dans les réglages personnels du membre (`~/.claude/settings.json`,
`permissions.allow` : `mcp__ccd_session_mgmt__set_remote_control`) évite ce
refus ; sans elle, le membre active le Remote Control à la main, par
l'interrupteur de la session dans l'application de bureau. Une session démarrée
par le membre depuis une carte est retrouvée au tour suivant dans la liste des
sessions liées (`list_sessions`, `linked`), puis traitée de même. Activation
refusée ou indisponible (session qui n'a pas encore fait de tour, session lancée
depuis un autre appareil ou sans surveillance) : le dire en une ligne, sans
réessayer sous une autre forme. Une conversation sans Remote Control n'active
rien, et une session lancée n'active jamais le Remote Control d'une autre
session. Risque : `docs/securite.md`, « Risques connus des postes de travail ».

**Résumer ou repartir.** À un moment clé (sujet terminé, PR ouverte, reprise après
une pause, avertissement de palier du hook « une conversation par sujet » s'il est
installé), Claude choisit entre continuer tel quel, résumer le contexte
(`/compact`) ou continuer dans une nouvelle conversation, avec cette grille, et dit
l'option retenue en une phrase. Cinq critères : le sujet (le même, terminé,
nouveau) ; la taille du contexte (moins de 200 000 jetons, de 200 000 à 400 000,
plus de 400 000) ; le travail non commité ; le besoin de l'historique (un skill lu
en détail et en cours d'application, des décisions prises dans la conversation et
pas encore écrites) ; une longue pause (plus d'une heure : tout le contexte est
réécrit au prix fort).

★★ = à préférer, ★ = acceptable, ✗ = à éviter.

| Situation | Continuer tel quel | `/compact` | Nouvelle conversation |
|---|---|---|---|
| Nouveau sujet | ✗ | ✗ | ★★ (d'abord commiter, ou noter ce qui reste) |
| Sujet terminé, PR ouverte | ✗ | ✗ | ★★ |
| Même sujet, moins de 200 000 jetons | ★★ | ✗ | ✗ |
| Même sujet, 200 000 à 400 000 jetons, historique nécessaire | ★★ | ★ | ★ |
| Même sujet, 200 000 à 400 000 jetons, historique inutile | ★ | ★ | ★★ |
| Même sujet, plus de 400 000 jetons, au milieu d'une étape | ✗ | ★★ (puis relire le skill en cours) | ★ |
| Même sujet, plus de 400 000 jetons, entre deux étapes | ✗ | ★ | ★★ |
| Longue pause, contexte de plus de 200 000 jetons | ✗ | ★ | ★★ |

Raisons : une nouvelle conversation repart du seul socle de règles, relues en
entier ; au-delà de 400 000 jetons, chaque requête relit un contexte énorme et
coûte bien plus que la moyenne. `/compact` garde le fil mais résume les skills
lus : c'est un dépannage au milieu d'une étape, suivi de la relecture du skill en
cours. Le travail non commité reste sur le disque, mais la raison des choix se
perd : avant de changer de conversation, commiter, ou écrire la demande de départ
en trois parties. Hors du mode boosté, une session liée ne sert pas à alléger le
contexte (paragraphe précédent) ; avec ce module, chaque PR du plan se prépare
dans sa propre session, pour un petit contexte par tâche (skill
`travailler-en-mode-booste`, section 8). Le compactage automatique à un
pourcentage fixe est écarté, pour la même perte des skills lus. Seuils tirés
d'un audit des jetons du projet d'origine, à confirmer à l'usage.

## Ce que fait Claude Code à la réception d'une demande

En tête de son plan, il reformule la demande en trois parties : ce qu'il a compris,
le contexte qu'il va utiliser, les scénarios de vérification (ceux de la demande et
ceux qu'il propose). Un malentendu se voit ainsi avant qu'une ligne de code soit
écrite. Rien n'est modifié avant la validation du plan.

## Répondre à Claude Code

Une réponse de Claude qui traite plusieurs points appelle souvent plusieurs
réponses : questions, décisions, accord pour commencer. Ces règles évitent qu'un
point se perde ou soit mal compris.

### Ce que fait Claude dans chaque réponse

1. **Son interprétation en tête.** Dès que le message reçu traite plusieurs points
   ou contient une décision, la réponse commence par une ligne en italique : comment
   Claude l'a lu (ce qui est tranché, ce qui est une question ou une instruction,
   s'il y a un accord pour commencer). Un malentendu se voit ainsi tout de suite.
2. **Le modèle de réponse, en haut et en bas.** Dans chaque réponse, puisqu'il y
   a toujours au moins la question de la suite (point 5) :
   - tout en haut, le modèle vide : une ligne par question, avec son étiquette
     (Q1, Q2…) et son objet en quelques mots ;
   - tout en bas, le même modèle rempli avec les propositions de Claude.
   Chacun des deux est un **bloc à copier** : un bloc de code `text`, auquel
   l'application ajoute un bouton « copier ». Le membre copie le bloc du bas, le
   corrige au besoin et l'envoie, sans retaper les étiquettes. Les étiquettes
   repartent de Q1 à chaque réponse : la réponse du membre porte toujours sur le
   dernier message de Claude. Une ligne vide sépare chaque question de la
   suivante, dans les deux blocs, pour la lisibilité.
   Les propositions du bloc du bas s'écrivent à la **deuxième personne du
   singulier** : le membre renvoie ce bloc à Claude, qui y est donc tutoyé
   (« corrige… », « lance… », « oui »), jamais « je ». Écrites à la première
   personne, elles se lisent comme si Claude parlait au nom du membre.
3. **L'effort entre crochets, seulement pour un travail confié ailleurs.** Une
   ligne du modèle ne finit par un effort entre crochets (grille ci-dessous) que
   si elle propose de lancer un sous-agent ou d'ouvrir une autre conversation (ou
   session) : c'est le seul cas où l'effort se règle vraiment à part (voir
   « Repères » et « Sous-agents »). Les autres lignes n'en ont pas.
   Sous chacun des deux modèles, **hors du bloc à copier**, Claude indique l'effort
   conseillé pour la session : son estimation, d'après la grille, du travail que
   la réponse propose dans la conversation en cours, hors sous-agents et autres
   conversations, qui tournent à leur propre effort. Le membre le voit ainsi avant
   de lire la réponse, et ne le recopie pas dans sa réponse. Exemple : une
   fonctionnalité à écrire et une revue de sécurité [Extra] (relecture
   indépendante) donnent une session en Élevé, la revue tournant en Extra dans son
   sous-agent.
4. **Les sous-agents** (voir plus bas), listés en fin de réponse.
5. **La prochaine étape, toujours proposée.** Chaque réponse propose la suite,
   comme une question du modèle (« Go pour … ? »), avec la proposition de Claude
   dans le modèle rempli : même quand la tâche demandée est finie (ouvrir la PR,
   tâche suivante de l'étape), et même quand une consigne impose le format de la
   réponse (rapport d'une revue de sécurité) : la proposition suit alors le
   rapport. Le membre n'a jamais à demander « et maintenant ? ».
6. **Le bouton « Go » de l'application.** Dans l'application de bureau Claude
   (onglet Code), quand la réponse contient le modèle, Claude affiche aussi dans
   l'encadré « prochaine étape », sous son message, la question « Valider toutes
   les propositions du bloc ? » et un bouton « Go, tout le bloc ». Un clic vaut
   l'envoi du modèle rempli tel quel : toutes les propositions de Claude sont
   validées. Pour en changer une, le membre copie le bloc, le modifie et l'envoie.
   Dans un terminal, sans encadré, seul le bloc sert.

Exemple de modèle rempli, en bas de réponse :

```text
Q1 (base de la nouvelle branche) : pars de main, à jour

Q2 (revue de sécurité de la PR) : lance-la en sous-agent (relecture indépendante) [Extra]

Q3 (Go pour le plan) : oui
```
Effort conseillé pour la session : Moyen

Pas d'exception : même quand rien ne reste à faire sur le sujet, la question de
la suite propose de clore (archiver, passer à la tâche suivante de l'étape). Dans
le projet d'origine, une dispense pour une réponse « sans aucune question » a été
retirée : le hook de fin de tour ne savait pas la reconnaître, et un bilan qui
laissait des suites s'en réclamait à tort.

Avec le module « garde-fous de Claude Code » : un hook vérifie le modèle à chaque
fin de tour (`docs/outils.md`, « Contrôles de fin de tour ») : modèle vide en haut,
modèle rempli en bas avec les mêmes questions et des propositions à la deuxième
personne, effort conseillé sous chacun des deux blocs (un niveau de la grille,
jamais dans le bloc), ligne vide entre les questions. S'il manque quelque chose,
Claude écrit un message de plus qui corrige, une seule fois par tour. Un message
d'attente n'est pas contrôlé : il est écrit pendant qu'un travail lancé en
arrière-plan, pendant ce tour ou le précédent, n'est pas revenu. Un message qui
attend la réponse du membre n'est pas un message d'attente : il porte le modèle.
Sans ce module, retirer ce paragraphe : le format n'est alors tenu que par cette
règle. Dans le projet d'origine, deux oublis du modèle, dont un après une revue
qui imposait son format, ont décidé de ce contrôle.

### Ce que fait le membre

- Répondre aux questions de Claude par leur étiquette (« Q2 : … »), dans un seul
  message. Les points à soi se numérotent 1), 2), 2a) : Claude les distingue ainsi
  des réponses à ses questions.
- Dire, pour chaque point, si c'est une question, une décision ou une instruction,
  et donner l'ordre et les limites (« une fois ces points traités », « pas dans la
  PR 24 ») : c'est ce qui aide le plus Claude, plus que la numérotation.
- Pour valider toutes les propositions d'un coup, cliquer « Go, tout le bloc »
  dans l'application ; sinon, copier le bloc du bas, le corriger et l'envoyer.
- Ajouter ou changer un crochet pour imposer un autre effort (« Q2 [Élevé] : … »).
- Donner un accord explicite pour lancer le travail (« Go : oui ») : une question
  n'est pas un accord (`CLAUDE.md`, « Façon de travailler »).
- Avec le module « mode boosté », exception : valider un plan du mode boosté.
  Envoyer `mode boosté : go <nom>` **seul dans son message**, jamais dans le
  modèle de réponse (Q1…) : le hook n'active le mode boosté que si le message
  entier est cette phrase. Même chose pour `mode boosté : stop` (skill
  `travailler-en-mode-booste`).
- Avec le même module, pour laisser Claude avancer seul sur un plan, répondre
  « Go en avancée express : oui » en le validant (skill `avancer-en-express`) : il
  décide seul ce que sa grille lui laisse, consigne ces décisions au journal et
  rend un seul message de fin. Le journal y est toujours présenté et gardé
  d'office : sans réponse, tout est gardé ; écrire « annuler D3 » défait une
  décision, jusqu'à la fusion de la PR.

### Niveaux d'effort

Ce sont ceux du réglage d'effort de Claude Code. Plus d'effort : une réflexion plus
poussée, mais plus lente et plus de jetons (`docs/consommation-ia/`). Le niveau
proposé par Claude est une estimation, pas une mesure. Claude peut régler l'effort
de la session sur demande.

| Niveau | Réglage | Pour |
|---|---|---|
| Faible | low | question, lecture, petite correction de document |
| Moyen | medium | modification ciblée (1 à 3 fichiers) avec ses tests, documentation |
| Élevé | high | fonctionnalité (table, migration, API, tests), correction de bug, relecture |
| Extra | xhigh | refonte, problème qui résiste, revue de sécurité, choix d'architecture |

Le niveau Max existe aussi, à réserver aux cas exceptionnels.

Repères, tirés de l'audit des jetons du projet d'origine (la méthode est dans le
module « conversations et jetons » ; refaire la mesure sur son propre projet) :

- **Le crochet ne change pas l'effort tout seul.** C'est une estimation : une
  tâche [Faible] faite dans la conversation principale tourne à l'effort de la
  session. Seul le paramètre d'effort d'un sous-agent, fixé par Claude à son
  lancement, s'applique vraiment ; écrire un niveau dans la consigne ne change
  rien. L'effort de la conversation principale se règle dans l'application.
- **Ce qui coûte.** D'abord la relecture du contexte à chaque réponse, puis son
  écriture dans le cache, loin devant la sortie (réponses et réflexion, la seule
  part que l'effort fait varier). Les requêtes faites avec un très grand contexte
  pèsent bien plus que leur nombre, et reprendre une conversation après une pause
  réécrit tout le contexte dans le cache.
  Premier levier : des conversations courtes, une par PR ou par sujet, et une
  nouvelle conversation au-delà d'environ 200 000 jetons de contexte. Deuxième
  levier : ne pas rouvrir une ancienne conversation pour une petite tâche (la
  renommer, poser une question) ; en ouvrir une nouvelle. Troisième levier : un
  effort plus bas pour les tâches mécaniques, jamais pour les décisions ni les
  relectures. Raccourcir les instructions n'est pas un levier : la part fixe du
  contexte pèse bien plus qu'elles.
- **Ce que Claude écrit ou lit reste dans le contexte**, et se repaie à chaque
  requête : une longue discussion de règles dans une conversation de code coûte
  cher. La mener dans une conversation à part.
- **Revue de sécurité : Extra**, comme le dit le tableau, dans son sous-agent.

### Sous-agents

Un sous-agent est un agent que Claude lance pour une tâche précise ; il ne sait que
ce que Claude lui écrit, et rend un rapport.

- **L'effort élevé va à la conversation principale** : elle seule a tout le
  contexte, et c'est là que se font le plan, les décisions, la vérification des
  rapports des sous-agents et le code.
- **Le critère pour confier une tâche, c'est le volume de lecture, pas l'effort.**
  Une tâche qui se suffit à elle-même et demande de lire beaucoup (chercher dans
  de nombreux fichiers, vérifier une archive) part en sous-agent à l'effort de son
  crochet : elle n'encombre pas la conversation principale, dont chaque réponse
  relit tout le contexte. Une petite tâche (commit, push, une correction, une
  vérification en quelques commandes) reste dans la conversation principale : la
  consigne et la relecture du rapport coûteraient plus qu'elle.
- **Avec le module « orchestration de sous-sessions »** (à l'essai) : une recette
  lourde dans le navigateur part aussi en sous-agent, et sa trace se consulte
  sans l'interrompre (`docs/orchestrer-des-sessions.md`, section 5). Sans ce
  module, retirer ce paragraphe.
- **Une lecture simple part sur Haiku, avec l'agent `lecteur`**
  (`.claude/agents/lecteur.md`, qui fixe `model: haiku` et `effort: low`). Une
  lecture est simple quand son rapport se vérifie sans la refaire : chemins,
  numéros de ligne, extraits.
  - **Lecture en ligne : l'agent `lecteur-web`** (`.claude/agents/lecteur-web.md`,
    Haiku aussi), qui n'a que WebFetch et WebSearch. `lecteur` n'a pas accès à
    Internet, `lecteur-web` n'a pas accès au poste : aucun agent ne réunit une
    page qui pourrait le piéger, un accès aux fichiers et des commandes. La
    consigne donne à `lecteur-web` ce qu'il doit savoir du dépôt (la grille de
    `docs/outils.md`, par exemple), puisqu'il ne peut pas le lire.
  - **À Haiku** : chercher où se trouve quelque chose, lister des fichiers ;
    inventaire (documents, skills, hooks, contrôles) ; lire une documentation ou
    un long document et citer les passages utiles ; compter, recopier des
    valeurs, comparer deux listes ; recueillir les faits sur un outil, sans
    verdict.
  - **Jamais à Haiku** : relecture de PR, relecture structurelle, revue de
    sécurité, `/simplify` ; diagnostic ; décision, plan, verdict sur un outil ;
    écrire du code ou un document ; sujet métier ou réglementaire ; tâche qui a
    besoin du contexte de la conversation. Ces tâches restent sur le modèle de la
    session.
  - **Pas l'agent `Explore`** pour une lecture : il prend le modèle de la
    session, quelle que soit la tâche. Ni un paramètre `model` à l'appel d'un
    sous-agent : il l'emporte sur le modèle fixé dans la définition de l'agent, et
    se perd d'une session à l'autre.
  - **Risques à surveiller.** Haiku peut se tromper sans le dire : Claude
    vérifie les preuves du rapport (rubrique ci-dessous) ; si elles manquent ou ne
    tiennent pas, la tâche revient à la conversation principale. Le coût se juge
    par tâche terminée : une lecture refaite coûte plus que l'écart de prix. Une
    relecture ne se déguise pas en « lecture » pour partir sur Haiku : en cas de
    doute, elle reste sur le modèle de la session.
  - Dans le projet d'origine, la règle précédente (« une recherche pure part sur
    un modèle moins cher », sans agent qui le fixe) ne s'est jamais appliquée :
    aucun sous-agent n'avait tourné sur un autre modèle. Le gain attendu reste
    modeste, le gros des sous-agents étant des relectures.
- **Exception : une relecture indépendante** (relecture de PR, revue de sécurité,
  diagnostic qui résiste) part en sous-agent à effort élevé (Extra pour une revue
  de sécurité, grille ci-dessus), justement parce qu'il ne partage pas le point de
  vue de Claude. Elle est marquée « (relecture indépendante) » dans le modèle.
  `CLAUDE.md` préfère relire dans une nouvelle conversation : le sous-agent en est
  la version possible sans quitter la conversation en cours ; une relecture
  humaine ou en nouvelle conversation reste la meilleure.
- **Avec le module « choix du modèle et de l'effort »** (à l'essai) : le modèle et
  l'effort de chaque rôle suivent `docs/choix-des-modeles.md`, section 3 (Fable en
  Élevé pour concevoir, une branche relue par un autre modèle que celui qui l'a
  écrite). La revue de sécurité y suit ce que le code protège (section 3.3) : son
  modèle, son effort et son périmètre remplacent alors l'Extra et le sous-agent
  de la règle de base, et elle ne tourne pas sur le modèle qui a écrit le code.
  Sans ce module, retirer ce paragraphe.
- **Des tâches indépendantes peuvent tourner en même temps** (deux revues sans
  lien, plusieurs recherches), chacune dans son sous-agent ; jamais deux
  sous-agents qui modifient les mêmes fichiers.
- **Pas de sous-agent** pour une tâche qui a besoin de tout le contexte de la
  conversation (décisions, plan, ce que le membre a dit), ni pour écrire le code
  d'une fonctionnalité : la conversation principale garde le code et les
  décisions ensemble.
- **Claude vérifie ce que rapporte un sous-agent** avant de s'en servir.
- **Audit** : en fin de réponse, Claude liste chaque sous-agent lancé : sa tâche,
  son effort, ce qu'il a consommé, et le dossier de sa trace complète sur le poste
  (`~/.claude/projects/<dossier du projet>/<conversation>/subagents/`). Le rapport
  d'un sous-agent finit par ses preuves : commandes lancées, fichiers lus,
  extraits. Avec le module « conversations et jetons », sa trace lisible est
  archivée après sa conversation, et ses jetons sont comptés avec elle.
- **La consigne d'un sous-agent est archivée en entier** : c'est elle qui permet de
  juger son travail. Elle ne contient donc, comme toute conversation, ni donnée
  réelle ni secret (`CLAUDE.md`).

## Quand Claude Code confie lui-même une tâche

À un autre agent, à une autre session, ou pour plus tard (tâche notée, PR à faire
ensuite) : même méthode. Un agent ne sait rien du projet en dehors de ce qu'on lui
écrit ; le contexte doit donc se suffire à lui-même, sans aucune donnée réelle.

## Une mise en garde

Une bonne demande ne dispense pas de comprendre ce qui est construit : relire le plan,
puis le code, reste indispensable (voir `docs/guide-git.md`, étape 3).

### Erreurs de Claude constatées

Une ligne par erreur de méthode, pour repérer une répétition : à la deuxième,
proposer un contrôle automatique plutôt qu'une phrase de plus (`CLAUDE.md`,
« Façon de travailler »). Chaque ligne dit qui a relevé l'erreur et si c'est une
première occurrence. Les lignes ci-dessous sont des exemples tirés du projet
d'origine, à remplacer par les siennes.

| Date | Erreur | Ce qu'il fallait faire |
|---|---|---|
| JJ/MM/AAAA | Affirmation chiffrée sans vérifier sa source : une conclusion sur le coût tirée d'une comparaison de jetons, alors que le coût figurait dans une autre colonne du même fichier. Relevé par un membre. Première occurrence. | Avant d'affirmer un chiffre, lire la colonne qui répond à la question posée, citer le fichier et la colonne, et dire si c'est vérifié ou déduit. |
| JJ/MM/AAAA | Répartition chiffrée sans contrôle de complétude : un élément oublié dans un classement, d'où des parts fausses. Repéré avant le commit. Deuxième erreur de la famille « chiffre affirmé sans vérification ». | Vérifier qu'une répartition couvre tout : chaque élément classé une fois, et la somme des parts égale au total, avant d'affirmer une part. |
| JJ/MM/AAAA | Session lancée en mode boosté qui rend la main juste après le rapport d'une revue (`/security-review`), sans envoyer son rapport à la conversation qui l'a lancée : trois sessions sur trois, dont une malgré une consigne qui l'interdisait. Même famille qu'un oubli du modèle de réponse après une revue qui imposait son format (consigne de format suivie comme une fin). | Envoyer le rapport par message avant de rendre la main, comme l'exige chaque consigne (skill `travailler-en-mode-booste`, section 8, « Rapport par SendMessage »). Relance d'office par message (même passage du skill). Contrôle automatique : `turn_guard.py` refuse une fois la fin du tour d'une session lancée dont la consigne demande un rapport, tant qu'aucun message « Rapport de la PR … » n'est parti (`docs/outils.md`, « Contrôles de fin de tour »). Rejoué sur les vraies conversations du projet d'origine : deux des trois arrêts sont refusés ; le troisième était une attente de tests en arrière-plan, que le contrôle laisse passer à juste titre. |

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- Série vidéo « How To Become a 10x AI-Native Developer » de @youraveragetechbro
  (épisode 6) : la demande en trois parties, et la mise en garde finale.
- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : la reformulation de la demande.
- « Répondre à Claude Code » : pratique du projet d'origine (réponses segmentées par
  point), mise en règle après plusieurs points perdus dans de longues réponses.
