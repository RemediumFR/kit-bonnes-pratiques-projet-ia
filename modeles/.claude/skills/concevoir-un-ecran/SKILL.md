---
name: concevoir-un-ecran
description: "À suivre quand on conçoit ou modifie un écran de l'interface. Structure tirée de la maquette de référence, système de design, quatre états, erreurs de l'API sans perte de saisie, accessibilité."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Concevoir un écran

Apparence visée : sobre et professionnelle, sans les marqueurs habituels du design
généré par IA (décision d'apparence : valeur du dépôt « decision-d-apparence »,
dans `DEPOT.md`, par exemple `docs/decisions-produit.md`, « Apparence de
l'interface »). La maquette de
référence donne la structure des écrans ; leur apparence passe par les règles
ci-dessous. Le code suit le skill `ecrire-du-typescript`.

## 1. Partir de la structure

- Lire la capture de l'écran dans la maquette de référence et sa description :
  contenu, organisation, enchaînement, et décisions de transposition (ce qui est
  retiré, reporté ou remplacé). Dossier des captures et document qui décrit les
  écrans : valeur du dépôt « dossier-des-captures », dans `DEPOT.md` (par exemple
  `docs/maquettes/`).
- Si une autre source fait foi sur le fond (logiciel repris, règle métier), elle
  l'emporte sur la maquette. Un point en attente du responsable métier
  (`docs/points-a-valider.md`) s'applique selon sa proposition, comme le dit le
  mode d'emploi de ce document.
- Écran sans capture : même cadre et mêmes composants que les écrans voisins.
- Ligne rouge produit (`CLAUDE.md`) : aucun écran ne la frôle. En cas de doute :
  s'arrêter et le signaler.

## 2. Choisir la surface

Surfaces de l'application : valeur du dépôt « surfaces », dans `DEPOT.md`, une
ligne par surface (par exemple un logiciel métier utilisé toute la journée sur
ordinateur, un portail public souvent ouvert sur mobile). Sans surface
publique, la section 8 ne s'applique pas.

| Surface | Pour qui | Ce qui change |
|---|---|---|
| Logiciel | Professionnels, toute la journée, surtout sur ordinateur | Densité d'information, usage au clavier, tableaux |
| Portail public | Particuliers, depuis Internet, souvent sur mobile | Volet « Portail public » (section 8) en plus du reste |

## 3. Le système de design

Défini une seule fois dans `frontend/src/styles/index.css` (bloc `@theme` de
Tailwind CSS 4, valeurs par défaut de Tailwind effacées), avec le contraste de ses
paires de couleurs. Un écran n'utilise que ses jetons. S'il en manque un, on
l'ajoute au système, avec sa raison dans la PR (et son contraste pour une couleur),
jamais pour un seul écran.

Vérifié automatiquement :

- couleur, espacement, arrondi, taille de texte, graisse, ombre ou animation hors du
  système : la classe ne produit aucun style ; rien ne le signale hors de l'écran,
  il faut regarder ;
- valeur ou variante arbitraire (`p-[20px]`, `bg-[#7c3aed]`, `data-[open]:…`) :
  refusée par eslint dans `className`, et partout ailleurs par le contrôle du CSS
  construit (`npm run build`, `frontend/scripts/check-built-css.js`).

Tailwind ne cherche les classes que dans `frontend/src/`, grâce à la première ligne
de `src/styles/index.css` (`@import "tailwindcss" source("..");`) : il fabrique une
classe à partir de tout texte qui y ressemble, commentaires compris. Sans cette
limite, les exemples de classes arbitraires des fichiers de configuration
produiraient des styles, et le contrôle du CSS construit échouerait.

Tout le reste de ce skill se respecte à la main.

Jetons du système : valeur du dépôt « jetons-de-design », dans
`DEPOT.md` (fonds, traits, texte, accent, états ; échelle des espacements, en
multiples de 4 px nommés par leur multiple ; tailles de texte, arrondis,
ombres).

## 4. Règles communes

- Une seule couleur d'accent, sur une petite surface : action principale, élément
  actif, valeur positive.
- Contraste : au moins 4,5:1 pour le texte, 7:1 visé pour le texte courant ; au
  moins 3:1 pour le bord d'un contrôle et le contour de focus. Les paires du système
  sont vérifiées ; une nouvelle paire se calcule (formule WCAG), résultat dans la PR.
- Pas de badge décoratif ni de libellé redondant (un titre qui répète ce que dit
  déjà le menu ou l'en-tête). Une pastille de statut donne une information : elle
  reste.
- Pas d'italique au hasard ni de fioriture ; pas de dégradé criard ni d'icône
  « étincelles » décorative.
- Regrouper par l'espacement plutôt que par des cadres ; aligner sur une grille, des
  bords qui tombent juste.
- Arrondis modérés et cohérents : une seule famille.
- Icônes d'un seul style, recopiées une à une dans un fichier du projet quand un
  écran en a besoin (licence et mention gardées en tête du fichier), plutôt qu'un
  paquet entier ; décoratives (`aria-hidden`) à côté d'un libellé. Ni
  « étincelles », ni icône seule sans nom accessible.
- Composants interactifs complexes (fenêtre, menu, liste déroulante) : une
  bibliothèque sans style, évaluée avec la grille de `docs/outils.md`, habillée
  avec les jetons ; installée avec le premier composant qui en a besoin.
  Fenêtre commune, une seule, dans `ui/` : rôle d'alerte pour confirmer une
  action (elle ne se ferme pas d'un clic à côté, seulement par un de ses
  boutons ou Échap), rôle de dialogue pour une petite saisie ; focus piégé,
  page inerte, Échap. Une liste de choix simple reste un `<select>` natif
  (`docs/architecture.md`, « Fenêtres, formulaires et actions »).

## 5. Règles du logiciel

- Montants : chiffres de même largeur (`tabular-nums`), alignés à droite dans un
  tableau, mis en forme selon la langue (`ecrire-du-typescript`, « Montants et
  dates »).
- Chargement : un état visible, jamais une page blanche.
- Animations réservées aux retours utiles (survol, ouverture, chargement), jamais
  décoratives.
- L'action principale de l'écran est mise en évidence.
- Contenu produit par une IA : un libellé « Contenu généré par IA », avec la date,
  le modèle et les sources, plutôt qu'une icône.

## 6. Règles inspirées de taste-skill

Réécrites et adaptées à un logiciel ; voir « Sources d'inspiration ».

- **Système** : un seul jeu de jetons, le nôtre ; une échelle d'espacements fixe
  (4, 8, 12, 16, 24, 32, 48, 64…) ; une forme de bouton ; un style de carte ; au
  plus deux niveaux de boîtes imbriquées, jamais de carte dans une carte.
- **Couleur** : interface neutre à 90-95 % ; encre sombre, jamais du noir pur ;
  accent sur une petite surface, ni violet ni lavande ; la mise en valeur passe par
  le contraste (taille, graisse, encre), pas par la couleur.
- **Texte** : rien sous 12 px, même dans les tableaux ; pas de capitales espacées
  (sur-titres et en-têtes de colonne compris) ; libellés en minuscules de phrase
  (« Nouveau dossier ») ; un nombre jamais séparé de son unité (espace insécable :
  « 1 250 € »).
- **Boutons** : libellé « verbe + objet » (« Envoyer la demande », « Archiver le
  dossier »), jamais « En savoir plus » ni « Cliquez ici » ; un seul bouton
  principal par vue ; ni dégradé ni ombre ; aucun point d'exclamation dans
  l'interface. Formes communes définies une fois dans le code.
- **Formulaires** : libellé visible au-dessus de chaque champ, jamais le seul texte
  d'exemple ; erreurs affichées sous le champ au plus tard à l'envoi, jamais pendant
  la frappe ; focus sur la première erreur ; message de succès seulement après un
  enregistrement réel (réponse de l'API reçue). Un seul cadre de champ (libellé,
  aide, note et erreurs reliés au champ), partagé par tous les champs ; un
  composant de message en tête. Le message d'un champ s'efface dès qu'on le
  modifie ; les autres restent jusqu'au prochain envoi. Une seule zone d'annonce
  (`role="status"`) par écran, pour les actions comme pour les enregistrements.
  Saisie tolérante : accepter les formes courantes (« 1 250,50 », « 15/01/2026 »),
  à condition de toujours réafficher la valeur comprise avant l'enregistrement ; en
  cas de doute, refuser avec un message, jamais deviner (montants et dates :
  `ecrire-du-typescript`). Une date incomplète est refusée sous son champ, sans
  appel à l'API.
- **Accessibilité** : chaque contrôle a un nom (libellé visible, ou `aria-label`
  pour un bouton qui n'a qu'une icône) ; titres sans saut de niveau ; lien « aller
  au contenu » ; contour de focus visible (2 px, au moins 3:1), jamais masqué par
  un en-tête fixe ; cibles d'au moins 44 px ; texte de remplacement pour une image
  qui informe, `alt=""` pour une image décorative.
- **Mouvement** : n'animer que la position, l'opacité et la couleur ; survol vers
  150 ms, appui vers 90 ms, toute animation courante sous 300 ms ; pas de rebond ;
  tout s'arrête avec « réduire les animations », fondus compris (règle globale du
  système, à ne pas contourner ; choix du projet d'origine, plutôt que de garder
  un fondu sans déplacement).
  - Un élément qui entre ou sort démarre vite puis ralentit (`ease-out`), jamais
    l'inverse : un départ lent donne l'impression que l'interface traîne.
  - Une action fréquente ou lancée au clavier (raccourci, touche Échap) est
    immédiate, sans animation.
  - Un menu ou une fenêtre s'ouvre depuis le bouton qui l'appelle, à partir
    d'environ 95 % de sa taille, jamais de rien.
- **Contenu** : jamais de lorem, de « TODO », de lien vide ni de donnée inventée à
  l'écran ; les données de démonstration viennent de Faker, par l'API.
- **Polices** : hébergées avec l'application, jamais chargées chez un tiers (vie
  privée, RGPD, application parfois derrière un VPN).
