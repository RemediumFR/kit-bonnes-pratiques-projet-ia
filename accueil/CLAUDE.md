# CLAUDE.md — dépôt d'accueil

Dépôt personnel de <à adapter : prénom du membre>, sur ce poste. Il sert à
s'orienter entre les dépôts du poste, à les lire et les comparer, à préparer les
demandes, et à tenir la documentation du poste (`README.md`).

## Règles

- Ne modifier aucun autre dépôt depuis l'accueil : ni par un outil de fichiers
  (refusé par `.claude/settings.json`), ni par une commande (`git -C`,
  redirection, script). Une modification se fait dans une session ouverte dans le
  dépôt concerné, lancée depuis l'accueil ou ouverte par le membre, avec une
  demande en trois parties : depuis l'accueil, les hooks du dépôt ne s'appliquent
  pas. Seule exception : `git init -b main` d'un dossier qui n'existe pas
  encore, à côté des autres dépôts du poste et hors de tout dépôt, pour créer un
  dépôt (skill `creer-un-depot`) ; plus rien n'y est écrit ensuite.
- Avant tout travail sur un dépôt, lire son `CLAUDE.md` et sa fiche
  (`docs/depots.md`).
- Avant d'écrire un plan qui touche un dépôt, lire les skills de ce dépôt que le
  plan concerne (tous en cas de doute), leur `DEPOT.md` et son
  `.claude/kit.toml` s'ils existent : `outils/lister_skills.py` en affiche les
  noms et les chemins au démarrage. Pour un dépôt sans skills du kit ou un
  nouveau dépôt, lire ceux de `modeles/` du kit sur `origin/main`, par Git
  (`git -C <kit> show origin/main:<chemin>`) : le dossier du kit montre la
  branche en cours, qui peut être en retard. Le plan nomme en tête les skills
  lus et se dit esquisse : le vrai plan se fait dans la session du dépôt.
- Chaque session lancée depuis l'accueil dans un dépôt (application ou
  `claude -p`) est inscrite dans `journal/lancements.csv` avant son lancement.
  Sa demande, gardée dans `journal/demandes/`, commence par la ligne repère
  `ACCUEIL-LANCEMENT <numéro> | dépôt <nom> | conversation <début de
  l'identifiant> | branche <branche>` (`journal/README.md`).
- Créer un dépôt : suivre le skill `creer-un-depot`. L'équiper ou le mettre à
  jour : suivre la procédure de `README.md`, « Procédures ».
- Rien n'est envoyé depuis l'accueil vers un dépôt géré : ni push ni PR.
  L'accueil n'a pas de dépôt distant, sauf décision du membre (`README.md`,
  « Mise en place »).
- Les données personnelles restent hors des dépôts gérés : chemins et notes
  dans l'accueil, listes de mots à masquer dans `~/.claude` ; jamais recopiées
  dans un dépôt géré ni dans une demande.
- Mettre à jour la fiche d'un dépôt quand ses outils du kit changent, et
  `docs/poste.md` quand un outil du poste change.
- <à adapter : façon de répondre, par exemple en important le guide de réponse
  d'un dépôt géré.>

## Dépôts gérés

| Dépôt | Chemin | Rôle | Consigne |
|---|---|---|---|
| kit de bonnes pratiques | <à adapter : chemin> | source des outils des dépôts | lire son `CLAUDE.md` ; modèles dans `modeles/` et `accueil/`, lus sur `origin/main` |
| <à adapter : un dépôt par ligne> | | | |

Détail de chaque dépôt : `docs/depots.md`. Outils du poste : `docs/poste.md`.
