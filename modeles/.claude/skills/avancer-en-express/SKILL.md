---
name: avancer-en-express
description: "À suivre quand un membre valide un plan en avancée express, et d'office en mode boosté. Claude avance seul sur ce que sa grille lui laisse (recueil, analyse, règle existante appliquée, choix réversibles), consigne chaque décision prise seul dans un journal, met de côté ce qui revient à un humain (métier, sécurité, données personnelles, montants, isolation, outils, CLAUDE.md et hooks, envois) et présente tout dans un seul message de fin. En mode boosté, tranche seul tout cas hors de la liste des arrêts, avec une ligne « à valider ». Aucun envoi n'est relâché hors mode boosté."
---

# Avancer en express

Module « mode boosté et avancée express », à l'essai (`docs/outils.md`, « Avancée
express » ; `docs/questions-ouvertes.md`). But : que le membre n'intervienne
qu'aux étapes qui ont un vrai enjeu de validation humaine. Constat d'origine : dans
le projet d'origine, une revue des ressources de veille l'a fait intervenir à de
nombreuses étapes qui pouvaient tourner seules (transcription, fiches, classement proposé, évaluation des
outils).

L'avancée express relâche une seule chose : les décisions prises **pendant** le
travail, une fois le plan validé. Elle ne relâche **aucun envoi** : envoyer une
branche ou ouvrir une PR demande toujours l'accord habituel, sauf en mode boosté
(skill `travailler-en-mode-booste`). C'est pourquoi le hook `push_guard.py` n'a pas
à la connaître. Tout le reste de `CLAUDE.md` et des skills s'applique.

## 1. Activation

- Le plan se présente comme d'habitude (`CLAUDE.md`, « Façon de travailler » :
  reformulation en trois parties, ce qui sera touché). Rien n'est modifié avant sa
  validation : l'avancée express ne supprime pas cet accord, elle le rend unique.
- Le membre la demande en validant le plan, dans sa réponse : « Go en avancée
  express : oui ». Elle vaut pour toute demande d'accord sur un plan. Claude peut
  la proposer comme une question du modèle de réponse quand le plan s'y prête,
  mais ne pré-remplit jamais « oui » dans le modèle rempli : le bouton « Go, tout
  le bloc » valide les propositions de Claude, donc ne l'active jamais. Seul le
  membre écrit ce « oui » ; sans lui, le travail suit le mode normal.
- En mode boosté, elle s'applique d'office : la validation `mode boosté : go <nom>`
  en tient lieu, y compris dans les sessions lancées par la conversation validée
  pour préparer une PR (section 7).
- Elle vaut pour la tâche du plan validé, dans la conversation où il a été validé,
  et s'arrête avec le message de fin (section 6). Une nouvelle tâche, ou une
  nouvelle conversation, repart en mode normal.

## 2. La grille

Trois classes :

- **Libre** : aucun effet sur le dépôt, rien ne sort du poste. Pas de ligne au
  journal ; le message de fin dit ce qui a été fait.
- **Seul** : Claude décide, écrit une ligne au journal (section 5), et la décision
  doit être **réversible** : locale, rien d'envoyé, dans son propre commit ou dans
  un fichier que Claude a lui-même créé pendant la session (document de travail,
  fichier du dossier temporaire de Claude). Une décision qu'on ne peut pas défaire
  n'est jamais « Seul » (ligne 19). Rien n'est écrit dans la mémoire de Claude
  (ligne 16).
- **Humain** : mis de côté jusqu'au message de fin, ou **arrêt** immédiat
  (section 3).

