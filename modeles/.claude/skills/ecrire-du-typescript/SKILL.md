---
name: ecrire-du-typescript
description: "À suivre quand on écrit ou modifie du code TypeScript ou React dans frontend/. Ce qu'eslint et TypeScript ne vérifient pas, données de l'API vérifiées, montants et dates en texte, aucune donnée personnelle dans l'adresse ni le navigateur, états d'écran exhaustifs."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Écrire du TypeScript

Complète `CLAUDE.md` (règles communes à tout le code) et le skill `concevoir-un-ecran`
(apparence des écrans). Décisions et raisons : `docs/architecture.md`. Ce skill
grandit avec l'interface : chaque fichier commun créé (client de l'API, session,
composants de base) prend sa ligne dans le `DEPOT.md` de ce skill, avec son nom
réel.

Noms des fichiers communs du projet cités ci-dessous (client de l'API, session,
garde des adresses, composants de base) : valeur du dépôt « fichiers-communs »,
dans `DEPOT.md`, complétée au fur et à mesure qu'ils existent.

## 1. Ce que les outils refusent déjà

Ne pas les contourner : une exception (`eslint-disable`, `@ts-expect-error`) porte un
commentaire qui la justifie et se signale dans la PR (`CLAUDE.md`).

| Refusé | Faire plutôt |
|---|---|
| `any` | `unknown`, puis une vérification qui en tire le bon type |
| `valeur as Type`, `valeur!` | Une condition ou une fonction de contrôle (`if (x === null) …`) ; seul `as const` reste permis |
| `switch` incomplet sur une liste fermée | Traiter chaque cas : un `default` ne suffit pas |
| `console.*` | Rien dans le code livré : afficher l'erreur à l'utilisateur, ou la laisser remonter |
| Valeur arbitraire de Tailwind dans `className` | Un jeton du système de design (`concevoir-un-ecran`) |
| `liste[0].nom` sans vérification | Vérifier la présence : `noUncheckedIndexedAccess` rend `liste[0]` de type `T \| undefined` |
| Champ facultatif mis à `undefined` | Ne pas écrire le champ : `exactOptionalPropertyTypes` distingue un champ absent d'un champ vide |

## 2. Avant chaque commit dans `frontend/`

Aucun hook pre-commit ne vérifie l'interface : Node n'est pas exigé sur tous les
postes. Depuis `frontend/` :

```bash
npm run format      # met en forme (Prettier)
npm run lint        # règles du code (eslint)
npm run typecheck   # types (TypeScript)
```

Corriger avant de committer. La CI relance tout (`ci-frontend.yml`).

## 3. Données de l'API

- Une réponse est une donnée extérieure : elle se vérifie, elle ne s'affirme pas
  (`as`). Un écran appelle les fonctions de son module, écrites avec son premier
  écran et typées par les types générés ; seules ces fonctions appellent la
  fonction commune d'appel à l'API, jamais `fetch` directement. Cette fonction
  commune construit l'adresse, vérifie la réponse avec le schéma zod généré de
  l'adresse (`src/api/generated/`), envoie le jeton anti-falsification, et rend
  `{ ok: true, data }` ou `{ ok: false, error }`, sans jamais lancer d'exception.
  Le genre d'erreur forme une liste fermée (saisie refusée, par champ ou
  d'ensemble ; session ; introuvable ; conflit ; trop d'essais ; service
  indisponible ; inattendu), qui se traite par un `switch` exhaustif.
