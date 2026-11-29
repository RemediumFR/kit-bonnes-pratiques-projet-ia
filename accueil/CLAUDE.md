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
  pas.
- Avant tout travail sur un dépôt, lire son `CLAUDE.md` et sa fiche
  (`docs/depots.md`).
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
| kit de bonnes pratiques | <à adapter : chemin> | source des outils des dépôts | lire son `CLAUDE.md` ; modèles dans `modeles/` |
| <à adapter : un dépôt par ligne> | | | |

Détail de chaque dépôt : `docs/depots.md`. Outils du poste : `docs/poste.md`.
