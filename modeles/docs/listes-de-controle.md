# Listes de contrôle par étape

Ce qui doit être vrai pour qu'une étape soit terminée. Les décisions et leurs raisons
sont dans les autres documents (index dans `docs/index-des-documents.md`) ; ce document
dit seulement comment vérifier qu'elles sont appliquées.

Dernière mise à jour : JJ/MM/AAAA.

## Mode d'emploi

- Lire la liste de l'étape **au début** de l'étape, puis avant de la déclarer terminée.
- Une étape se clôt par une PR `docs: clôture de l'étape ...` qui coche les cases,
  chacune avec sa preuve (commande et résultat, lien vers la PR, capture d'écran).
- Une case non cochée est soit traitée, soit **explicitement repoussée** à une étape
  nommée, avec sa raison.
- À chaque clôture, lister les raccourcis prévus pour l'étape suivante :
  `git grep -n "RACCOURCI (avant <étape>)" -- ':!docs/archives'` (les conversations
  archivées citent le marqueur sans être du code). Chacun est traité ou repoussé.
- Les suites d'une revue (sécurité, structure, relecture) qui ne sont pas traitées
  dans la PR deviennent des cases de l'étape concernée, datées, avec leur origine :
  « (revue de sécurité de la PR « Connexion », JJ/MM/AAAA) ». Rien ne reste
  seulement dans le rapport de la revue.
- Une répétition tolérée devient une case : « factoriser au troisième usage », avec
  les deux endroits déjà écrits. Au troisième, la case est traitée.

## Mise en place

- [ ] `CLAUDE.md` adapté au projet ; skills de `.claude/skills/` relus ; tableau
      « Procédures » cohérent avec les skills présents.
- [ ] Hooks pre-commit installés sur chaque poste (`pre-commit install`).
- [ ] Double authentification activée pour tous les membres.
- [ ] Alertes Dependabot activées sur le dépôt.
- [ ] Documents de `docs/` adaptés (repères `<à adapter>` traités).

## Étape 1 : préalables

- [ ] CI en place ; chaque vérification prouvée par un essai qui échoue.
- [ ] Backend initialisé : démarre dans Docker, se connecte à sa base, répond sur une
      adresse de santé ; une variable d'environnement absente fait refuser le
      démarrage.
- [ ] Deux comptes de base : le propriétaire (migrations) et l'application (lignes
      seulement) ; les tests tournent avec le compte de l'application.
- [ ] Modèle d'utilisateur propre au projet créé avant la première migration des
      utilisateurs.
- [ ] Connexion, sessions et API fermée par défaut (seules quelques adresses
      publiques, sans donnée, vérifiées par un test).
