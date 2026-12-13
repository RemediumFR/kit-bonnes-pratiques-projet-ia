# Remerciements

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur
partage.

Dernière mise à jour : JJ/MM/AAAA.

Une entrée par source : auteur, dépôt ou support, licence, idées reprises, et
fichiers où elles servent. Une idée nouvelle s'ajoute ici, à l'entrée de sa
source (skill `revue-des-ressources`, section 6) : les skills et les documents
n'ont pas de rubrique de sources. Les mentions de copyright des sources sous
licence MIT traduites de près sont dans `LICENCES-TIERCES.md`, à garder. Garder
aussi ce fichier en adaptant les modèles. À l'essai depuis le 30/11/2026.

Dans le kit, le catalogue `BONNES-PRATIQUES.md` résume les mêmes idées, et le
modèle `accueil/` reprend celle de Matt Pocock.

## Dépôts publiés sous licence MIT

### pstack, de Lauren Tan

- Dépôt : `cursor/plugins`, dossier `harness/pstack/claude-code`.
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : reformuler la demande avant d'agir ; reproduire un bug
  d'abord, chercher la vraie cause, défaire une hypothèse démentie ; tester le
  comportement, pas l'implémentation ; rubriques de la description d'une PR ;
  opérations relançables sans doublon.
- Où elles servent : `docs/guide-prompting.md`,
  `.github/pull_request_template.md` ; skills `preparer-une-modification`,
  `corriger-un-bug`, `ecrire-des-tests`, `modeliser-les-donnees`,
  `preparer-la-pr`.

### everything-claude-code, d'affaan-m

- Dépôt : `affaan-m/ECC` (ancien nom : `everything-claude-code`).
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : écrire le test qui échoue avant la correction ; les familles
  de cas limites ; les listes de contrôle Django et PostgreSQL ; les
  vérifications finales avant la PR ; en relecture, ne signaler que le certain,
  admettre qu'une relecture sans remarque est valable, relire avec un regard
  neuf.
- Où elles servent : skills `corriger-un-bug`, `ecrire-des-tests`,
  `modeliser-les-donnees`, `preparer-la-pr`, `relire-une-pr`.

### Ponytail, de DietrichGebert

- Dépôt : `DietrichGebert/ponytail`.
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : lire avant d'agir ; lister tout ce qui sera touché ; l'échelle
  « moins de code » ; ce qu'on ne retire jamais ; en relecture, un cas concret
  par remarque, trois niveaux de gravité, pas d'avis de goût.
