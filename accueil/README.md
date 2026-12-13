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
| `outils/` | outils personnels (skills) en une seule copie, liée dans `~/.claude`, et deux outils propres à l'accueil : la liste des skills des dépôts gérés au démarrage, le comptage des jetons du poste (`outils/README.md`) |
| `journal/` | registre des lancements, demandes envoyées, comptage des jetons du poste (`journal/README.md`) |
| `docs/revues/` | documents de travail archivés, par exemple ceux des revues de ressources (dossier à créer au besoin) |
| `.claude/settings.json` | lecture permise et modification refusée dans les dépôts gérés ; hook de démarrage qui liste leurs skills |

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
   Lancer les tests des deux outils de l'accueil :
   `uvx --offline pytest -p no:cacheprovider outils/tests` (sans réseau ;
   `uvx pytest …` la première fois). Les tests du comptage ont besoin du kit
   parmi les dépôts gérés : sans lui, ils sont sautés.
6. **Traiter les repères** (textes entre chevrons qui commencent par « à adapter
   : ») : `git grep --untracked -n "à adapter :"`, qui voit aussi les fichiers
   pas encore commités ; mettre la date du jour à la place de `JJ/MM/AAAA`.
7. **Essayer** : une conversation ouverte dans l'accueil répond sans chercher à
   « où est tel dépôt, quels outils du kit a-t-il » ; l'écriture d'un fichier
   d'un dépôt géré y est refusée ; le démarrage affiche la liste des skills des
   dépôts gérés.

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
- Chaque session lancée est inscrite au registre avant son lancement, et sa
  demande commence par la ligne repère (`journal/README.md`) : le comptage du
  poste en tire le coût de chaque lancement, et dépose celui des conversations
  de l'accueil dans le comptage du dépôt visé.

## Procédures

À l'essai (`INVENTAIRE.md` du kit, section 8), comme les consignes du dépôt
(`DEPOT.md`) et les paramètres par dépôt (`.claude/kit.toml`) qu'elles écrivent.
Le kit livre trois sortes de fichiers, traitées différemment :

| Sorte | Exemples | Traitement |
|---|---|---|
| outils | skills, hooks, scripts, agents, CI | copies fidèles, jamais retouchées ; réglées par `.claude/kit.toml` et par un `DEPOT.md` à côté de chaque skill ; remplacées à chaque mise à jour |
| documents modèles | `CLAUDE.md`, `docs/`, `README.md` | remplis à l'import, puis propres au dépôt |
| squelettes de code | `backend/`, `frontend/` | copiés une fois, pour les modules retenus ; jamais sur du code en place |

Les modèles se lisent dans le kit sur `origin/main`, par Git : le dossier du kit
montre la branche en cours, qui peut être en retard. Le membre fait au besoin un
`git fetch` dans le kit avant de commencer.

### Créer un dépôt

Depuis l'accueil : c'est la seule écriture permise hors de l'accueil, jusqu'au
premier commit du nouveau dépôt.

1. Demander au membre le type de projet et les modules du kit à reprendre
   (`README.md` du kit, « Ce que contient `modeles/`, bloc par bloc »).
2. Lire les modèles sur `origin/main` du kit et noter le commit :
   `git -C "<kit>" rev-parse origin/main` (40 caractères).
3. Créer le dossier du dépôt et son dépôt Git :
   `mkdir "<nouveau dépôt>"`, puis `git -C "<nouveau dépôt>" init -b main`.
   Copier ensuite les modèles par Git, sans conversion des fins de ligne :
   `git -C "<kit>" -c core.autocrlf=false archive --format=tar origin/main modeles | tar -x -C "<nouveau dépôt>" --strip-components=1`,
   puis retirer les modules non retenus et leurs squelettes.
4. Écrire `.claude/kit.toml` d'après `.claude/kit.exemple.toml` : commit (celui
   du point 2) et date de l'import (JJ/MM/AAAA), nom et préfixe du projet, dossiers du code, modules et outils
   repris. Couper un contrôle exige sa ligne de risque. Le préfixe ne se change
   plus ensuite : l'état des hooks et la liste des mots à masquer en dépendent.
