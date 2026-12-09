# Sécurité

Mesures techniques de sécurité, risques connus des postes de travail, incidents de
sécurité. Complète `docs/plan-et-decisions.md`. Les obligations légales sont dans
`docs/conformite.md` ; les règles de sécurité du code sont dans `CLAUDE.md`
(« Sécurité et données personnelles »).

À lire avant de toucher une zone sensible (connexion, droits, saisies, requêtes en
base, fichiers, services extérieurs, montants, données personnelles, secrets : la
liste qui impose `/security-review` dans `CLAUDE.md`), et **tout de suite** en cas
d'incident (secret exposé, accès suspect, fuite de données). À mettre à jour à chaque
mesure décidée ou mise en place, risque identifié, incident ouvert ou clos.

Le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt est aussi
une zone sensible, réglages de Claude Code compris (`CLAUDE.md`, « Sécurité et
données personnelles » ; à l'essai).

Frontière avec `docs/conformite.md` : quand la loi impose une mesure de sécurité,
l'obligation est décrite là-bas et sa mise en œuvre technique ici, chacune renvoyant
à l'autre.

Dernière mise à jour : JJ/MM/AAAA.

## En cas d'incident

- **Secret exposé** (`.env` poussé sur GitHub, clé collée dans un message…) : le
  changer immédiatement (le retirer de l'historique ne suffit pas), prévenir
  l'équipe (`docs/guide-git.md`, « En cas de problème »), puis l'inscrire ci-dessous
  dans « Incident en cours ».
- **Fuite de données personnelles** : l'obligation de notification relève du RGPD
  (`docs/conformite.md`) ; l'inscrire aussi ci-dessous.
- Une entrée d'incident donne : la date, ce qui a été exposé (jamais la valeur du
  secret ni la donnée elle-même), ce qui a été fait, qui doit encore agir, le statut.
  Une fois clos, l'incident passe dans « Incidents clos ».

## Incident en cours

Aucun.

## Mesures en place

Choix et raisons : `docs/architecture.md` ; décisions produit :
`docs/decisions-produit.md`. Chaque mesure dit quel test la vérifie.

| Domaine | Mesure | Vérifiée par |
|---|---|---|
| <à adapter : par exemple isolation des données, compte de la base, accès à l'API, connexion, sessions, mots de passe, journal d'audit> | | |
| Compte de la base (module backend) | L'application se connecte avec un compte qui ne peut que lire et écrire des lignes ; le propriétaire des tables ne sert qu'aux migrations | `backend/tests/test_database.py` |
| Isolation entre locataires (module « plusieurs entreprises clientes ») | Données lues et écrites seulement dans le locataire courant, par le code (manager filtré, écritures vérifiées) puis par la base (Row-Level Security sur chaque table de données métier) | `backend/tests/tenants/` |
| Journal du serveur de base (module backend) | Ni texte ni détail des requêtes refusées (`log_min_error_statement=panic`, `log_error_verbosity=terse`) : une saisie refusée n'y laisse pas ses valeurs | `backend/tests/test_database.py` |
| Données envoyées à un service extérieur (si le projet en appelle un ; `docs/architecture.md`, « Appels à un service extérieur ») | Ni cookie ni donnée de session ; le journal ne garde que le type d'erreur et le code HTTP. Le seul texte libre saisi qui part est contrôlé avant l'envoi : s'il contient une donnée personnelle (nom d'une personne connue de l'application, email, IBAN, longue suite de chiffres), il est refusé et rien n'est envoyé ; le service qui le reçoit le contrôle de nouveau, en seconde barrière | tests des deux côtés, dont un qui vérifie que seul ce texte part, sans session ni identité |

Limites connues : <à adapter : raccourcis en place (marqueurs `RACCOURCI`), ce que
le journal d'audit ne trace pas, ce qui n'est pas encore chiffré…>

### Risques connus

| Risque | Ce qui pourrait arriver | Conduite à tenir |
|---|---|---|
| <à adapter : risques relevés par les revues de sécurité, sous le seuil d'une correction> | | |
| Row-Level Security (module « plusieurs entreprises clientes ») : elle arrête un oubli de filtre, pas une injection SQL | Le compte de l'application peut réécrire lui-même le réglage du locataire courant : une injection SQL pourrait choisir un autre locataire. | Jamais de SQL construit par concaténation (`CLAUDE.md`) ; l'ORM et les requêtes paramétrées restent la protection contre l'injection. |
| Row-Level Security : point de sauvegarde manuel annulé après la sortie d'un locataire | `transaction.savepoint()` ouvert dans un locataire, puis `savepoint_rollback()` après en être sorti : l'annulation ramène ce locataire sur la connexion. Le filtre du code refuse toujours, mais du SQL brut verrait ce locataire. | Ne pas gérer de point de sauvegarde à la main : `transaction.atomic()` s'emboîte correctement avec `tenant_context` (rappel dans `backend/tenants/context.py`). |
| Row-Level Security : fonction de connexion exécutée avec les droits du propriétaire | Une modification maladroite de la fonction qui donne le locataire d'un email tournerait avec tous les droits, et le propriétaire est super-administrateur sur les postes et en CI. | Relire toute modification de cette fonction avec ce risque en tête ; au déploiement, propriétaire non super-administrateur. |
| Texte cherché placé dans l'adresse (module backend) | Une recherche passée en paramètre d'adresse (`GET /api/<liste>?q=...`) place un nom ou un email dans l'adresse, que le serveur web, tout proxy et tout outil qui enregistre les adresses écrivent dans leurs journaux d'accès. | Avant le pilote : journaux d'accès sans les paramètres d'adresse, ou recherche envoyée dans le corps de la requête (`docs/listes-de-controle.md`, « Avant le pilote »). |
| Plusieurs onglets ouverts sur un poste partagé (module interface) | X se déconnecte dans un onglet, Y s'y connecte : l'autre onglet affiche toujours X, mais ses appels passent avec la session de Y, et une action y serait inscrite au journal d'audit au nom de Y. Le risque grandit dès qu'un écran permet d'agir (archiver, changer de responsable). | Message aux autres onglets à chaque connexion et déconnexion (`BroadcastChannel`, sans donnée personnelle), et session relue au retour sur un onglet ; la page de X n'est pas rouverte pour Y. Reste un court intervalle (message pas encore reçu, navigateur sans `BroadcastChannel`), fermé dans le projet d'origine par l'en-tête de la personne attendue : chaque appel de l'interface porte `X-Expected-User`, que le backend vérifie avant toute action ; une requête dont l'onglet attend une autre personne est refusée (401), et une action de l'onglet de X n'est jamais inscrite au nom de Y (`ecrire-du-typescript`, « Données de l'API »). À mettre en place avant le premier écran qui ouvre une fiche (consultation inscrite au journal) ou modifie des données. Exception connue : un rechargement sous la fenêtre de reconnexion rouvre l'adresse affichée, déjà visible dans la barre d'adresse ; la règle de portée (404) protège les données. |
| Page d'une session expirée gardée en mémoire (module interface) | Pour ne pas perdre la saisie, la page reste montée sous la fenêtre de reconnexion : son contenu reste lisible avec les outils du navigateur par qui accède au poste. | Page masquée (`hidden`) sous une fenêtre opaque : ni affichée, ni imprimée, ni trouvée par une recherche, et l'onglet porte le titre de la fenêtre. Supplément faible : le contenu était déjà affiché avant l'expiration. Une déconnexion volontaire démonte tout. |
| Mot de passe recopié dans l'attribut `value` du HTML (module interface) | React recopie la saisie d'un champ contrôlé dans l'attribut : le mot de passe apparaît dans les instantanés de la page (traces de test, outil de suivi des erreurs). | Champs de mot de passe non contrôlés ; aucun outil de relecture de session sans filtrage des champs. |
| Page de connexion affichable dans le cadre d'un autre site (module interface) | Django protège ses propres réponses (`X-Frame-Options`), pas la page de l'interface, servie par un autre serveur. | En-tête `Content-Security-Policy: frame-ancestors 'none'` sur le serveur de l'interface, vérifié de bout en bout. |

Un risque accepté s'écrit avec sa date, son décideur, la raison, et la condition qui
le ferait revoir (« à revoir si un poste devient partagé »). Une mesure ou un
garde-fou dit toujours ce qu'il ne couvre pas : la liste de ce qui reste ouvert vaut
mieux qu'une protection crue complète.

## Mesures à mettre en place avant le premier client

- OWASP Top 10, chiffrement, sauvegardes testées, analyse des dépendances et du code
  dans la CI (`docs/outils.md`), test d'intrusion externe.

## Revue de sécurité de tout le code (avant le MVP)

Méthode du projet d'origine, appliquée à la demande de l'équipe sur tout son
backend, avant d'entrer dans le MVP stress-testé, en plus des
`/security-review` de chaque PR (case de `docs/listes-de-controle.md`). Une
section datée par revue, à la suite :

- **Plusieurs relectures indépendantes**, une par domaine (par exemple connexion
  et sessions ; isolation et Row-Level Security ; chaque module ; service
  extérieur, Docker et CI), sur tout le code tel qu'il est au haut de la pile.
- **Chaque constat important reproduit par un test**, avec des données fictives,
  sur la base Docker locale ; `pip-audit` sur les dépendances.
- **Constats dans un tableau** : n°, gravité, ce qui pourrait arriver, preuve
  (reproduit, ou lecture du code), suite (corrigé par quelle PR, ou étape qui le
  traitera). Ce qui a été vérifié et écarté est dit aussi, comme les durcissements
  sans faille aujourd'hui, renvoyés à une liste de contrôle.
- **Corrections dans l'ordre décidé**, inscrit dans `docs/listes-de-controle.md` :
  une PR `fix/` par sujet, chacune dans sa propre conversation, commençant par le
  test qui reproduit la faille (skill `corriger-un-bug`), avec `/security-review`
  avant la PR. Les décisions qui en découlent vont dans leurs documents
  (`docs/architecture.md`, `docs/decisions-produit.md`).

Avec le module « choix du modèle et de l'effort » (à l'essai) : le modèle et
l'effort de la relecture de chaque domaine suivent ce que ce domaine protège
(`docs/choix-des-modeles.md`, section 3.3). Sans ce module, retirer ce
paragraphe.

## Risques connus des postes de travail

- **Conversations avec Claude Code enregistrées en clair** : chaque conversation est
  gardée sur le poste, non chiffrée, avec tout ce que Claude a lu ou affiché
  (contenu de fichiers, `.env` compris s'il le lit, résultats de commandes).
  Protection : les droits du compte de l'ordinateur. Leur version lisible archivée
  dans le dépôt écarte les résultats et les contenus de fichiers, et passe gitleaks
  et une recherche de données personnelles avant chaque commit (skill
  `archiver-les-conversations`). Pistes : interdire à Claude de lire les `.env`,
  chiffrer les disques des postes.
- **Envois vers `main`.** Le hook local `no-commit-to-branch` empêche de committer
  sur `main`, pas d'y envoyer une autre branche (`git push origin feat/x:main`), et
  le plan gratuit de GitHub ne protège pas `main` sur un dépôt privé. Protections :
  un hook Git `pre-push` sur chaque poste pour les envois des humains ; pour
  Claude, le module « garde-fous de Claude Code » (hook `push_guard.py`,
  `docs/outils.md`, « Mode boosté »), qui refuse tout envoi vers `main` et toute
  fusion de PR, ne voit que les commandes de Claude et, en mode boosté, refuse
  aussi tout envoi hors des branches du plan validé ; la règle GitHub dès que le
  plan le permet. Le hook exige une forme simple de tout envoi ou ouverture de PR
  (l'envoi seul, sur une ligne simple) et refuse le reste. Restent ouverts, faute
  de pouvoir chercher un à un tous les envois dangereux (`docs/outils.md`,
  « Mode boosté ») :
  - un texte exécuté par un autre programme (`bash -c "…"`, `eval '…'`, script) ;
  - `git` ou `push` écrit autrement (alias, variable) ;
  - un réglage de Git posé hors de la commande (`git config`, `export`,
    `.git/config`) ;
  - `gh api` qui déplace `main` sans les mots `push`, `merge` ou ` pr ` ;
  - en PowerShell 5.1, un envoi ou une fusion cachés par un `"` entre
    apostrophes (`gh pr 'mer"ge' 12`).

  Ces hooks protègent des erreurs, pas d'une fraude. <à adapter : ce qui est en
  place, et depuis quand.>
- **Données client** : la règle « aucune donnée client dans une conversation avec une
  IA » (`CLAUDE.md`) protège aussi les archives de conversations.
- **Bibliothèque d'images d'un poste qui fait une revue des ressources** (module
  « veille »). La revue extrait des images de vidéos venues d'Internet avec Pillow
  (skill `revue-des-ressources`, section 1) : elle traite des fichiers venus de
  l'extérieur. Dans le projet d'origine, un poste avait une version touchée par un
  avis critique (GHSA-v9pv-5gc8-w2m6, versions 11.0.0 à 12.3.0), mise à jour le
  jour même. Règle : Pillow 13.0.0 ou plus, toujours la dernière version, sur tout
  poste qui fait une revue des ressources ; vérification :
  `python -m pip show pillow`.
- **Hooks de Claude Code et environnement Python d'un dossier parent** (module
  « garde-fous de Claude Code », risque accepté dans le projet d'origine). Les
  hooks `conversation_guard.py`, `stack_guard.py`, `project_guard.py`,
  `turn_guard.py`, `push_guard.py`, `pr_followup_guard.py` et
  `skill_reminder.py` (`docs/outils.md`) sont lancés par `uv run --no-project`,
  avant chaque message, au démarrage de chaque session, à chaque fin de tour,
  avant les commandes d'envoi ou après chaque modification de fichier. Cette commande prend un
  environnement Python (`.venv`) trouvé dans le
  dossier courant ou dans un dossier parent, et l'option `-I` de Python n'empêche
  pas ses fichiers `.pth` de s'exécuter. Sous Windows, tout compte du poste peut
  créer `C:\.venv` : sur un poste partagé, un autre compte pourrait ainsi faire
  exécuter son code sous l'identité du membre, à chaque message. L'option
  `--isolated` d'uv supprime ce risque, mais ajoute environ 250 ms à chaque
  message. Décision du projet d'origine : ne pas l'ajouter, ses postes étant
  personnels. À revoir si un poste devient partagé ; vérification simple : aucun
  dossier `.venv` dans les parents du dépôt (`C:\`, `C:\Users\<compte>\`…).
- **Remote Control des sessions lancées** (risque accepté dans le projet
  d'origine). Une session lancée par une conversation qui a le Remote Control le
  reçoit aussi (`docs/guide-prompting.md`, « Le Remote Control suit les sessions
  lancées ») : elle est reliée au même compte claude.ai que la conversation de
  départ, et rien d'autre n'est exposé. Chaque activation passe par l'approbation
  du membre dans l'application, sauf si le membre a autorisé l'outil dans ses
  réglages personnels : Claude peut alors allumer ou éteindre le Remote Control
  de toute session du membre sans le lui demander.

## Incidents clos

Aucun pour l'instant.
