---
name: preparer-une-modification
description: "À suivre quand une modification de code se prépare (fonctionnalité, correction, refonte), avant d'écrire la moindre ligne. Comprendre la demande, situer la tâche, présenter le plan et attendre sa validation, puis, si l'équipe empile ses PR, réserver sa place en haut de la pile."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Préparer une modification

Aucun fichier n'est créé ni modifié avant la validation explicite du plan.

## 1. Comprendre la demande

- Reformuler la demande en trois parties, selon `docs/guide-prompting.md` : ce que
  j'ai compris (la tâche), le contexte que je vais utiliser, les scénarios de
  vérification. Proposer les scénarios qui manquent.
- Si la demande touche à la ligne rouge produit (`CLAUDE.md`),
  s'arrêter et le signaler.

## 2. Situer la tâche dans le projet

- Repérer l'étape en cours dans la feuille de route (`docs/plan-et-decisions.md`).
- Lire sa liste dans `docs/listes-de-controle.md`. Les cases que la tâche concerne
  deviennent des scénarios de vérification.
- Ouvrir les documents de l'index utiles au sujet (décisions produit, architecture,
  sécurité...).
- Chercher le sujet de la tâche dans `docs/questions-ouvertes.md` et
  `docs/points-a-valider.md` : quelques mots-clés (module, champ, écran, numéro de
  point), par exemple
  `git grep -n -i -e "<mot>" -e "<autre mot>" -- docs/questions-ouvertes.md docs/points-a-valider.md`.
  Ne lire que les passages trouvés, et citer la recherche dans le plan (« aucune
  question ouverte sur … »). Dans le projet d'origine, cette recherche a remplacé
  une consigne « toujours lire » les deux documents : elle n'était tenue que dans
  moins d'une conversation sur deux, et faisait relire deux longs documents dont
  une petite partie touche la tâche (audit des jetons).
  Une question en attente qui touche la tâche est soit bloquante (s'arrêter et le
  dire), soit appliquée en attendant selon sa proposition, isolée, marquée
  `# EN ATTENTE <numéro>` et inscrite au tableau « Ce que le code applique en
  attendant une réponse » (règle : `docs/points-a-valider.md`, « Mode d'emploi »).
- Avant de proposer la branche de départ d'une nouvelle PR : `git fetch`, puis
  dire dans le plan de quelle branche elle part et pourquoi. Si l'équipe empile ses
  PR (module « PR empilées ») : lancer
  `uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/stack_status.py`
  et citer sa réponse dans le plan. La nouvelle branche part du haut de la pile
  qu'il annonce (`docs/guide-git.md`, « PR empilées »), jamais d'une base déduite
  de la liste des PR : dans le projet d'origine, une base proposée sans lire la
  pile a dû être corrigée.

## 3. Lire avant de proposer

- Lire le code concerné, et le code voisin pour en suivre les conventions.
- Lister tout ce qui sera touché : les appelants du code modifié, les tests, les
  données de test, la configuration (`.env.example`), les migrations, la
  documentation. C'est le périmètre réel de la tâche.
- Identifier ce qui peut casser au-delà des fichiers modifiés.
- **Changement de visibilité ou de droits** (qui voit quoi, qui peut faire quoi ;
  à l'essai) : chercher tous les appelants de la fonction modifiée
  (`git grep -n <fonction>`) et noter dans le plan la réponse actuelle de chacun
  (200 avec une liste vide, 400, 404) avant d'écrire les scénarios. Dans le projet
  d'origine, un plan attendait un 404 là où la règle existante répondait une liste
  vide, et une PR a changé un 400 en 404 que le plan n'avait pas prévu, parce
  qu'une fonction voisine appelait celle qu'elle modifiait.
- **Choix sensibles en toutes lettres** (à l'essai) : un choix en zone sensible
  (verrou, filtre, droit, réponse d'erreur, calcul d'un montant) s'écrit dans le
  plan tel que le code l'écrira, pas seulement son intention. Exemple
  (PostgreSQL) : « verrou `FOR NO KEY UPDATE` sur la ligne du parent, tenu pendant
  l'appel extérieur » plutôt que « verrou sur la ligne du parent ». Un plan vague
  laisse le choix à celui qui écrit le code, sans validation.

Si la tâche reprend une fonctionnalité d'un logiciel existant (module « reprise
d'un logiciel existant »), le vérifier de façon ciblée, jamais en entier :

1. Partir de l'inventaire du logiciel repris (`CLAUDE.md`, « Reprise d'un logiciel
   existant ») : où se trouve chaque chose, et le nom de chaque champ dans
   l'original.
2. Pour chaque champ ou règle repris, deux questions. Où l'original le
   recueille-t-il (écrans, formulaires) ? Où l'utilise-t-il (code, documents
   produits) ? Une recherche suffit : `git grep -n "<clé>" -- legacy/`.
3. Un champ utilisé mais jamais recueilli, ou recueilli dans un autre format que
   celui qu'affiche un document, est un défaut de l'original : il va dans
   l'inventaire, et devient un écart voulu dans les tests de caractérisation.
4. Si la recherche porte sur beaucoup de champs, la confier à un sous-agent en
   lecture seule, qui ne rapporte que ses constats.

Tout choix de type, de liste ou de règle que ni le logiciel repris, ni la loi, ni
une décision consignée n'imposent devient un point de `docs/points-a-valider.md`,
avec une proposition appliquée en attendant la réponse.

## 4. Choisir la solution la plus simple

Dans l'ordre, s'arrêter au premier échelon qui suffit :

1. Est-ce nécessaire ? Ne pas faire ce qui n'est pas demandé.
2. Réutiliser ce qui existe dans le projet.
3. Utiliser ce que fournissent Django, React ou Python.
4. Utiliser une dépendance déjà installée. Jamais de nouvelle dépendance pour
   quelques lignes ; sinon, l'évaluer avec la grille de `docs/outils.md`.
5. Écrire du neuf, le minimum qui fonctionne et reste lisible.

Ne jamais retirer pour faire court : validation des saisies, gestion des erreurs,
sécurité, accessibilité, `tenant_id` et filtrage par locataire, `transaction.atomic()`,
champ `version`, journal d'audit, commentaires, annotations de type, tests.

## 5. Choisir les procédures suivantes

- Une table est créée ou modifiée : skill `modeliser-les-donnees`.
- Il s'agit d'un bug : skill `corriger-un-bug`.
- Des tests sont écrits ou modifiés : skill `ecrire-des-tests`.

## 6. Présenter le plan

Format :

- **Ce que j'ai compris** : la tâche.
- **Contexte utilisé** : fichiers, documents, décisions.
- **Scénarios de vérification** : ceux de la demande, ceux proposés, ceux tirés de la
  liste de contrôle, avec pour chacun la façon de le vérifier.
- **Ce qui sera touché**.
- **Consignes du dépôt appliquées** : chaque remplacement d'un `DEPOT.md` des skills
  que le plan suit, avec son risque, ou « aucune » (`CLAUDE.md`, « Consignes du
  dépôt »).
- **Choix** : ce qui est volontairement laissé de côté et pourquoi ; pourquoi du code
  neuf ou une dépendance, le cas échéant.
- **Points en attente** : questions ouvertes et points à valider que la tâche
  touche, nouveaux points à soumettre au responsable métier, défauts relevés dans
  le logiciel repris ; ou « aucun ».
- **Ce qui peut casser**, et comment on s'en assure.
- **Raccourcis prévus** : marqueur `RACCOURCI (avant <étape>) : <limite>`, ou aucun.
- **Signal** : un fichier qui dépasserait environ 800 lignes, avec une proposition
  de découpage par sujet métier.

Attendre la validation explicite avant d'écrire.

Avec le module « PR empilées », le plan d'une nouvelle PR annonce aussi sa
réservation (section 7) : branche, base, titre « [WIP] … ». Valider le plan, c'est
l'autoriser.

## 7. Réserver sa place dans la pile

Module « PR empilées ». Deux membres qui préparent chacun une PR sur le même haut de
pile, sans se voir, créent deux hauts. Le contrôle avant l'envoi arrive trop tard :
le travail est déjà fait sur la même base. Chaque membre réserve donc sa place dès
le début, et GitHub sert de mémoire commune de l'ordre des PR
(`docs/guide-git.md`, « Réserver sa place dans la pile »).

Juste après la validation du plan, avant d'écrire le moindre code :

1. `git fetch`, créer la branche sur le haut de la pile, puis relancer
   `stack_status.py` (section 2) : il doit répondre 0. Sinon, ne rien réserver
   et le dire (un autre membre a réservé entre-temps, ou la pile a deux hauts).
2. Un premier commit vide, que la fusion en « Squash and merge » fera
   disparaître : `git commit --allow-empty -m "chore: réserve la place de <sujet> dans la pile"`.
3. Envoyer la branche, seule sur sa ligne : `git push -u origin <branche>`
   (depuis un autre dossier : `git -C <dossier> push …`, jamais
   `cd <dossier> && git push …`, refusé par le hook avec le module
   « garde-fous de Claude Code »).
4. Ouvrir la PR, seule sur sa ligne :
   `gh pr create --head <branche> --base <haut de la pile> --label en-preparation --title "[WIP] <titre>" --body-file <fichier>`.
   Description courte, avec exactement ces cases (un test du hook
   `pr_followup_guard.py` vérifie qu'elles ne valent pas report) :

   ```text
   Place réservée, en préparation : <le sujet en une ligne>.

   À faire après l'ouverture :
   - [ ] Archive des conversations
   - [ ] Comptage des jetons
   - [ ] Ligne dans docs/bienvenue.md
   ```
5. Renommer la conversation « PR #N : sujet » (skill `preparer-la-pr`,
   section 6), puis seulement commencer le travail. L'archive, les jetons et
   `docs/bienvenue.md` se font au passage en « prête à relire ». Avec le module
   « garde-fous de Claude Code », le hook n'exige d'abord que le renommage ;
   après le passage en « prête à relire », il refuse l'envoi suivant tant
   qu'une étape manque (faite, ou case « Reporté — <étape> : <raison> » ou
   « Sans objet — <étape> » dans la description ; ces cases-ci n'en valent pas).

La validation du plan vaut accord pour ces deux seuls envois (branche avec son
commit vide, et PR étiquetée `en-preparation`), et pour rien d'autre : tout
envoi suivant, et le passage en « prête à relire », demandent l'accord habituel
(skill `preparer-la-pr`, section 6).

Pas de réservation pour :

- une branche `discussion/…`, qui n'aura jamais de PR ;
- un commit ajouté à une PR existante (skill `completer-une-pr-empilee`) ;
- avec le module « mode boosté », une branche `boost/…` : la chaîne suit son propre
  skill (`travailler-en-mode-booste`) ;
- une seconde pile voulue : la réserver de même, mais la décision d'y poser
  l'étiquette `pile-parallele` revient à un humain, qui la note dans le plan.

Les deux étiquettes (`en-preparation`, `pile-parallele`) se créent une fois sur
GitHub, avec l'accord d'un membre. La réservation passe par l'étiquette, pas par
une vraie PR brouillon : sur un dépôt privé, les brouillons demandent une offre
payante de GitHub. Le contrôle de la pile compte quand même un brouillon comme une
place réservée.

## 8. Après la modification

- Lancer le lint et les tests ; corriger avant de rendre la main.
- Prouver ce qui est affirmé : commande lancée et extrait du résultat ; distinguer
  vérifié, déduit, supposé.
- Terminer par ce qui n'a pas été vérifié et les risques.
- Les choix faits seront repris dans la PR (skill `preparer-la-pr`).

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- Ponytail (`DietrichGebert/ponytail`, licence MIT) : lire avant d'agir, lister tout ce qui sera
  touché, échelle « moins de code », ce qu'on ne retire jamais.
- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : reformuler la demande avant d'agir.
- Série vidéo « How To Become a 10x AI-Native Developer » de @youraveragetechbro
  (épisode 6) : la demande en trois parties.
