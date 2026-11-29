# Dépôt d'accueil — mode d'emploi

<à adapter : une phrase sur ce poste et son propriétaire.> Modèle du kit de bonnes
pratiques, à l'essai (`INVENTAIRE.md` du kit, section 8).

Un dépôt d'accueil est un dépôt personnel, un par poste, à côté des autres dépôts.
On y ouvre Claude Code pour s'orienter entre ses dépôts, les lire et les comparer,
préparer une demande, et tenir la documentation du poste. **On n'y modifie jamais
un autre dépôt** : chaque modification se fait dans une session ouverte dans le
dépôt concerné, la seule où ses règles, ses skills et ses hooks s'appliquent.

Dernière mise à jour : JJ/MM/AAAA.

## Ce qu'il contient

| Fichier | Rôle |
|---|---|
| `CLAUDE.md` | règles de l'accueil et tableau des dépôts gérés ; chargé à chaque conversation, donc court |
| `docs/depots.md` | une fiche par dépôt : outils du kit présents, version du kit reprise, adaptations, réglages personnels hors du dépôt, outils personnels qui s'y appliquent |
| `docs/poste.md` | outils du poste et leurs versions, réglages personnels de Claude Code, outils personnels, limites du poste, à faire |
| `outils/` | outils personnels (skills) en une seule copie, liée dans `~/.claude` (`outils/README.md`) |
| `docs/revues/` | documents de travail archivés, par exemple ceux des revues de ressources (dossier à créer au besoin) |
| `.claude/settings.json` | lecture permise et modification refusée dans les dépôts gérés |

## Mise en place

1. **Créer le dépôt** à côté des autres : copier le modèle depuis Git Bash
   (`cp -r <dossier du kit>/accueil/. ~/accueil/`), puis `git init -b main`.
   Pas de dépôt distant : l'accueil contient des chemins, des notes et des
   réglages personnels. Un dépôt distant privé seulement sur décision du membre ;
   les listes de mots à masquer restent dans `~/.claude`, hors de l'accueil.
2. **Remplir le tableau des dépôts gérés** (`CLAUDE.md`) et une fiche par dépôt
   (`docs/depots.md`). La version du kit reprise reste « inconnue » tant qu'elle
   n'a pas été notée.
3. **Écrire les chemins des dépôts gérés** dans `.claude/settings.json`, une règle
   `Read` et une règle `Edit` par dépôt. Forme des chemins : `//c/Users/<nom>/<dépôt>/**`
   (sous Windows, Claude Code ramène `C:\Users\…` à `/c/Users/…` ; `//` marque un
   chemin absolu). Les règles `allow` d'un projet ne s'appliquent qu'après
   l'acceptation de la confiance du dossier ; les règles `deny`, tout de suite.
4. **Remplir `docs/poste.md`.**
5. **Ranger les outils personnels** dans `outils/` et les lier (`outils/README.md`).
6. **Traiter les repères** (textes entre chevrons qui commencent par « à adapter
   : ») : `git grep --untracked -n "à adapter :"`, qui voit aussi les fichiers
   pas encore commités ; mettre la date du jour à la place de `JJ/MM/AAAA`.
7. **Essayer** : une conversation ouverte dans l'accueil répond sans chercher à
   « où est tel dépôt, quels outils du kit a-t-il » ; l'écriture d'un fichier
   d'un dépôt géré y est refusée.

## Travailler depuis l'accueil

- Lire, chercher, comparer dans les dépôts gérés : depuis l'accueil.
- Modifier un dépôt : une session ouverte dans ce dépôt, lancée depuis l'accueil
  (application de bureau) ou ouverte par le membre, avec une demande en trois
  parties préparée dans l'accueil. Depuis l'accueil, les hooks du dépôt ne
  s'appliquent pas : constaté, un envoi vers `main` que le garde-fou d'un dépôt
  refuse n'est pas refusé depuis une session ouverte ailleurs.
- Les règles `Edit` refusées couvrent les outils de fichiers de Claude et les
  redirections du shell (`>`), pas une commande comme `git -C <dépôt> commit` :
  c'est la consigne de `CLAUDE.md` qui l'interdit.
- Un changement sur plusieurs dépôts : une demande écrite une fois dans l'accueil,
  une session par dépôt.

## Deux procédures

### Mettre un dépôt à jour depuis le kit

1. Depuis l'accueil, comparer les outils du dépôt aux modèles du kit sur `main`
   (`git -C <kit> show main:modeles/<fichier>`), en partant de la version du kit
   notée dans sa fiche : séparer ce que le kit a changé depuis et ce que le dépôt
   a adapté.
2. Écrire la demande en trois parties, et l'ouvrir dans une session du dépôt, qui
   suit son skill `preparer-une-modification`.
3. Une fois la modification fusionnée dans le dépôt, noter dans sa fiche le
   nouveau commit du kit.

### Faire remonter au kit une amélioration née dans un dépôt

1. Depuis l'accueil, repérer l'amélioration (différence avec le kit, PR du
   dépôt) et vérifier qu'elle vaut pour tout projet.
2. Dans une session ouverte dans le kit : la généraliser, sans aucun nom propre du
   dépôt, et noter sa source dans `INVENTAIRE.md` ; elle reste « à l'essai » si
   elle n'a encore servi dans aucun projet (`CLAUDE.md` du kit).

## Ce qui ne change pas

- Chaque dépôt d'équipe garde sa copie des outils du kit : les autres membres en
  ont besoin, et les hooks ne se chargent que dans le dépôt. Seuls les outils
  personnels vivent dans l'accueil.
- « Ouvrir chaque conversation de travail dans le dépôt » (`docs/guide-prompting.md`
  des dépôts) reste vrai.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur
partage.

- Vidéo de Matt Pocock (@mattpocockuk) sur le « home repo », 12/11/2026 : un dépôt
  unique d'où l'on atteint ses autres dépôts par de simples chemins écrits dans le
  fichier de consignes. Adaptée ici : l'auteur y lance l'agent pour travailler sur
  tous ses dépôts et y range tous ses skills ; ici, l'accueil lit et prépare, et
  ne garde que les outils personnels.
