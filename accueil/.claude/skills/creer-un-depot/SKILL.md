---
name: creer-un-depot
description: "À suivre quand le membre veut créer un nouveau dépôt sur ce poste depuis l'accueil. Poser quatre questions, lancer le seul `git init` d'un dossier neuf, inscrire le dépôt dans l'accueil et commiter cette inscription seule ; le contenu se fait ensuite dans une session du nouveau dépôt."
---

# Créer un dépôt depuis l'accueil

À l'essai : méthode appliquée une première fois dans un accueil le 13/12/2026
(`INVENTAIRE.md` du kit, section 8). Ce skill est une copie fidèle du kit
(`accueil/.claude/skills/creer-un-depot/`), jamais retouchée dans l'accueil :
une amélioration remonte au kit (`README.md`, « Procédures »), et la copie se
tient à jour comme les autres outils de l'accueil (`outils/README.md`, « Tenir
les copies à jour »).

L'accueil se limite au `git init` d'un dossier neuf, seule exception à la règle
« ne modifier aucun autre dépôt depuis l'accueil » (`CLAUDE.md`, « Règles »). Le
contenu du dépôt se fait ensuite dans une session ouverte dans ce dépôt
(`README.md`, « Équiper un dépôt, nouveau ou existant »).

## Ce que l'accueil ne fait jamais

- Écrire le contenu du nouveau dépôt (modèles du kit, documents, code), ni y
  commiter, ni y écrire quoi que ce soit après le `git init`.
- Lancer `git init` dans un dossier qui existe déjà, même vide.
- Pousser ; créer un dépôt distant (GitHub ou autre) sans décision du membre.

## 1. Poser les quatre questions

En un seul message, avant toute commande :

1. **L'emplacement** : le nom du dépôt et le chemin de son dossier, à côté des
   autres dépôts du poste (tableau « Dépôts gérés » de `CLAUDE.md`).
2. **Qui crée le dépôt** : l'accueil se limite au `git init` ; le contenu se fait
   dans une session du nouveau dépôt, où ses règles et ses hooks s'appliquent.
   Limite à dire : la toute première session d'un dossier vide n'a encore ni
   `CLAUDE.md` ni hooks, qui se lisent au démarrage ; ils s'appliquent à partir
   de la session qui suit leur premier commit.
3. **Le contenu de départ** : un dépôt vide, ou les modèles du kit lus sur
   `origin/main`, avec les modules à reprendre (`README.md` du kit, « Ce que
   contient `modeles/`, bloc par bloc »). La réponse va dans la fiche du dépôt ;
   la copie se fait dans la session du dépôt.
4. **L'inscription dans l'accueil** : ligne du tableau, fiche, règles `Read` et
   `Edit` (étape 3).

Attendre ensuite un accord explicite : des réponses aux questions ne sont pas un
accord pour lancer la commande.

## 2. Créer le dépôt Git

1. Vérifier que le dossier n'existe pas : `Test-Path "<dossier>"` (PowerShell),
   ou `test -e "<dossier>"` (Git Bash).
2. **S'il existe, même vide : s'arrêter.** Dire au membre ce qui s'y trouve
   (lecture seule : `ls -a "<dossier>"`, `git -C "<dossier>" status`) et lui
   demander la suite : un autre emplacement, ou équiper ce dossier dans une
   session ouverte dedans (`README.md`, « Équiper un dépôt, nouveau ou
   existant »). Rien n'est écrasé ni réinitialisé : un `git init` sur un dossier
   qui existe est une écriture hors de l'exception.
3. Sinon, depuis l'accueil : `git init -b main "<dossier>"`. Git crée le dossier
   et son dépôt, sur la branche `main`, sans fichier, sans commit et sans dépôt
   distant.
4. Vérifier, en lecture : `git -C "<dossier>" status` répond sur `main`, sans
   commit (« No commits yet »).

## 3. Inscrire le dépôt dans l'accueil

- **`CLAUDE.md`**, tableau « Dépôts gérés » : une ligne (nom, chemin, rôle s'il
  est connu ; consigne : « créé depuis l'accueil le JJ/MM/AAAA, contenu à faire
  dans une session du dépôt »).
- **`docs/depots.md`** : une fiche, avec toutes les rubriques du modèle. Adresse
  « aucune » ; outils du kit présents « aucun » ; version du kit reprise
  « inconnue » ; consignes : « depuis sa création, le JJ/MM/AAAA, l'accueil
  n'écrit plus rien dans ce dépôt » ; questions ouvertes : rôle du dépôt,
  propriétaire du contenu, modules du kit à reprendre, sauf ce que les réponses
  de l'étape 1 ont tranché.
- **`.claude/settings.json`** : une règle `Read` et une règle `Edit` (dans
  `deny`) pour le dossier, de la forme de `README.md`, « Mise en place »,
  point 3. La règle `Edit` refuse dès maintenant toute écriture de l'accueil dans
  le dépôt par un outil de fichiers ; la règle `Read` le fait lister au
  démarrage. Ajout au premier usage, qui n'avait inscrit que les deux premiers
  fichiers (`INVENTAIRE.md` du kit, section 8).

## 4. Commiter l'inscription, et elle seule

1. `git status` : si l'un des trois fichiers porte déjà des modifications sans
   rapport avec l'inscription, s'arrêter et demander au membre (les commiter
   d'abord à part, ou les laisser hors du commit).
2. `git commit -m "<message>" -- CLAUDE.md docs/depots.md .claude/settings.json` :
   avec des chemins, Git ne commite que ces fichiers, même si d'autres
   changements sont indexés ; le reste du travail en cours ne bouge pas.
3. `git show --stat HEAD` : le commit ne contient que ces trois fichiers.

## 5. Prévenir le membre

- Il ouvre le dossier une fois dans l'application de bureau (« New session » sur
  ce dossier) : une session ne se lance depuis l'accueil que dans un dossier déjà
  approuvé.
- Le contenu se fait ensuite dans une session du nouveau dépôt, ouverte par le
  membre ou lancée depuis l'accueil (registre et ligne repère,
  `journal/README.md`), selon `README.md`, « Équiper un dépôt, nouveau ou
  existant ». Après son premier commit, l'accueil complète la fiche (outils du
  kit présents, version du kit reprise).
- Un dépôt distant se décide plus tard, par le membre.

## Pourquoi pas tout depuis l'accueil

Un autre accueil avait créé un dépôt avec son contenu en une seule fois, puis n'y
avait plus écrit. Méthode écartée : l'exception restait ouverte pendant toute la
copie et les vérifications ; le contenu et ses jetons appartiennent à une
conversation du dépôt ; la procédure « Équiper » fait déjà ce travail depuis une
session du dépôt. Prix : un aller-retour de plus, et une première session du
dépôt sans ses hooks.
