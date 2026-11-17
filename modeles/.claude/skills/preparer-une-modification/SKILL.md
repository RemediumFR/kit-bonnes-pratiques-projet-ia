---
name: preparer-une-modification
description: À suivre avant toute modification de code dans le projet (fonctionnalité, correction, refonte). Comprendre la demande, lire la liste de contrôle de l'étape en cours, repérer tout ce qui sera touché, choisir le moins de code possible, puis présenter le plan et attendre sa validation.
---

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
- Toujours lire `docs/questions-ouvertes.md` et `docs/points-a-valider.md`.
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

## 7. Après la modification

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
