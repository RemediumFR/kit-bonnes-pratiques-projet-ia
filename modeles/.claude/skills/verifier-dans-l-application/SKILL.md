---
name: verifier-dans-l-application
description: "À suivre après toute modification visible de l'interface du projet, avant la PR. Lancer l'application en local (et le backend avec des données fictives quand l'écran en a besoin), la vérifier dans un vrai navigateur avec Playwright aux trois tailles d'écran, contrôler l'accessibilité avec axe, produire des captures pour la PR."
---

# Vérifier dans l'application

Un écran se prouve dans un vrai navigateur, pas seulement par les types et eslint.
Les vérifications vivent dans `frontend/e2e/`, tournent sur le poste
(`npm run e2e`) et à chaque PR (`ci-frontend.yml`). Le skill `concevoir-un-ecran`
dit ce qu'un écran doit respecter ; celui-ci, comment le prouver.

## 1. Préparer le poste (une fois)

- Node.js, dans la version de `frontend/.node-version` (`README`), puis, dans
  `frontend/` : `npm ci`.
- Le navigateur des vérifications, environ 120 Mo, téléchargé depuis le service de
  Playwright (Microsoft) :

  ```bash
  npx playwright install --only-shell chromium
  ```

  À refaire quand la version de `@playwright/test` change : Playwright le dit dans
  son message d'erreur.

## 2. Lancer l'application

- **Interface seule** : `npm run e2e` construit l'interface et la sert lui-même le
  temps des vérifications (`vite preview`, 127.0.0.1:4173). Pour regarder à la
  main : `npm run dev` (127.0.0.1:5173).
- **API simulée** dans les vérifications, dès qu'un écran appelle l'API : chaque
  vérification déclare la fausse API dont elle a besoin (`e2e/fakeApi.ts`,
  `context.route`, partagée par les onglets du test), réponses typées par les
  types générés. Elles tournent ainsi en CI, sans backend ; un écran ajoute ses
  adresses à la fausse API, en suivant le comportement réel du backend.
- **Avec le vrai backend**, à la main avant la PR, pour l'écran nouveau : backend
  démarré et base migrée (`README`), données fictives créées par une commande du
  projet, `npm run dev`. Preuve dans la PR : les réponses de l'API dans les
  journaux du backend. Des vérifications de bout en bout, contre le vrai backend,
  complètent ensuite la fausse API. Jamais de donnée réelle, même « anonymisée »
  (`CLAUDE.md`).

<à adapter : commande qui crée les données fictives de démonstration.>

## 3. Écrire les vérifications d'un écran

Un fichier par écran ou par sujet dans `frontend/e2e/` (`<sujet>.spec.ts`), sur le
modèle de `pages.spec.ts`. Chaque vérification tourne aux trois tailles (projets de
`playwright.config.ts` : grand écran, tablette, portable). Pour chaque écran :

- son titre (h1) s'affiche ;
- axe ne trouve aucune violation des règles WCAG, niveaux A et AA
  (`e2e/axe.ts`) ;
- une capture par état utile, dans `test-results/captures/<taille>/<écran>.png`
  (`e2e/screens.ts`) ;
- les quatre états (chargement, vide, erreur, normal) quand l'écran charge des
  données (`concevoir-un-ecran`, « Les quatre états et les erreurs ») ;
- l'action principale au clavier (Tab, Entrée) ;
- une saisie refusée : message sous le champ, saisie gardée.

Les vérifications suivent `ecrire-du-typescript` (ni `any` ni `as`). axe ne voit
pas tout : l'ordre de lecture, la justesse d'un libellé, un texte sur une image se
regardent sur les captures.

## 4. Lancer et lire le résultat

- `npm run e2e` : tout. Pour cibler, après `npm run build` :
  `npx playwright test e2e/<fichier>` ou `npx playwright test --project=portable`.
- Un échec nomme la règle axe enfreinte et le nombre d'éléments en cause. La trace
  d'un échec (`test-results/playwright/`) se rejoue avec
  `npx playwright show-trace <fichier>`.
- Une règle axe ne se désactive pas pour passer : on corrige l'écran. Une exception
  porte un commentaire qui la justifie et se signale dans la PR (`CLAUDE.md`, comme
  `eslint-disable`).

## 5. Joindre les captures à la PR

- La CI joint les captures de chaque passage en artefact « captures », gardé 14 jours
  et téléchargeable depuis la page du passage (onglet « Checks » de la PR).
- Pour les montrer dans la description : l'humain les glisse depuis
  `frontend/test-results/captures/` dans la description, sur GitHub. Claude ne peut
  pas y déposer d'image : il dit lesquelles joindre.
- Données fictives uniquement ; les captures ne sont jamais committées
  (`frontend/.gitignore`).

## 6. Le navigateur intégré de l'application Claude

Dans l'application de bureau de Claude, un navigateur intégré permet de regarder et
d'essayer un écran (`npm run dev`, configuration `.claude/launch.json`) : utile pour
explorer. La preuve d'une PR reste les vérifications Playwright, reproductibles et
rejouées par la CI ; la ligne de commande de Claude Code n'a pas ce navigateur.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- Documentation de Playwright (Microsoft, licence Apache-2.0) : configuration,
  projets par taille d'écran, serveur lancé par les vérifications.
- axe-core de Deque (licence MPL-2.0) et `@axe-core/playwright` : règles
  d'accessibilité WCAG vérifiées automatiquement.
