---
name: ecrire-du-typescript
description: "À suivre pour écrire ou modifier du code TypeScript ou React dans frontend/. Ce qu'eslint et TypeScript ne vérifient pas : vérifications avant commit, données de l'API vérifiées, montants et dates en texte, aucune donnée personnelle dans l'adresse ni dans le navigateur, états d'écran exhaustifs, rangement par sujet métier."
---

# Écrire du TypeScript

Complète `CLAUDE.md` (règles communes à tout le code) et le skill `concevoir-un-ecran`
(apparence des écrans). Décisions et raisons : `docs/architecture.md`. Ce skill
grandit avec l'interface : chaque fichier commun créé (client de l'API, session,
composants de base) y prend sa ligne, avec son nom réel.

<à adapter : noms des fichiers communs du projet cités ci-dessous (client de
l'API, session, garde des adresses, composants de base), au fur et à mesure qu'ils
existent.>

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
  Le genre d'erreur (saisie refusée, non connecté, introuvable, conflit, service
  indisponible, inattendu…) se traite par un `switch` exhaustif.
- Types et schémas zod se génèrent depuis le schéma de l'API, jamais à la main :
  quand l'API change, `python manage.py export_openapi --output
  ../frontend/openapi.json` (dans `backend/`), puis `npm run api:generate` (dans
  `frontend/`), et committer les deux ; la CI refuse sinon.
- Jeton anti-falsification : en-tête `X-CSRFToken` sur toute requête qui modifie,
  lu dans le cookie de Django au moment de chaque requête, jamais gardé en mémoire.
  Il est ainsi toujours à jour après une connexion, même faite dans un autre onglet :
  rien d'autre à faire.
- Formes à connaître : <à adapter : forme d'une liste paginée (par exemple
  `{ items, count }`, taille par défaut et maximale), d'une saisie refusée (par
  exemple 400, `{ detail, errors: { champ: [messages] } }`, et la clé des erreurs
  qui visent la fiche entière), d'une fiche modifiée entre-temps (409, champ
  `version` renvoyé à chaque écriture), d'un élément hors de portée (404, jamais
  403).>
- Session : un écran lit la personne connectée dans l'état commun de la session,
  jamais en la redemandant à l'API. Chaque adresse de page est placée, dans le
  fichier des adresses, sous la garde de l'état de session qu'elle attend ; un
  écran ne redirige pas lui-même selon la session. Les messages d'un refus se
  décident dans une fonction sans écran, testée par Vitest.
- Refus de session (401 : session terminée) : le cadre le traite pour tous les
  écrans (fenêtre de reconnexion), et la saisie reste à l'écran. Un écran le
  reconnaît avant son `switch` et revient simplement à la saisie, sans message ni
  redirection : un formulaire repasse en saisie, sinon il resterait « en cours
  d'envoi » après la reconnexion. Pendant la reconnexion, la page reste montée
  pour garder la saisie, mais masquée (`hidden`) sous une fenêtre opaque.
- Plusieurs onglets : chaque connexion, déconnexion ou relecture de la session
  prévient les autres onglets (`BroadcastChannel`, message sans donnée
  personnelle), qui relisent la session : un onglet n'affiche jamais une personne
  pendant que ses appels partent avec la session d'une autre.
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

<à adapter : langue de mise en forme (par exemple `"fr-FR"`).>

## 5. Données personnelles dans le navigateur

- **Jamais dans l'adresse de la page** (chemin ou paramètres) : les serveurs écrivent
  les adresses dans leurs journaux, le navigateur dans son historique. Un identifiant
  (UUID) peut y figurer ; un nom, un email ou le texte d'une recherche, non : il reste
  dans l'état de l'écran.
- **Jamais dans le stockage du navigateur** : ni `localStorage`, ni `sessionStorage`,
  ni IndexedDB, ni un cookie écrit par l'interface. La reprise d'une saisie
  interrompue passe par la base, si le projet en a besoin.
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

## 7. Rangement et nommage

- Code rangé par sujet métier, pas par type de fichier, dans `frontend/src/` :
  - `app/` : cadre de l'application (adresses des pages, mise en page, menus,
    pages introuvable et d'erreur) ;
  - `ui/` : éléments de base sans logique métier, utilisés par tous les écrans
    (icônes, en-tête de page, champ, message d'erreur, formes de bouton) ; il
    n'importe rien de `app/` ni des modules ;
  - `api/` : la fonction commune d'appel à l'API, et `generated/` (types et
    schémas générés, jamais modifiés à la main) ;
  - un dossier par sujet métier, nommé comme l'app Django correspondante quand elle
    existe, créé avec son premier écran ;
  - `styles/` : le système de design.
- Chaque page commence par un même composant d'en-tête, qui pose le titre de
  l'onglet et le h1 ; le cadre donne le focus au h1 après un changement de page.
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
  `verifier-dans-l-application`. L'API y est simulée (`e2e/fakeApi.ts`).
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