| N° | Cas | Classe | Règle qui le fonde |
|---|---|---|---|
| 1 | Lire, chercher, mesurer, lancer le lint et les tests, sans rien télécharger (dépendances déjà installées) | Libre | `CLAUDE.md`, « Façon de travailler » : « Lance toi-même les vérifications possibles » |
| 2 | Transcrire, résumer, extraire des images, sur le poste, avec un outil déjà installé et un modèle déjà en cache ; résultats dans le dossier temporaire de Claude, hors du dépôt | Libre | skill `revue-des-ressources`, section 1 (rien n'est installé ni téléchargé) ; `CLAUDE.md`, « Interdits » |
| 3 | Classer, proposer, recommander | Libre : c'est une proposition, le membre tranche | skill `revue-des-ressources`, section 2 |
| 4 | Lancer un sous-agent en lecture seule (agent `lecteur` pour les fichiers, `lecteur-web` pour la lecture en ligne) : recherche, lecture en ligne, évaluation d'un outil sans rien installer ; consigne et recherches sans nom de membre, sans donnée client ni secret | Seul | `docs/guide-prompting.md`, « Sous-agents » ; skill `revue-des-ressources`, section 4 ; `CLAUDE.md`, « Sécurité et données personnelles » |
| 5 | Appliquer une règle existante qui ne laisse qu'un choix (ranger une décision dans un document thématique, actualiser « Dernière mise à jour ») | Seul, la règle citée au journal | la règle elle-même ; **règle nouvelle** : hors avancée express, ce choix attend l'accord |
| 6 | Choix de mise en œuvre réversible, dans les fichiers prévus au plan, hors zone sensible (nom, découpage interne, formulation, ordre des commits) | Seul | `CLAUDE.md`, « Avant d'écrire du code » : choix documentés dans la PR ; **règle nouvelle** : sans accord à chaque choix |
| 7 | Créer le document de travail d'une tâche validée (`docs/revue-<sujet>.md`, non committé) | Seul | ligne 5, skill `revue-des-ressources`, section 1 |
| 8 | Ajouter un piège constaté à un skill, en mode boosté seulement | Seul, avec garde-fous | skill `travailler-en-mode-booste`, section 9 |
| 9 | Question métier ou réglementaire | Humain | `CLAUDE.md`, « Documentation du projet » ; `docs/points-a-valider.md` |
| 10 | Ce qui approche la ligne rouge produit | **Arrêt** | `CLAUDE.md`, « Ligne rouge produit » |
| 11 | Tout choix dans une zone sensible (connexion, droits, saisies, requêtes en base, fichiers, services extérieurs, montants, données personnelles) que le plan ne fixe pas en toutes lettres ; sécurité | Humain ; un incident est un **arrêt** | `CLAUDE.md`, « Sécurité et données personnelles » ; `docs/securite.md` |
| 12 | Données personnelles (collecte, conservation, journalisation, valeur inconnue dans la vérification d'une archive) | Humain | `CLAUDE.md`, « Sécurité et données personnelles » ; skill `archiver-les-conversations`, section 3 |
| 13 | Montants, calculs <à adapter : calculs sensibles du métier> | Humain | `CLAUDE.md` (zone sensible, `Decimal`) |
| 14 | Isolation des données (entre locataires, entre utilisateurs) | Humain | `CLAUDE.md`, « Isolation des données » |
| 15 | Nouvelle dépendance, outil, plugin, MCP, skill extérieur ; tout téléchargement (modèle de transcription compris) | Humain | `CLAUDE.md`, « Interdits » ; `docs/outils.md` |
| 16 | `CLAUDE.md`, hooks, `.claude/settings.json`, réglages de l'application, mémoire de Claude | Humain | `CLAUDE.md`, « Interdits » et « Façon de travailler » (leçons proposées sans les appliquer seul, sauf la ligne 8) |
| 17 | Tout envoi de branche, ouverture de PR ou autre écriture sur GitHub (description, commentaire, étiquette, `gh api`), sauf, en mode boosté, l'envoi et l'ouverture des PR du plan | Humain | `CLAUDE.md`, « Façon de travailler » (accord avant tout envoi) ; skill `travailler-en-mode-booste` |
| 18 | Fusion, fusion automatique, envoi sur `main` | Interdit, même sur demande | `CLAUDE.md`, « Interdits » ; hook `push_guard.py` |
| 19 | Action irréversible ou difficile à défaire : supprimer un fichier (suivi ou non, `.env` et document de travail compris), `git clean`, `git reset --hard`, supprimer une entrée de `git stash` (pile partagée entre les copies de travail), supprimer des volumes Docker, réécrire un historique déjà envoyé, envoi forcé | Humain | skill `completer-une-pr-empilee` ; **règle nouvelle** : nommée ici, car « Seul » exige le réversible |
| 20 | Trancher une question ouverte, ou contredire une décision écrite | Humain | `CLAUDE.md`, « Documentation du projet » ; `docs/questions-ouvertes.md` |
| 21 | Test qui échoue, vérification à faire taire | Humain : jamais affaiblir | `CLAUDE.md`, « Tests » et « Interdits » |
| 22 | Tâche nouvelle repérée en passant ; fichier, migration ou marqueur `RACCOURCI` que le plan ne prévoit pas (hors fichier qu'une règle désigne, ligne 5) | Humain : proposé, pas fait | `CLAUDE.md`, « Avant d'écrire du code » : rien de plus que demandé |
| 23 | Lancer une revue (`/simplify`, relecture structurelle, `/security-review`) que le plan validé ne prévoit pas | Humain | skill `preparer-la-pr`, sections 1 et 2 (chaque revue est proposée, puis lancée après accord) |
| 24 | Doute entre « Seul » et « Humain » | Humain | `CLAUDE.md`, en tête : « En cas de doute, demande avant d'agir » |

Un cas qui relève de plusieurs lignes prend la plus stricte. Une ligne « Seul » ne
vaut que si toutes les règles qu'elle touche sont tenues :
une règle qui laisse deux choix, ou qu'il faut interpréter, rend le cas « Humain »
(ligne 24).

En mode boosté, un cas « Humain » n'est mis de côté que s'il est dans la liste des
arrêts du skill `travailler-en-mode-booste` (section 5) : ligne rouge produit,
dépendance ou téléchargement, données personnelles et secrets, `CLAUDE.md`, hooks,
réglages et mémoire, action irréversible, refus de fond d'un hook, panne qui
persiste après une relance. Les autres (lignes 9, 11 hors incident, 13, 14, 20 à
24) sont tranchés seul, avec l'option la plus prudente, un test qui la prouve, son
propre commit et une ligne « à valider » au journal (section 5).

## 3. Mettre de côté ou arrêter

- **Mettre de côté** (cas « Humain » ordinaire) : Claude note la question, continue
  ce qui n'en dépend pas, et la pose dans le message de fin. Ce qui en dépend
  attend.
- **Arrêter tout de suite** et prévenir le membre : ligne rouge produit (ligne 10),
  incident de sécurité (ligne 11 ; il s'inscrit aussitôt dans `docs/securite.md`),
  ce que les « Interdits » de `CLAUDE.md` refusent, et tout refus d'un hook.
- En mode boosté, seuls les cas de la liste des arrêts arrêtent la chaîne ; les
  autres cas « Humain » sont tranchés seul, avec une ligne « à valider » (skill
  `travailler-en-mode-booste`, section 5).

## 4. Ce qui ne change pas

- La validation du plan au départ, et la règle « rien de plus que demandé ».
- Hors mode boosté, l'accord avant chaque envoi et chaque ouverture de PR.
- Lint, tests, revues prévues par `preparer-la-pr`, preuves et « Non vérifié /
  risques » dans chaque rendu.
- Le format des réponses (`docs/guide-prompting.md`, « Répondre à Claude Code »).

## 5. Le journal des décisions prises seul

Une ligne par décision « Seul » (lignes 4 à 8 de la grille) :

| N° | Décision | Grille | Règle appliquée | Alternative écartée | Pour revenir dessus | Avis du membre |
|---|---|---|---|---|---|---|
| D1 | … | ligne 6 | `<fichier>`, « <section> » | … | `git revert <commit>`, ou le fichier à corriger | gardée d'office |

- **Où** : pendant la session, dans le brouillon de la description de la PR
  (dossier temporaire de Claude, le fichier que reçoit `--body-file`, skill
  `preparer-la-pr`). Il est recopié dans le message de fin, donc archivé avec la
  conversation (skill `archiver-les-conversations`). À l'ouverture de la PR, il va
  dans la rubrique « Choix », sous le titre « Décisions prises seul (avancée
  express) » : le relecteur le voit. Tâche sans PR : section « Décisions prises
  seul » du document de travail.
- **Pour revenir dessus** : la commande ou le geste qui défait la décision. Une
  décision qui touche des fichiers a son propre commit, défait par `git revert`.
- **« à valider »** (mode boosté) : un cas « Humain » tranché seul porte « à
  valider » dans la colonne « Avis du membre », pas « gardée d'office ». Ces lignes
  viennent en tête du bilan et du message de fin ; sans réponse, elles restent « à
  valider » jusqu'à la relecture de la PR, qui les garde ou les annule.
- Ni donnée client ni secret, comme dans toute conversation (`CLAUDE.md`).

## 6. Le message de fin

Un seul message, au format de `docs/guide-prompting.md` (« Répondre à Claude
Code »), qui présente dans cet ordre :

1. ce qui a été fait (classes « Libre » et « Seul »), avec les preuves ;
2. le résultat de la tâche (proposition, rapport, diff) ;
3. le journal (section 5) ;
4. les questions mises de côté (cas « Humain »), chacune avec la recommandation de
   Claude ;
5. ce qui n'a pas été vérifié, les risques.

Dans le modèle de réponse : une question par cas « Humain ». Le journal n'y a pas
de question : il est **gardé d'office** :

- le journal est toujours présenté dans le message de fin, même quand le membre ne
  répond qu'aux autres questions ;
- sans réponse du membre sur une décision, elle est gardée : la colonne « Avis du
  membre » porte « gardée d'office » ;
- le membre peut écrire « annuler D3 » à tout moment, jusqu'à la fusion de la PR :
  Claude défait la décision (commit de correction si la PR est ouverte, skill
  `completer-une-pr-empilee`), la marque « annulée » dans la colonne « Avis du
  membre » et met à jour la rubrique « Choix » de la PR ;
- après la fusion, défaire une décision passe par une nouvelle PR.

Il peut aussi répondre « explique Qn » pour un point détaillé à part.

## 7. En mode boosté

L'avancée express s'applique d'office (skill `travailler-en-mode-booste`) : chaque
session de PR tient son journal et le rend dans son rapport ; la conversation
validée les réunit dans le bilan de fin de chaîne, les lignes « à valider » en
tête (section 5). Les PR sont alors déjà ouvertes :
revenir sur une décision se fait par un commit de correction, avant la fusion
(skill `completer-une-pr-empilee`).

## 8. Exemple : la revue des ressources

Skill `revue-des-ressources`, en avancée express :

1. **Validation du plan, un seul échange** : le membre donne les ressources (captures,
   liens) et ce qu'il en attend (section 1 du skill), et répond « Go en avancée
   express : oui ».
2. **Recueil, sans intervention** : document de travail (ligne 7), transcription
   locale (ligne 2), planches-contact, c'est-à-dire des images tirées de la vidéo
   (ligne 2, si l'outil est déjà installé), fiches, vérification de ce qui est
   déjà décidé (ligne 1), classement proposé (ligne 3), évaluation des outils
   classés D par des sous-agents en lecture seule, sur le modèle de la session
   (ligne 4), rapports vérifiés par
   Claude. Mis de côté : un modèle ou un outil à télécharger (ligne 15). Une
   information privée vue sur une capture n'est jamais recopiée : notée « à
   recadrer », et inscrite au journal.
3. **Un seul message** (section 6) : fiches, classement, rapports sur les outils,
   une recommandation par point avec sa question (Q1… dans l'ordre A, D, B, C ; les
   C ensemble), journal, questions mises de côté. Il remplace la revue « un point
   par message » de la section 3 du skill ; « explique Qn » rouvre un point.
4. **Les décisions restent au membre.** Ses réponses valent accord pour appliquer
   sur une branche locale (sections 5 à 7 du skill) ; Claude présente ensuite le
   diff et le journal avant tout envoi.

Exemple de journal :

| N° | Décision | Grille | Règle appliquée | Alternative écartée | Pour revenir dessus | Avis du membre |
|---|---|---|---|---|---|---|
| D1 | Transcription avec le modèle déjà en cache | ligne 2 | `revue-des-ressources`, section 1 : rien n'est installé ni téléchargé | télécharger un modèle plus précis (mis de côté, ligne 15) | relancer après accord | gardée d'office |
| D2 | Nom d'outil mal écrit sur une capture rapproché du bon outil, homonyme écarté | ligne 5 | `revue-des-ressources`, « Pièges constatés » : noms approximatifs | l'homonyme | corriger la fiche, relancer le sous-agent | gardée d'office |
| D3 | Faits sur les outils D recueillis par deux agents `lecteur` (Haiku), en lecture seule | ligne 4 | `docs/guide-prompting.md`, « Sous-agents » : lecture simple sur Haiku | un seul sous-agent sur le modèle de la session | relancer | gardée d'office |

## Sources d'inspiration

Aucune source extérieure : procédure tirée d'une revue des ressources du projet
d'origine, où le membre est intervenu à de nombreuses étapes qui pouvaient tourner
seules.