- Types et schémas zod se génèrent depuis le schéma de l'API, jamais à la main :
  quand l'API change, `python manage.py export_openapi --output
  ../frontend/openapi.json` (dans `backend/`), puis `npm run api:generate` (dans
  `frontend/`), et committer les deux ; la CI refuse sinon.
- Jeton anti-falsification : en-tête `X-CSRFToken` sur toute requête qui modifie,
  lu dans le cookie de Django au moment de chaque requête, jamais gardé en mémoire.
  Il est ainsi toujours à jour après une connexion, même faite dans un autre onglet :
  rien d'autre à faire.
- Formes à connaître : forme d'une liste paginée, d'une saisie refusée, d'une
  fiche modifiée entre-temps et d'un élément hors de portée : valeur du dépôt
  « formes-de-l-api », dans `DEPOT.md` (par exemple `{ items, count }`, taille
  par défaut et maximale ; 400, `{ detail, errors: { champ: [messages] } }`, et
  la clé des erreurs qui visent la fiche entière ; 409, champ `version` renvoyé
  à chaque écriture ; 404, jamais 403).
- Session : un écran lit la personne connectée dans l'état commun de la session,
  jamais en la redemandant à l'API. Chaque adresse de page est placée, dans le
  fichier des adresses, sous la garde de l'état de session qu'elle attend ; un
  écran ne redirige pas lui-même selon la session. Les messages d'un refus se
  décident dans une fonction sans écran, testée par Vitest.
- Refus de session (401 : session terminée ; 403 : mot de passe provisoire à
  changer, si le projet en a un) : le cadre les traite pour tous les écrans
  (fenêtre de reconnexion, écran du mot de passe), et la saisie reste à l'écran.
  Un écran les reçoit en un seul cas de sa liste d'erreurs (`{ kind: "session" }`),
  que son `switch` doit traiter : un oubli ne compile pas. Il le traite sans
  message ni redirection : un formulaire repasse en saisie, sinon il resterait
  « en cours d'envoi » après la reconnexion. Seuls les appels qui font la session
  (qui suis-je, connexion, déconnexion, mot de passe) reçoivent le détail. Pendant
  la reconnexion, la page reste montée pour garder la saisie, mais masquée
  (`hidden`) sous une fenêtre opaque, qui donne son titre à l'onglet ; une fenêtre
  de la page s'efface le temps de la reconnexion, puis revient telle quelle.
- Un écran qui charge des données passe par le hook commun de chargement (dans
  `src/api/`), jamais par son propre `useEffect`. Le hook ignore une réponse
  dépassée par une demande plus récente, propose « Réessayer », ne demande rien
  sous la fenêtre de reconnexion, relance une seule fois après un refus de
  session (refusée de nouveau, la demande arrive à l'écran comme une erreur), et
  garde ce qu'il montre pendant un rechargement, marqué occupé (`aria-busy`),
  sauf une erreur. Un écran qui passe d'un élément à un autre lui donne un état
  par élément (`key`), pour ne jamais montrer l'ancien sous la nouvelle adresse.
  Le nouvel essai après un refus de session suit un seul état, dans une fonction
  sans React testée par Vitest.
- Actions et enregistrements : la demande envoie la `version` affichée ; la
  réponse (fiche à jour) s'affiche à la place de la lecture, sans la relire (une
  relecture serait une consultation de plus au journal d'audit) ; une lecture
  partie avant l'action et arrivée après est ignorée par le hook lui-même ; aucune
  action pendant un rechargement. Rien de changé dans une saisie : aucun appel,
  rien au journal.
- Identifiant d'une adresse vérifié avant l'appel (schéma généré du paramètre) :
  un identifiant mal formé affiche la page introuvable sans appeler l'API. Longueur
  maximale d'un champ ou d'une recherche lue dans les schémas générés, jamais
  recopiée du backend.
- Plusieurs onglets : chaque connexion, déconnexion ou relecture de la session
  prévient les autres onglets (`BroadcastChannel`, message sans donnée
  personnelle), qui relisent la session : un onglet n'affiche jamais une personne
  pendant que ses appels partent avec la session d'une autre. Chaque appel porte
  aussi la personne affichée (en-tête `X-Expected-User`, sauf « qui suis-je » et
  la connexion) : le backend refuse (401), avant toute action, une requête partie
  d'un onglet resté sur une autre personne.
- Fin de la session annoncée par le backend : un avertissement s'affiche avant
  (WCAG 2.2.1, prévenir avant une limite de temps et permettre de la repousser),
  avec « Rester connecté » tant qu'elle peut être repoussée.
- L'interface refuse d'être affichée dans une autre page : en-tête
  `Content-Security-Policy: frame-ancestors 'none'` sur le serveur qui la sert
  (Django ne protège que ses propres réponses, par `X-Frame-Options`).
- Modification partielle (`PATCH`) : n'envoyer que les champs modifiés ; vider un
  texte, c'est envoyer `""` ; `null` seulement pour une date ou un montant qui peut
  être vide.

## 4. Montants et dates

- **Un montant reste du texte**, tel que l'API le renvoie (`"1234567.89"`) : jamais
  `Number()`, `parseFloat()` ni `+montant`, qui en feraient un nombre à virgule
  flottante et pourraient perdre des centimes (`CLAUDE.md` : jamais de `float` pour
  un montant). L'affichage passe par une seule fonction de mise en forme, créée avec
  le premier écran qui montre un montant, fondée sur `Intl.NumberFormat`, qui
  accepte un texte décimal sans le convertir en nombre. Un calcul (quantité × prix)
  ne se fait pas avec des nombres JavaScript : il se décide avec l'écran qui en a
  besoin.
- **Une date du calendrier** (naissance, création d'une société) reste un texte
  `AAAA-MM-JJ` : jamais `new Date("2026-01-30")`, qui en fait un instant et mêle le
  fuseau horaire (selon le fuseau, la date affichée ou renvoyée peut devenir la
  veille). Pour l'afficher (« 30/01/2026 »), découper le texte.
- **Un instant** (date et heure, par exemple dans le journal) arrive avec son fuseau
  horaire ; il s'affiche avec `Intl.DateTimeFormat`.
- **Un texte d'une forme inattendue** (réponse de l'API) est rendu tel quel par ces
  fonctions, jamais deviné. Elles vivent à un seul endroit (`ui/`), testées par
  Vitest.
- **Un montant saisi** se lit par une fonction pure, sans conversion en nombre : les
  formes courantes sont comprises (espaces, symbole de la monnaie), un seul
  séparateur décimal ; un montant qui mêle deux séparateurs (« 1.250,50 ») est
  refusé plutôt que deviné. Le montant compris s'affiche sous le champ pendant la
  saisie ; non compris, il est refusé à l'envoi, sans appel à l'API. Le signe et le
  nombre de chiffres restent vérifiés par l'API.
- **Une date saisie** : le champ de date du navigateur rend une valeur vide pour une
  date incomplète ou impossible, qui viderait la date enregistrée. Lire
  `validity.badInput` et refuser sous le champ, sans appel à l'API.

Langue de mise en forme : valeur du dépôt « langue-de-mise-en-forme », dans
`DEPOT.md` (par exemple `"fr-FR"`).

## 5. Données personnelles dans le navigateur

- **Jamais dans l'adresse de la page** (chemin ou paramètres) : les serveurs écrivent
  les adresses dans leurs journaux, le navigateur dans son historique. Un identifiant
  (UUID) peut y figurer ; un nom, un email ou le texte d'une recherche, non : il reste
  dans l'état de l'écran.
- **Jamais dans le titre de l'onglet**, que l'historique du navigateur conserve
  aussi : le titre de l'onglet reste générique (« Fiche ») ; un nom ne va que dans
  le h1, affiché dans la page seulement. Le composant d'en-tête de page sépare les
  deux (titre de l'onglet, et titre affiché quand il diffère) : la protection est
  le cas par défaut.
- **Jamais dans le stockage du navigateur** : ni `localStorage`, ni `sessionStorage`,
  ni IndexedDB, ni un cookie écrit par l'interface. La reprise d'une saisie
  interrompue passe par la base, si le projet en a besoin. Quitter une saisie
  modifiée demande confirmation (`concevoir-un-ecran`, « Les quatre états et les
  erreurs »).
- **Champs d'une fiche saisie pour quelqu'un d'autre** : `autoComplete="off"`, pour
  que le navigateur n'y propose pas les données de la personne connectée.
- Jamais dans un message d'erreur envoyé hors de l'écran.

## 6. React

- Les états d'un écran forment une union de cas, affichée par un `switch`
  exhaustif : un état oublié ne compile pas. Jamais plusieurs booléens
  (`isLoading`, `hasError`) qui peuvent se contredire.

  ```ts
  type RecordListState =
    | { status: "loading" }
    | { status: "empty" }
    | { status: "error"; message: string }
    | { status: "ready"; records: RecordRow[] };
  ```

- Une liste affichée se repère par l'identifiant de chaque élément
  (`key={record.id}`), jamais par sa position.
- Pas de `dangerouslySetInnerHTML` : un texte venu de l'API ou d'un utilisateur
  pourrait y glisser du code. React échappe tout le reste.
- Un formulaire garde sa saisie après une erreur (`concevoir-un-ecran`, « Les quatre
  états et les erreurs »).
- La saisie d'un formulaire vit dans un seul état, changé par des fonctions pures
  (début, modification, envoi, refus, report après un conflit) testées par Vitest,
  plutôt que par plusieurs `useState` dont l'enchaînement ne serait vérifié que
  dans le navigateur.
- Retours d'un envoi refusé communs à tous les formulaires (`ui/`) : messages sous
  les champs, ceux d'un champ que l'écran ne montre pas en tête, focus sur la
  première erreur ; rien ne reste invisible.

## 7. Rangement et nommage

- Code rangé par sujet métier, pas par type de fichier, dans `frontend/src/` :
  - `app/` : cadre de l'application (adresses des pages, mise en page, menus,
    pages introuvable et d'erreur) ;
  - `ui/` : éléments de base sans logique métier, utilisés par tous les écrans
    (icônes, en-tête de page, page introuvable, cadre de champ et champs, retours
    d'erreur des formulaires, message d'erreur, chargement et erreur, formes de
    bouton, montants et dates, fenêtre commune, confirmation de départ) ; il
    n'importe rien de `app/` ni des modules ;
  - `api/` : la fonction commune d'appel à l'API, le hook commun de chargement,
    et `generated/` (types et schémas générés, jamais modifiés à la main) ;
  - un dossier pour la connexion et la session ;
  - un dossier par sujet métier, nommé comme l'app Django correspondante quand elle
    existe, créé avec son premier écran ;
  - `styles/` : le système de design.
- Chaque page commence par un même composant d'en-tête, qui pose le titre de
  l'onglet et le h1 ; le cadre donne le focus au h1 après un changement de page.
- Un écran qui charge des données garde une seule page, à la même place, dans
  tous ses états (chargement, erreur, introuvable, normal) : le cadre ne donne le
  focus au h1 qu'au changement d'adresse, et un h1 recréé quand la réponse arrive
  le perdrait. Introuvable : le contenu « introuvable » dans sa page, jamais une
  autre page rendue après le chargement.
- Dépendances permises entre dossiers : le cadre (`app/`) importe les modules,
  jamais l'inverse ; `ui/` n'importe ni le cadre ni les modules ; `api/` peut
  importer la session (le chargement commun la suit), et le dossier de la
  session la fonction commune d'appel ; aucun des deux n'importe un module
  métier.
- Chaque module possède ses adresses de page, construites dans
  `<module>/paths.ts` (constantes, et fonctions qui encodent l'identifiant),
  jamais recopiées ; ses appels à l'API sont dans ses propres fonctions (section
  3).
- Adresses des pages dans la langue de l'utilisateur (il les lit) ; identifiants en
  anglais.
- Pas de logique d'une fonctionnalité dans le code partagé ; pas d'utilitaire maison
  quand le projet, React ou une dépendance déjà installée le fournit.
- Identifiants en anglais, textes de l'interface dans la langue des utilisateurs ;
  commentaires dans une seule langue par fichier (`CLAUDE.md`).
- Une nouvelle dépendance passe par la grille de `docs/outils.md` et s'installe en
  version exacte (`npm install <paquet>@<version>`) ; `frontend/.npmrc` refuse une
  version publiée depuis moins de 14 jours.

## 8. Tests

- Vérifications dans un vrai navigateur (titre, accessibilité avec axe, clavier,
  captures, aux trois tailles) : Playwright, dans `frontend/e2e/` ; skill
  `verifier-dans-l-application`. L'API y est simulée (`e2e/fakeApi.ts`), avec
  ses pannes programmées et ses réponses retenues : c'est là que se prouvent une
  réponse dépassée ignorée, un refus de session relancé une fois, une saisie
  gardée après un refus.
- Tests unitaires d'une fonction (mise en forme d'un montant, lecture d'une
  réponse de l'API) : Vitest (`npm test`), dans un fichier `<nom>.test.ts` à côté
  du code, exécuté dans Node sans navigateur simulé. Un appel à l'API se teste en
  remplaçant `fetch` par un faux (`vi.stubGlobal`).
- Une règle ajoutée (lint, contrôle) se prouve par un fichier piège qui doit
  échouer, retiré ensuite (skill `preparer-la-pr`, « Vérifications finales »).

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- « Making Impossible States Impossible », conférence de Richard Feldman (elm-conf
  2016) : les états d'un écran en union de cas plutôt qu'en booléens.
- Documentation MDN (Mozilla) de `Intl.NumberFormat` : mise en forme d'un texte
  décimal sans passer par un nombre.
