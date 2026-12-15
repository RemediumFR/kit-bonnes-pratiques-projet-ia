# Outils personnels

Skills qu'un membre veut dans tous ses dépôts sans les mettre dans les dépôts
d'équipe. Un agent est un fichier, qu'une jonction ne relie pas : non traité
ici. Une seule copie, ici, suivie par Git ; `~/.claude/skills/<nom>`
pointe vers elle.

## Liste

Le tableau suit aussi les outils propres à l'accueil, venus du kit avec le
modèle (`accueil/` du kit) : copies fidèles, jamais retouchées ici, sans lien
dans `~/.claude`. Ils se tiennent à jour comme les autres (« Tenir les copies à
jour »).

| Outil | Source | Version | Lien |
|---|---|---|---|
| skill `creer-un-depot` (`.claude/skills/`) et son test `tests/test_skills_accueil.py` | kit (`accueil/.claude/skills/creer-un-depot/`, `accueil/outils/tests/`) | commit du kit d'où vient la copie | aucun : skill de l'accueil seul |
| `lister_skills.py` et son test | kit (`accueil/outils/`) | commit du kit d'où vient la copie | aucun |
| `compter_jetons.py` et son test | kit (`accueil/outils/`) | commit du kit d'où vient la copie | aucun |
| <à adapter : un outil personnel par ligne> | kit (`modeles/…`), ou écrit ici | commit du kit d'où vient la copie | `~/.claude/skills/<nom>` |

## Lier un outil

- Claude Code charge un skill personnel depuis `~/.claude/skills/<nom>/`, dans
  tous les projets du poste. Ce dossier peut être un lien symbolique vers un autre
  dossier (documentation de Claude Code, « Choose where skills load »).
- Sous Windows, un lien symbolique demande les droits d'administrateur ou le mode
  développeur. Une jonction n'en demande pas
  (`New-Item -ItemType Junction -Path "$HOME\.claude\skills\<nom>" -Target "<accueil>\outils\skills\<nom>"`),
  mais la documentation ne la cite pas. Essayée le 29/11/2026 sur le premier
  poste qui a un accueil : un skill d'essai lié par une jonction a été chargé et
  lancé dans une session ouverte dans l'accueil. Si elle n'était pas suivie sur un
  autre poste : une copie simple dans `~/.claude`, et une comparaison qui signale
  l'écart.
- Un skill personnel l'emporte sur le skill du projet du même nom ; pour les
  agents, c'est l'inverse (documentation de Claude Code). Une copie personnelle en
  retard s'applique donc dans tous les dépôts : la tenir à jour.
- Ne pas lier directement au dossier du kit : son contenu change avec la branche
  en cours.

## Tenir les copies à jour

Une copie d'un outil du kit note sa source et le commit du kit d'où elle vient.
Pour savoir de quel côté les choses ont changé, comparer trois états : la copie,
le kit à ce commit, et le kit sur `main`. Vaut pour les outils personnels comme
pour les outils propres à l'accueil (tableau ci-dessus) ; le kit se lit par Git
(`git -C "<kit>" diff <commit noté> origin/main -- <source>`), pas dans son
dossier, qui montre la branche en cours.

| Copie | Kit depuis le commit noté | Ce qu'on fait |
|---|---|---|
| inchangée | inchangé | rien |
| inchangée | changé | mettre la copie à jour, noter le nouveau commit |
| changée | inchangé | faire remonter l'amélioration au kit (`README.md`) |
| changée | changé | fusionner à la main |

## Lister les skills des dépôts gérés (à l'essai)

`lister_skills.py` tourne au démarrage de chaque conversation de l'accueil (hook
de `.claude/settings.json`). Il sert la règle de `CLAUDE.md` : lire les skills
d'un dépôt, leur `DEPOT.md` et son `.claude/kit.toml` avant d'écrire un plan qui
le touche.

- Les dépôts sont les dossiers des règles `Read(<dossier>/**)` de
  `.claude/settings.json` : un dépôt ajouté là apparaît dans la liste.