- **À ne pas reprendre** pour un logiciel : l'interdiction des fenêtres modales et
  des éléments fixes (un en-tête de tableau fixe est utile), les sections pleine
  hauteur, l'animation d'entrée obligatoire.

## 7. Les quatre états et les erreurs

- Chaque écran conçoit ses quatre états : chargement ; vide (dire pourquoi, et
  l'action qui remplit : « Aucun dossier. Créer un dossier ») ; erreur (dire quoi
  faire, jamais le message technique) ; normal. Dans le code : une union de cas
  (`ecrire-du-typescript`, « React »).
- Saisie refusée (400) : chaque message sous son champ, ceux qui ne visent aucun
  champ en tête du formulaire. Forme des erreurs de
  l'API : valeur du dépôt « forme-des-erreurs », dans `DEPOT.md` (par exemple
  `{ detail, errors: { champ: [messages] } }` et la clé des erreurs
  générales).
- Fiche modifiée entre-temps par quelqu'un d'autre (409, verrouillage optimiste) :
  proposer de rouvrir la fiche ; la saisie en cours reste visible, pour la reporter.
  Une fois la fiche rouverte, un champ que la personne n'a pas touché prend la
  nouvelle valeur ; un champ changé des deux côtés garde sa saisie et montre
  dessous la valeur enregistrée entre-temps, pour qu'elle choisisse.