5. Écrire un `DEPOT.md` dans le dossier de chaque skill qui attend des valeurs du
   dépôt (puces « Valeur « clé » : … », « sans objet » permis, jamais vide) ou
   qui cite un document non repris. Forme : `CLAUDE.md` du dépôt, « Consignes
   du dépôt ». Chaque règle changée dans le `CLAUDE.md` rempli se compare aux
   skills qui la répètent : un désaccord devient un remplacement déclaré, avec
   la citation du skill et sa ligne « Risque : ».
6. Remplir les documents modèles (repères « à adapter »), puis vérifier,
   dans le nouveau dépôt :
   - le test de forme des `DEPOT.md` et celui des descriptions :
     `pytest -p no:cacheprovider -q .claude/hooks/tests/test_depot_md.py .claude/hooks/tests/test_skill_descriptions.py` ;
   - `python .claude/hooks/kit_status.py --check` : « valide », code 0 ;
   - les copies des outils identiques au kit au commit noté : extraire ce commit
     dans un dossier temporaire (commande du point 3, avec le commit à la place
     d'`origin/main`) et comparer (`diff -r`) chaque dossier d'outils ;
   - le nombre de tests collectés : si le dépôt a une configuration pytest à sa
     racine (`pyproject.toml`, `pytest.ini`), y ajouter `.claude/hooks/tests` (et
     les dossiers de tests des skills repris) à `testpaths` ; puis comparer
     `pytest --co -q` sans chemin au total des commandes avec chemin
     (`pytest --co -q .claude/hooks/tests`, et chaque dossier de tests de skill).
     Un `pytest` nu qui en collecte moins laisse des tests de côté.
7. Faire le premier commit du nouveau dépôt, puis l'inscrire dans l'accueil :
   ligne du tableau de `CLAUDE.md`, fiche dans `docs/depots.md` (commit du kit
   repris), règles `Read` et `Edit` dans `.claude/settings.json`.
8. Plus aucune écriture depuis l'accueil dans ce dépôt. Le membre ouvre le
   dossier une fois dans l'application avant tout lancement : une session ne se
   lance que dans un dossier déjà approuvé.

### Équiper un dépôt existant

1. Depuis l'accueil : lire le dépôt (son `CLAUDE.md`, ses outils, sa
   configuration), proposer au membre les modules du kit à reprendre, puis
   écrire la demande en trois parties, avec sa ligne repère
   (`journal/README.md`), et l'inscrire au registre.
2. Une session ouverte dans le dépôt copie les outils (commande du point 3 de
   « Créer un dépôt »), trie chaque écart entre le dépôt et le kit en quatre
   sortes (module non retenu, valeur à adapter, vraie consigne du dépôt, retard
   sur le kit), écrit `.claude/kit.toml` et les `DEPOT.md`, puis fait les
   vérifications du point 6. Aucun fichier existant n'est écrasé : un squelette
   de code ou un document modèle se compare au fichier en place, élément par
   élément.
3. Après la fusion de sa PR dans le dépôt, l'accueil met à jour la fiche du dépôt
   (commit du kit repris).

### Mettre un dépôt à jour depuis le kit

1. Depuis l'accueil, comparer chaque outil repris (liste dans `.claude/kit.toml`
   du dépôt) dans trois états : la copie du dépôt, le kit au commit noté dans
   `kit.toml`, le kit sur `origin/main`
   (`git -C "<kit>" diff <commit noté> origin/main -- modeles/<chemin>`). Une
   copie qui diffère du kit au commit noté a été retouchée : la retouche va dans
   un `DEPOT.md`, ou remonte au kit (procédure suivante).
2. Écrire la demande ; la session du dépôt remplace les copies par celles
   d'`origin/main` et note le nouveau commit dans `kit.toml`.
3. Elle relance le test de forme des `DEPOT.md`, qui signale un remplacement dont
   le passage cité a disparu du skill, puis `kit_status.py --check`, qui signale
   une clé ou un contrôle que le kit a renommé.
4. Retour arrière : un commit, qui rétablit les copies et le commit noté.
5. Après la fusion, l'accueil note le nouveau commit dans la fiche du dépôt.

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