- Où elles servent : `CLAUDE.md` (« Avant d'écrire du code ») ; skills
  `preparer-une-modification`, `relire-une-pr`.

### thermo-nuclear-code-quality-review, de Cursor

- Dépôt : `cursor/plugins`, dossier `cursor-team-kit`.
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : la méthode de la relecture structurelle d'une PR importante.
- Où elles servent : skill `relecture-structurelle`.

### taste-skill, de Leon Lin

- Dépôt : `Leonxlnx/taste-skill`, évalué et non installé.
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : règles de système, de couleur, de texte, de boutons, de
  formulaires, d'accessibilité, de mouvement et de contenu, adaptées à un
  logiciel.
- Où elles servent : skill `concevoir-un-ecran`, section 6 ;
  `docs/listes-de-controle.md` (règles de design).

### Skills d'Emil Kowalski

- Dépôt : `emilkowalski/skills`, skills `review-animations` et `break-ui`,
  évalués et non installés (`docs/outils.md`).
- Licence : MIT ; mention de copyright dans `LICENCES-TIERCES.md`.
- Idées reprises : courbe de sortie, plafond de durée, fréquence d'usage,
  mouvement réduit, essai avec les pires données.
- Où elles servent : skill `concevoir-un-ecran`, sections 6 et 9.

### claude-video, de Bradley Bonanno

- Dépôt : `bradautomates/claude-video` ; outil écarté, idées reprises
  (`docs/outils.md`).
- Licence : MIT.
- Idées reprises : une image à chaque changement de plan, en plus de la grille ;
  l'horodatage de chaque image ; le nombre d'images selon la durée ; des
  consignes de lecture des images.
- Où elles servent : skill `revue-des-ressources`, section 1, à l'essai.

## Vidéos et publications

### « How To Become a 10x AI-Native Developer », de @youraveragetechbro

- Série vidéo, épisode 6.
- Idées reprises : la demande en trois parties (tâche, contexte, scénarios de
  vérification) ; la mise en garde finale (une bonne demande ne dispense pas de
  comprendre ce qui est construit).
- Où elles servent : `docs/guide-prompting.md` ; skill
  `preparer-une-modification`.

### Vidéo de Matt Pocock (@mattpocockuk) sur le « home repo »

- Vidéo du 12/11/2026.
- Idée reprise : un dépôt unique d'où l'on atteint ses autres dépôts par de
  simples chemins écrits dans le fichier de consignes. Adaptée : l'auteur y lance
  l'agent pour travailler sur tous ses dépôts et y range tous ses skills ; dans
  le kit, l'accueil lit et prépare, ne garde que les outils personnels et ne
  modifie jamais un autre dépôt.
- Où elle sert : modèle `accueil/` du kit (`accueil/README.md`), qui n'est pas
  copié dans un projet.

### « Vibe code your app, yes. But… », de @paigethepm

- Publication.
- Idée reprise : une liste de mise en production.
- Où elle sert : `docs/listes-de-controle.md`.

### Liste de sécurité de The SaaS Daddy

- Publication, republiée par Drip N Tech.
- Idée reprise : une liste de sécurité.
- Où elle sert : `docs/listes-de-controle.md`.

### Carrousel de JPLoft (@jploftofficial)

- Publication du 30/09/2026.
- Idée reprise : ce qu'il faut pour passer d'un prototype à la production.
- Où elle sert : `docs/listes-de-controle.md` ; skill `modeliser-les-donnees`.

### « 20 Principles of UX & Animation », de @charles.unemployed

- Publication.
- Idées reprises : la saisie tolérante (loi de Postel) ; la durée des
  animations.
- Où elles servent : skill `concevoir-un-ecran`.

## Conférences, normes et documentations

### « Making Impossible States Impossible », de Richard Feldman

- Conférence, elm-conf 2016.
- Idée reprise : les états d'un écran en union de cas plutôt qu'en booléens.
- Où elle sert : skill `ecrire-du-typescript`.

### Documentation MDN (Mozilla) de `Intl.NumberFormat`

- Idée reprise : mettre en forme un texte décimal sans passer par un nombre.
- Où elle sert : skill `ecrire-du-typescript`.

### Règles pour l'accessibilité des contenus web (WCAG 2.2), du W3C

- Idée reprise : les seuils de contraste du texte et des contrôles.
- Où elle sert : skill `concevoir-un-ecran`.

### Documentation de Playwright, de Microsoft

- Licence : Apache-2.0.
- Idées reprises : la configuration, un projet par taille d'écran, le serveur
  lancé par les vérifications.
- Où elles servent : skill `verifier-dans-l-application`.

### axe-core, de Deque, et `@axe-core/playwright`

- Licence : MPL-2.0.
- Idée reprise : les règles d'accessibilité WCAG vérifiées automatiquement.
- Où elle sert : skill `verifier-dans-l-application`.

## Procédures sans source extérieure

Tirées de la pratique du projet d'origine du kit :

- skill `avancer-en-express` : une revue des ressources où le membre est
  intervenu à de nombreuses étapes qui pouvaient tourner seules ;
- skill `completer-une-pr-empilee` : le premier déplacement de ce type
  (corrections de la relecture structurelle d'une PR, d'abord écrites dans la PR
  du dessus), le cas des commits non reportés décrit dans le skill, et la
  rubrique « PR empilées » de `docs/guide-git.md` ;
- skill `travailler-en-mode-booste` : la publication à la main d'une PR empilée
  (attente de l'ouverture de la PR précédente, intégration, contrôle de la pile
  refait juste avant l'envoi), puis l'attente de la fin de la conversation de la
  PR précédente ;
- skill `revue-des-ressources`, hors des idées de `claude-video` : une revue de
  veille ;
- `docs/guide-prompting.md`, « Répondre à Claude Code » : des réponses
  segmentées par point, mises en règle après plusieurs points perdus dans de
  longues réponses.
