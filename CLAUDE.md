# CLAUDE.md — kit de bonnes pratiques

Règles de Claude Code pour travailler dans ce dépôt, le kit lui-même. Ne pas
confondre avec `modeles/CLAUDE.md`, le modèle à copier dans un nouveau projet,
ni avec `accueil/CLAUDE.md`, le modèle du dépôt d'accueil d'un poste.

## Façon de répondre et de travailler

- Appliquer à ce dépôt la rubrique « Façon de travailler » de `modeles/CLAUDE.md`
  (plan validé avant toute modification, format des réponses, preuves, ce qui n'a
  pas été vérifié) : la lire au début de chaque conversation.
- Chaque réponse suit le guide ci-dessous, « Répondre à Claude Code » : ligne en
  italique, modèle Q1, Q2… vide en haut et rempli en bas, effort conseillé sous
  chaque bloc, sous-agents listés avec le dossier de leur trace, prochaine étape
  posée comme une question du modèle.

@modeles/docs/guide-prompting.md

## Règles propres au kit

- Le kit rassemble les améliorations nées dans les dépôts qui l'utilisent (le
  projet d'origine et les autres) et celles écrites directement dans le kit ;
  `INVENTAIRE.md` dit d'où vient chaque partie. Une amélioration qui n'a pas
  encore fait ses preuves dans un projet reste « à l'essai » jusqu'à ce qu'un
  membre décide de la garder, après ses premiers usages réels (`INVENTAIRE.md`,
  section 8).
- Les dépôts sources sont en lecture seule depuis le kit.
- Le kit ne contient aucun nom propre d'un dépôt source (nom, prénoms, logiciels
  repris, mots du métier) : recherche `git grep -n -i -E` avant chaque PR.
- `INVENTAIRE.md` dit aussi ce qui reste à faire : le mettre à jour (section 10)
  dans chaque PR de mise à jour.
- Après toute modification de `modeles/` ou de `accueil/`, recompter les repères
  (`git grep -c "<à adapter" -- modeles`, puis `-- accueil`) et reporter les
  chiffres dans `README.md`.
- Les skills de `modeles/` sont des copies fidèles dans les dépôts : un skill
  n'a pas de repère `<à adapter`, mais des valeurs du dépôt (« valeur du dépôt
  « clé », dans `DEPOT.md` »), et commence par la ligne de tête que contrôle
  `modeles/.claude/hooks/tests/test_depot_md.py`. Un skill ajouté au kit entre
  dans sa liste `KIT_SKILLS` ; une clé renommée se signale dans la PR, car elle
  casse les `DEPOT.md` des dépôts à leur mise à jour.
- Aucun secret : gitleaks avant chaque PR.
- Garde-fous du kit, à l'essai (`.claude/settings.json`) : le hook `Stop` lance
  `modeles/.claude/hooks/turn_guard.py`, le contrôle du format de réponse des
  projets, sans copie : le modifier change aussi les sessions du kit, une fois
  fusionné. Des règles `deny` (outils Bash et PowerShell) freinent les formes
  les plus courantes de `gh pr merge` et de l'envoi vers `main`, sans garantie :
  une autre écriture de la commande passe, et `main` n'est pas protégée sur
  GitHub. `push_guard.py` n'est pas repris : il exige l'archive et les jetons,
  que le kit n'a pas. Interrupteur personnel : `PROJET_STOP_CHECKS=0` dans la
  rubrique `env` de `.claude/settings.local.json`, que `.gitignore` écarte.
- Commits et PR en français ; rien n'est envoyé ni ouvert sans accord explicite ;
  jamais de fusion par Claude.