- Aucune erreur (400, 409, 500) ne vide le formulaire : le travail de l'utilisateur
  n'est jamais perdu.
- Quitter une saisie modifiée et non enregistrée (lien de l'application, retour
  arrière) demande confirmation dans la fenêtre commune ; onglet fermé ou
  rechargé : l'alerte du navigateur. Rien n'est gardé dans le navigateur.
- Hors de portée (404) : la page « introuvable », sans dire si l'élément existe.
- Une action réservée à un autre rôle n'est pas proposée (l'API répondrait 404).

## 8. Volet portail public

- Pensé d'abord pour le mobile ; vocabulaire non technique ; mentions légales
  visibles ; accessibilité irréprochable.
- Champs et boutons de 48 px de haut sur mobile ; au plus 6 champs par écran ;
  texte saisi en 16 px, sans quoi les téléphones zooment.

## 9. Vérifier avant de rendre la main

- Contraste de toute nouvelle paire de couleurs : calcul, résultat dans la PR.
- Usage complet au clavier : tout s'atteint, l'ordre suit la lecture, le focus se
  voit.
- « Réduire les animations » activé : plus rien ne bouge.
- Affichage sur portable, tablette et grand écran.
- Les quatre états affichés au moins une fois.
- Les pires données : libellé très long, liste vide, un seul élément (accord
  correct : « 1 dossier »), très grand montant.
- Vérifications et captures de l'écran, aux trois tailles, avec axe : skill
  `verifier-dans-l-application`. Données fictives uniquement.

## À trancher par l'équipe

Questions à poser au membre la première fois que ce skill sert, puis à remplacer
par la règle choisie :

- Styles visuels à la mode (panneaux translucides et flous, cases de tailles
  variées, titre énorme, formes 3D douces) : en reprendre un pour une surface, ou
  aucun ? Les règles communes (section 4) écartent déjà les dégradés criards.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- taste-skill de Leon Lin (dépôt `Leonxlnx/taste-skill`, licence MIT), évalué et
  non installé : règles de système, de couleur, de texte, de boutons, de
  formulaires, d'accessibilité, de mouvement et de contenu, adaptées à un
  logiciel (section 6).
- Règles pour l'accessibilité des contenus web (WCAG 2.2, W3C) : seuils de contraste
  du texte et des contrôles.
- Emil Kowalski, dépôt `emilkowalski/skills` (licence MIT), skills
  `review-animations` et `break-ui`, évalués et non installés : courbe de sortie,
  plafond de durée, fréquence d'usage, mouvement réduit, pires données (sections 6
  et 9).
- « 20 Principles of UX & Animation » (@charles.unemployed) : saisie tolérante (loi
  de Postel), durée des animations.
