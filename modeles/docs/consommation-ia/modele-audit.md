# Modèle d'audit de la consommation de jetons

Squelette d'un audit ponctuel : comment l'équipe utilise ses jetons Claude Code, ce
qui coûte le plus, ce que Claude lit et à quel moment, et comment réduire. Copier
ce fichier en `audit-AAAA-MM-JJ.md` dans ce dossier, puis remplir chaque rubrique. Un audit n'est
pas tenu à jour : le comptage courant reste dans les fichiers `<prénom>.csv` de ce
dossier (skill `archiver-les-conversations`, section 5).

Module « conversations et jetons ». Les leçons de l'audit du projet d'origine sont
déjà dans `docs/guide-prompting.md` (« Résumer ou repartir », « Niveaux d'effort »,
repères ; « Sous-agents ») : l'audit sert à les vérifier sur son propre projet.

Dernière mise à jour : JJ/MM/AAAA.

## En bref

<à adapter : coût hypothétique au tarif de l'API, par membre, avec la période et le
nombre de requêtes ; ce qui coûte le plus ; les deux ou trois premiers leviers.>

## Méthode

- **Source** : les conversations enregistrées sur le poste
  (`~/.claude/projects/`, dossier principal et copies de travail, sous-agents
  compris). Ne lire que des métadonnées : branche Git active (`gitBranch`), heure,
  compteurs de jetons de chaque réponse, et au plus des tailles, des noms d'outils
  et le premier mot des commandes. Aucun contenu de conversation.
- **Déduplication** : la même que `count_tokens.py` (une réponse écrite plusieurs
  fois, ou recopiée dans une conversation copiée, compte une fois).
- **Prix** : `tarifs.csv` de ce dossier, avec ses paliers.
- **Branche → PR** : `gh pr list --state all --json number,headRefName`, ou
  directement `count_tokens.py --by-branch`.
- **Contrôle** : le recalcul doit retrouver les fichiers `<prénom>.csv` (colonne
  `cout_usd`) à quelques centimes près par conversation et par jour ; expliquer
  chaque écart (par exemple un comptage arrêté avant la fin de la journée).
- **Script de l'audit** : jetable, hors du dépôt (notes de session), sauf s'il
  devient un comptage permanent (alors dans le skill, avec ses tests).
- Pour chaque chiffre : dire s'il est vérifié, déduit ou supposé
  (`CLAUDE.md`, « Façon de travailler »).

## Ce qui coûte

- **Par type de jeton** : relecture du contexte (lecture du cache), écriture du
  cache, sortie (réponses et réflexion), entrée hors cache. Coût et part de
  chacun.