- Une ligne par dépôt : nombre de skills, modèle de chemin, noms. Rien du
  contenu des skills. « aucun skill » pour un dépôt qui n'en a pas, « dossier
  absent » pour un dossier introuvable.
- Seuls les noms au format d'un skill (`[a-z0-9][a-z0-9-]{0,63}`) sont
  affichés, pour les dépôts comme pour le kit : un nom de dossier vient du dépôt
  et entre dans le contexte de chaque conversation. Les autres sont comptés
  (« 1 nom hors format, non affiché »).
- Les skills sont ceux du dossier tel qu'il est, sur sa branche en cours : une
  copie de travail peut en montrer moins que le dépôt principal.
- Deux marques : `(DEPOT.md)` après un skill qui a des consignes propres au
  dépôt, `(.claude/kit.toml présent)` pour un dépôt qui a ses paramètres.
- Le kit se reconnaît à son dossier `modeles/.claude/skills`. Il est lu par Git
  sur `origin/main`, ou sur `main` si `origin/main` n'existe pas : la ligne nomme
  la référence lue et donne la commande qui affiche un skill modèle.
- Sans réseau ni modification. Toute erreur (`settings.json` illisible, Git
  absent) devient une ligne de texte, et chaque commande Git a un délai maximal
  de 5 secondes : le démarrage n'est jamais bloqué.

## Compter les jetons du poste (à l'essai)

`compter_jetons.py` se lance à la main : `python -I outils/compter_jetons.py`.

- Pour chaque dépôt géré et pour l'accueil, il lit les conversations du poste
  (`~/.claude/projects/`) et écrit `journal/<projet>/jetons.csv`, au format du
  kit : une ligne par conversation, branche, jour, modèle, vitesse et palier,
  avec les jetons, les prix et le coût au tarif de l'API. Une copie de travail
  est comptée avec son dépôt principal.
- Il relève la ligne repère des sessions lancées depuis l'accueil et écrit
  `journal/reperes.csv`. Il dépose le coût des conversations de l'accueil dans
  `~/.claude/accueil-couts/`, pour le comptage du dépôt visé
  (`journal/README.md`).
- Il n'écrit rien dans les dépôts et n'utilise pas le réseau. Aucun contenu de
  conversation n'est recopié.
- Le calcul et les tarifs sont ceux du kit, sans copie : le kit est le dépôt
  géré qui a un dossier `modeles/.claude/skills`. Les modules du skill
  `archiver-les-conversations` (tous ses fichiers `.py`, sans ses tests) et
  `tarifs.csv` y sont lus par Git sur `origin/main` (ou `main`), puis
  importés : un module ajouté au kit est pris sans rien changer ici. Seuls les
  fichiers au nom d'un module Python (`[A-Za-z_][A-Za-z0-9_]*.py`) sont
  extraits : un autre nom pourrait s'écrire hors du dossier d'extraction. Si le kit
  renomme une de leurs fonctions, ou s'il est trop ancien pour les coûts de
  l'accueil, l'outil s'arrête avec une erreur : l'adapter alors.
- Erreurs : `settings.json` illisible, kit introuvable ou illisible : une ligne
  « Comptage impossible : … Rien n'a été écrit. », code 1. Dossier absent : une
  ligne, les autres dépôts sont comptés. Registre des lancements absent, vide ou
  mal formé : une ligne, rien n'est déposé.
- Limites : les sessions dans le cloud et claude.ai ne sont pas comptées ; un
  dossier de conversations qui n'est ni un dépôt géré ni l'accueil non plus ;
  une conversation en cours d'écriture peut être refusée par le calcul du kit,
  et le projet qui la contient n'est alors pas compté (« comptage
  impossible ») ; le coût est hypothétique, le forfait n'étant pas facturé au
  jeton.

## Tests

`uvx --offline pytest -p no:cacheprovider outils/tests` ;
`uvx --offline ruff check outils` et `uvx --offline ruff format --check outils`.
Les tests du comptage construisent un kit jetable avec les modules du vrai kit,
trouvé parmi les dépôts gérés : sans lui, ils sont sautés.