- [ ] Limitation des essais de connexion : compteurs en base (un cache peut être
      vidé par un flot d'essais), limite stricte par couple email et poste,
      plafond plus haut par email seul et par poste, un essai refusé compté nulle
      part ; changement de son mot de passe limité en échecs, chaque échec inscrit
      au journal d'audit, même réponse que le mot de passe actuel soit bon ou non
      quand le nouveau est refusé.
- [ ] Données fictives de démonstration par une commande qui passe par les vrais
      services, refusée hors développement et sur toute base qui n'est pas locale
      (`docs/architecture.md`, « Données fictives de démonstration » ; skill
      `lancer-la-demo`, modules backend et interface).
- [ ] (Plusieurs locataires) Isolation : accès filtré qui échoue sans locataire
      courant, écritures vérifiées, Row-Level Security sur chaque table métier, un
      test qui échoue si une table l'oublie.
- [ ] Un service unique de visibilité, et un outil de test qui crée un jeu de données
      fictif complet en une ligne.
- [ ] Journal d'audit : on ne fait qu'y ajouter des lignes, dans la même transaction
      que l'action, sans donnée personnelle.

## <à adapter : étapes fonctionnelles du projet>

## Démarrage du frontend

- [ ] Système de design défini une fois dans la configuration de Tailwind : couleurs
      (une seule couleur d'accent), police, tailles, espacements, arrondis.
- [ ] Base de composants choisie avec la grille de `docs/outils.md`.
- [ ] npm audit dans la CI.
- [ ] Règles eslint : pas de `any`, pas de conversion forcée non vérifiée, cas
      exhaustifs, pas de `console.log` dans le code livré.
- [ ] Schéma OpenAPI de l'API écrit dans un fichier committé, jamais servi par
      l'application (`export_openapi`).
- [ ] Types de l'interface générés depuis ce schéma, et vérifiés « à jour » des deux
      côtés par la CI.
- [ ] Accessibilité : contraste, usage complet au clavier, libellés clairs, texte de
      remplacement, respect du réglage « réduire les animations ».
- [ ] Pages « introuvable » et « erreur du serveur ».
- [ ] Chaque écran gère ses quatre états : chargement, vide, erreur, normal.
- [ ] Avertissement « votre session expire dans 5 minutes » avant la coupure.
- [ ] Les requêtes automatiques (rafraîchissement périodique) ne prolongent pas la
      session.
- [ ] Jeton anti-falsification (CSRF) lu dans son cookie à chaque requête, donc à
      jour après une connexion, et renvoyé dans l'en-tête prévu.
- [ ] Avant le premier écran qui appelle l'API : les refus de session forment un
      seul cas dans le type des erreurs des écrans, que chaque `switch` doit
      traiter (`docs/architecture.md`, « Client de l'API et session »).
- [ ] Avant le premier écran qui ouvre une fiche ou modifie des données : chaque
      appel porte la personne affichée, vérifiée par le backend
      (`docs/securite.md`, « Plusieurs onglets ouverts sur un poste partagé »).
- [ ] Au deuxième écran qui charge des données : le chargement extrait dans un
      hook commun (`docs/architecture.md`, « Chargement des écrans »), et les
      longueurs maximales lues dans les schémas générés.
- [ ] Polices hébergées avec l'application, jamais chargées chez un tiers.
- [ ] Jamais de lorem, de « TODO », de lien vide ni de donnée inventée à l'écran (les
      données de démonstration viennent de Faker).
- [ ] Boutons « verbe + objet », un seul bouton principal par vue ; erreurs de
      formulaire sous le champ, au plus tard à l'envoi, jamais pendant la frappe.
- [ ] Skills d'interface adaptés au projet (concevoir un écran, vérifier dans
      l'application avec des captures, écrire du TypeScript) et présents dans la
      table « Procédures » de `CLAUDE.md`.
- [ ] Vérifications Playwright des écrans aux trois tailles, avec axe et captures,
      dans la CI.

## IA dans le produit (si le produit utilise un modèle d'IA)

- [ ] Evals : un jeu de cas fixes rejoué à chaque changement de modèle ou de
      consigne, avec les cas interdits par la ligne rouge produit.
- [ ] Injection de prompt : sources traitées comme des données, format de réponse
      fixe, réponse vérifiée avant affichage.
- [ ] Repli : si l'IA ne répond pas, dernier résultat affiché avec sa date.
- [ ] Limites : taille maximale par demande, plafond de dépenses chez le fournisseur
      avec alerte.
- [ ] Mention « Contenu généré par IA », avec date, modèle et sources.
- [ ] Test : aucune donnée nominative dans les demandes envoyées à l'IA.

## Revue de sécurité de tout le code (avant le MVP)

Méthode : `docs/securite.md`, « Revue de sécurité de tout le code ».

- [ ] Relectures indépendantes, une par domaine, sur tout le code du haut de la
      pile ; chaque constat important reproduit par un test, avec des données
      fictives, sur la base locale ; `pip-audit` sans faille connue.
- [ ] Constats inscrits dans `docs/securite.md` ; une case par correction ci-dessous,
      dans l'ordre décidé, chacune avec sa preuve (PR, tests qui reproduisaient la
      faille).
- [ ] Corrections : une PR `fix/` par sujet, chacune commençant par le test qui
      reproduit la faille (skill `corriger-un-bug`), avec `/security-review` avant
      la PR.

<à adapter : une case par correction décidée, une fois la revue faite.>

## MVP stress-testé

On y entre quand le parcours complet du prototype fonctionne.

- [ ] Charge : gros jeu de données fictif (milliers d'enregistrements), plusieurs
      utilisateurs simultanés, rafale d'essais de connexion ; outil de charge choisi
      avec la grille.
- [ ] Cas limites : saisies invalides, champs vides, montants extrêmes, deux
      personnes sur la même fiche, réseau coupé en pleine saisie.
- [ ] Sécurité : Semgrep, pip-audit et npm audit (module interface) sans alerte en
      suspens ; isolation prouvée sur tous les endpoints.
- [ ] Reprise après incident : une sauvegarde réellement restaurée sur une machine
      vierge ; une mise à jour annulée avec succès.
- [ ] Ménage : raccourcis « avant MVP » traités ou repoussés ; décision sur un seuil
      minimal de couverture des tests.

## Pré-commercialisation

- [ ] Audit complet du dépôt, sur une branche dédiée, avant le test d'intrusion.
- [ ] Test d'intrusion externe.
- [ ] Compte de démonstration pour les testeurs extérieurs (recette, test
      d'intrusion) : données fictives uniquement, rôle limité, remise à zéro
      possible, mot de passe transmis à part, jamais dans le dépôt.
- [ ] Analyse des images Docker.
- [ ] Images Docker et hooks pre-commit figés par empreinte (digest, commit), plus
      seulement par étiquette.
- [ ] Mots de passe : hachage Argon2, 12 caractères minimum.
- [ ] Relecture complète des réglages de production.
- [ ] Liste des licences et des sous-traitants établie à partir de `docs/outils.md`.
- [ ] Éléments de `docs/conformite.md` et de `docs/securite.md` couverts.

## Avant le pilote

- [ ] Préproduction : copie identique avec données fictives ; chaque version y est
      essayée avant installation.
- [ ] Plan de retour arrière, base de données comprise.
- [ ] Surveillance de disponibilité.
- [ ] Suivi des erreurs sans aucune donnée personnelle (filtrage vérifié par un test,
      ou outil hébergé par nous), avec assez d'informations pour reproduire un bug
      avec des données fictives.
- [ ] Journal de PostgreSQL sans le texte des requêtes refusées
      (`log_min_error_statement = panic`, `log_error_verbosity = terse`) sur
      chaque serveur qui recevra des données réelles : déjà en place sur les bases
      Docker des postes et en CI (module backend).
- [ ] Réponses de l'API marquées `Cache-Control: no-store` par le backend : ni le
      navigateur ni un proxy ne gardent une fiche après la déconnexion. L'interface
      le demande déjà (`cache: "no-store"`, skill `ecrire-du-typescript`) ; le
      backend le garantit pour tout appelant.
- [ ] Journaux d'accès du serveur web et du proxy sans les paramètres d'adresse
      (une recherche y placerait un nom ou un email), ou recherche envoyée dans le
      corps de la requête.
- [ ] HTTPS partout. Derrière un proxy : en-têtes de proxy réglés (HTTPS, adresse IP
      du poste pour la limitation des essais), avec un proxy qui écrase ceux venant
      du client.
- [ ] Mode débogage et réglages HTTPS : configuration d'installation vérifiée.
- [ ] Emails authentifiés : SPF, DKIM, DMARC.
- [ ] Double authentification des utilisateurs.
- [ ] Alerte à l'administrateur en cas de rafale d'échecs de connexion.
- [ ] Journal d'audit consultable ; durée de conservation décidée ; purge à
      l'échéance par le compte propriétaire.
- [ ] Test de sécurité automatique de l'application en fonctionnement (outil
      choisi avec la grille de `docs/outils.md`).
- [ ] Usage sur mobile (si l'application y sert) : testée sur un vrai téléphone ;
      chaque autorisation demandée (caméra, notifications…) a sa phrase
      d'explication ; suppression du compte possible depuis l'application ; aucun
      texte provisoire à l'écran.
- [ ] Pages légales, cookies (seul le cookie de session, sans bandeau, à confirmer),
      droits des personnes : archivage puis suppression à l'échéance, lignes du
      journal d'audit comprises (protégées, et que le compte de l'application ne
      peut pas effacer).
- [ ] Guide RGPD de la CNIL pour les développeurs relu, liste de contrôle tirée.
- [ ] Migrations lancées par une tâche à part, seule à recevoir le mot de passe du
      compte propriétaire ; propriétaire non super-administrateur.
- [ ] Raccourcis « avant pilote » traités ou repoussés.

## Déploiement

- [ ] Mises à jour des installations sans intervention manuelle.
- [ ] (Plusieurs locataires) Partage de connexions à la base compatible avec la
      transmission du locataire courant.
- [ ] Raccourcis « avant déploiement » traités ou repoussés.

## Application de bureau (si prévue)

- [ ] Composants évalués avec la grille de `docs/outils.md`.
- [ ] Analyse des dépendances dans la CI.
- [ ] Audit de sécurité si du code propre à l'application de bureau s'ajoute.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- @paigethepm, « Vibe code your app, yes. But… » : liste de mise en production.
- The SaaS Daddy (republié par Drip N Tech) : liste de sécurité.
- JPLoft (@jploftofficial) : carrousel sur le passage d'un prototype en production.
- taste-skill de Leon Lin (`Leonxlnx/taste-skill`, licence MIT) : règles de design.