- **Par catégorie de PR** (classement propre à l'audit, à dire déduit) : produit,
  socle, règles et documents, outils, hors PR.
- **Par PR** : coût, nombre de conversations, lignes modifiées d'après GitHub.

Vérifier qu'une répartition couvre tout : chaque élément classé une fois, et la
somme des parts égale au total (`docs/guide-prompting.md`, « Erreurs de Claude
constatées »).

## Pourquoi ça coûte

Pistes à mesurer, chacune avec son tableau :

1. **Taille du contexte au moment de la requête** : requêtes, coût et coût moyen
   par tranche (moins de 50 000 jetons, 50 000 à 100 000, 100 000 à 200 000,
   200 000 à 400 000, plus de 400 000).
2. **Plusieurs PR dans une même conversation** : nombre de branches par
   conversation, contexte maximal atteint.
3. **Reprise après une pause** : requêtes qui réécrivent plus de la moitié du
   contexte dans le cache, hors première requête d'une conversation.
4. **Sous-agents** : coût, par modèle et par type de tâche (relecture, lecture,
   faits sur un outil) ; que rapporterait un modèle moins cher sur les lectures
   simples, paliers de prix compris.
5. **Sortie**, seule part que l'effort fait varier.
6. **Part fixe** de chaque requête (instructions de Claude Code, définitions
   d'outils, `CLAUDE.md`, plan, mémoire) : la mesurer avant de vouloir raccourcir
   les instructions.

## Ce que contient le contexte (facultatif)

Pour juger un outil qui promet de réduire les lectures (cartographie du code) :
pour chaque requête, reconstituer ce qu'elle relit en remontant la conversation
jusqu'à son début ou à son dernier résumé automatique ; classer les résultats
d'outils (lecture de fichier, recherche, commande de lecture, autres commandes,
sous-agents, web). Mesurer d'abord le nombre de caractères par jeton sur ses
propres conversations, plutôt que de le supposer, et dire la sensibilité du
résultat à ce ratio.

## Ce que Claude lit, et à quel moment (facultatif)

Question : Claude lit-il les documents et les skills au bon moment, et charge-t-il
trop de choses au début de chaque conversation ? Mesure par
`.claude/skills/archiver-les-conversations/measure_reads.py` (skill
`archiver-les-conversations`, section 5), qui n'affiche que des chemins du dépôt,
des noms d'outils et des tailles, jamais le texte d'une conversation.

- **Méthode** : conversations mesurées (poste, dossiers, période, nombre de
  conversations principales, de sous-agents et de réponses). « Jetons relus » :
  la taille de ce qui est lu, multipliée par le nombre de réponses qui suivent
  dans la conversation, jusqu'au prochain résumé automatique ; « part du relu » :
  rapportée à tout le contexte relu, mesuré par le bloc `usage` de chaque
  réponse. Taille des documents estimée (octets divisés par 4), taille du
  contexte mesurée. Skill ouvert : appelé par l'outil Skill, ou son `SKILL.md` lu
  sans être modifié ensuite dans la conversation.
- **Ce qui est chargé avant la première réponse** (rapport `contexte`) : taille
  (médiane, minimum, maximum), poids dans tout le relu, et part de chaque élément
  (`CLAUDE.md` et ce qu'il importe, mémoire, liste des skills, consignes des
  connecteurs).
- **Documents et skills lus en cours de conversation** (rapports `lectures` et
  `contexte`) : part du relu pour s'informer et pour modifier, façon de lire
  (lecture entière, partielle, par commande), les plus relus, les skills lus comme
  des fichiers plutôt qu'ouverts.
- **Le skill attendu est-il ouvert ?** (rapport `skills`) : tableau « la
  conversation modifie… / skill attendu / ouvert (n sur N) ».
- **Une consigne « toujours lire »** : dans les conversations qui suivent
  `preparer-une-modification`, combien ont lu chaque document avant leur première
  modification ; une consigne que personne ne tient se remplace (dans le projet
  d'origine : une recherche ciblée, skill `preparer-une-modification`, section 2).
- **Pistes et suite donnée** : tableau « piste / effet attendu / suite donnée »,
  gains en ordres de grandeur, pas en mesures ; la décision et sa date.
- **Refaire la mesure** : après la fusion de la PR qui applique les pistes, sur
  les conversations postérieures (`--since <date de fusion>`, case dans
  `docs/listes-de-controle.md`) ; comparer le skill attendu ouvert (rapport
  `skills`) et la taille du chargement de départ (rapport `contexte`).
- **Limites** : jetons des documents estimés ; prix réduit de la lecture du cache
  non compté ; règles changées pendant la période ; skill lu dans une autre
  conversation non vu ; modification faite par une commande (et non par l'outil
  d'édition) non comptée ; membres dont les conversations ne sont pas sur le poste.

## Comment réduire

| Levier | Gain estimé | Suite donnée |
|---|---|---|
| <à adapter> | ordre de grandeur, pas une mesure | règle, outil, PR |

## Limites

<à adapter : requêtes rattachées à la branche active au moment où elles ont eu
lieu ; effort non enregistré dans les conversations ; membres dont les
conversations ne sont pas sur le poste de l'audit ; classements propres à
l'audit.>
