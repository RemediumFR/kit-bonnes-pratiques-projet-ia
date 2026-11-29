# Orchestrer des sous-sessions

Module « orchestration de sous-sessions », à l'essai (`docs/questions-ouvertes.md`).
Né hors du projet d'origine, dans un autre projet, où une conversation
d'orchestration a confié plusieurs lots de livraisons à des sous-sessions, du 26 au
29/11/2026. Il complète `docs/guide-prompting.md` (« Une conversation par sujet »,
« Sous-agents ») et, s'il est installé, le module « choix du modèle et de
l'effort » (`docs/choix-des-modeles.md`).

Exige l'application de bureau Claude : lancer une session est un outil de
l'application.

Dernière mise à jour : JJ/MM/AAAA.

## 1. Trois façons de confier un travail

| | Sous-agent | Sous-session | Session indépendante |
|---|---|---|---|
| Qui la lance | Claude, pendant son tour | Claude, depuis la conversation, ou le membre d'un clic sur une carte | le membre, depuis l'application |
| Le membre la voit, lui répond, l'arrête | non | oui | oui |
| Ce qu'elle sait | la consigne, rien d'autre | le brief, rien d'autre | le brief, rien d'autre |
| Ce qui revient | un rapport, à Claude seul, dans le même tour | une note à chaque fin de tour : les 400 premiers caractères de son rapport | rien |
| Ce qui reste | le rapport et une trace sur le poste | une branche, un compte rendu, une conversation qu'on peut rouvrir | de même |
| Pour | un morceau de la tâche en cours, dont seul le résultat compte | un travail entier qui finit par une branche ou un livrable, que le membre peut vouloir suivre | un autre sujet ou un autre dépôt |

Exemples : relever dans vingt fichiers où une fonction est appelée, c'est un
sous-agent ; écrire et essayer un lot sur sa branche, c'est une sous-session ;
revoir les consignes d'un autre dépôt, c'est une session indépendante.

« Sous-session » est le nom donné ici à la session liée de
`docs/guide-prompting.md`. Ce module ajoute un cas à celui du guide (deux gros
travaux sans fichier en commun) : **une livraison entière par sous-session**, sous
une conversation d'orchestration qui ne code pas. Conditions :

- chaque sous-session a sa copie de travail (worktree) et sa branche ;
- son brief liste les fichiers qu'elle peut toucher et les fichiers communs
  qu'elle ne touche pas ; ce qu'il faudrait y changer s'écrit dans son compte
  rendu, et l'orchestration le reporte ;
- au plus trois à la fois ;
- l'orchestration lance, transmet, vérifie ; elle ne valide jamais à la place du
  membre, et la branche suit ensuite les règles du projet (PR, relecture, fusion
  par un humain).

## 2. Le brief d'une sous-session

Le brief est la consigne de départ d'une sous-session : elle ne sait rien d'autre.
Il suit les trois parties de `docs/guide-prompting.md` et se suffit à lui-même.
Modèle :

```text
Dépôt : <dossier>. <Le projet en deux lignes.> Lis d'abord CLAUDE.md<, puis le skill …>.
Départ : branche <base>, commit <hash>. Vérifie-le avant tout
(git log --oneline -1, puis git log --oneline HEAD..<branche principale>) ;
si ta copie n'est pas à ce commit, ou s'il lui manque des commits de la branche
principale, arrête-toi et dis-le.
Tâche : <ce qu'il faut livrer>.
Décisions déjà prises par le membre : <citées avec ses mots>.
Tu peux toucher : <fichiers ou dossiers>. Tu ne touches pas : <fichiers communs> ;
un besoin hors de ton périmètre se note dans ton compte rendu.
Scénarios de vérification : <ce qui doit être vrai à la fin>.
Arrête-toi et demande au membre pour : <validations qui lui reviennent>.
Pour le reste, ne pose aucune question.
Essais : <commande> ; tes propres serveurs et ports, jamais ceux d'une autre session.
Fin : skill cloturer-session. Compte rendu <nom>-compte-rendu.md dans le dossier
de notes partagé <chemin>, commit sur ta branche, un seul message pour moi
(<identifiant de la session>). Ni fusion, ni envoi, ni suppression de branche.
```

- **Le dossier de notes partagé** est un dossier hors du dépôt, commun aux sessions
  d'une même famille : l'application en donne le chemin à chaque session. Les
  comptes rendus et les rapports d'essai y vont ; ni secret ni donnée personnelle.
- **Modèle et effort** se fixent au lancement, jamais au-dessus de ceux de la
  session qui lance (module « choix du modèle et de l'effort », s'il est
  installé : `docs/choix-des-modeles.md`, « Mise en pratique »).
- **La branche de départ se vérifie.** Constaté : la copie d'une sous-session
  partait d'une branche en retard sur la branche principale.

## 3. Quand la session ne peut pas être lancée

| Situation | Ce qui se passe | Repli |
|---|---|---|
| Tour ouvert par le rapport d'une autre session | l'application refuse le lancement | une carte (proposition de session que l'application affiche), que le membre démarre d'un clic ou d'un mot |
| Le membre écrit depuis un autre appareil (Remote Control) | constaté le 29/11/2026 : ni lancement, ni carte visible. Quand le membre écrit depuis le poste, une conversation qui a le Remote Control lance normalement (`docs/guide-prompting.md`, « Le Remote Control suit les sessions lancées ») | ci-dessous |
| Le travail est dans un autre dossier | une carte ne peut pas viser un autre dossier ; seul un lancement direct le peut, si le membre a nommé ce dossier | ci-dessous |
| Modèle plus cher ou effort plus haut que la session | le réglage demandé n'est pas appliqué | consigne d'attente, puis réglage, puis vraie consigne (module « choix du modèle et de l'effort », s'il est installé : `docs/choix-des-modeles.md`, « Mise en pratique ») ; ou ci-dessous |

Repli, dans cet ordre :

1. **Un sous-agent**, si le travail tient dans le tour, n'a pas besoin du membre et
   ne finit pas par une branche à lui.
2. **Un brief dans un fichier**, hors du dépôt : `~/.claude/reprises/brief-<sujet>.md`.
   En tête, trois lignes pour le membre : le dossier où ouvrir la session, le
   modèle, l'effort. Puis une ligne de séparation et le texte à coller. Claude dit
   au membre où est le fichier ; le membre ouvre la session.

Le brief écrit dans un fichier est ouvert par le membre, dans le bon dossier et au
bon réglage. Claude ne le fait pas exécuter par une session lancée dans le
dossier courant pour travailler sur un autre dépôt : elle partirait sans les
règles, les skills ni les hooks du dépôt visé. Ni par une session lancée sur un
autre modèle ou un autre effort que ceux du brief. Constaté le 29/11/2026 : une
analyse lancée dans le dossier d'un autre dépôt, sur un modèle et un effort plus
bas que prévu, a dû être refaite.

Jamais contourner un refus de l'application sous une autre forme : les replis
ci-dessus sont les seuls.

## 4. Suivre, vérifier, clore

- **Le compte rendu du dossier de notes fait foi.** La note ne cite que le début
  du rapport, et elle arrive parfois tard, quand l'orchestration est occupée.
- **Vérifier la branche avant d'en parler au membre** : `git diff --stat
  <principale>...<branche>` (rien hors des fichiers permis), les tests dans sa
  copie, `git merge-tree --write-tree <principale> <branche>` pour prévoir les
  conflits (Git 2.38 ou plus ; il n'écrit que des objets dans le dépôt, ni fichier
  ni branche). Un compte rendu est un rapport, pas une preuve.
- **Une question posée au membre lui est transmise telle quelle** ;
  l'orchestration n'y répond pas. Pour relayer sa décision, citer ses mots.
- **Clôture** : skill `cloturer-session`. Nettoyage après la fusion : skill
  `nettoyer-le-projet`, s'il est installé.

## 5. Une recette lourde part en sous-agent

Une recette dans le navigateur (captures, longs résultats, journaux) remplit le
contexte de la conversation qui la mène, et ce contexte est ensuite relu à chaque
réponse. Constaté : 60 % du contexte d'une orchestration pris par des captures et
des lectures longues. La confier à un sous-agent garde ce volume chez lui ; il
rend la liste des défauts avec leurs preuves, pas les captures.

- Il écrit son rapport dans un fichier du dossier de notes, pas seulement dans sa
  réponse.
- **Sa trace** : `~/.claude/projects/<projet>/<conversation>/subagents/agent-<id>.jsonl`.
  Elle contient ses appels d'outils et leurs résultats, pas ses conclusions.
  Sous Windows, le fichier `.output` de la tâche reste vide.
- **Pour voir où il en est sans l'interrompre** : copier cette trace, et faire
  lire la copie par un autre sous-agent (agent `lecteur`). Jamais la lire en
  entier dans la conversation.
- Un sous-agent n'a pas la liste de tâches de l'application.

## 6. Pièges constatés

- **Navigateur intégré dont le panneau est caché** : les captures échouent, la
  largeur de la page vaut 0, et les fonctions que le navigateur lance quand la
  page est affichée ou au repos (`requestAnimationFrame`, `requestIdleCallback`)
  ne tournent pas : un script attend sans fin. Demander au membre d'afficher le
  panneau, ou passer par un navigateur sans fenêtre (Edge, `--headless`).
- **Construction longue** (trois minutes dans cet autre projet) : grouper les
  corrections, puis reconstruire une fois.
- **Coût en parallèle** : six à sept sous-agents en même temps ont pris 24 à 30
  points de la limite de 5 heures en 25 à 40 minutes. Lire l'usage avant
  (skill `pause-avant-limite`, s'il est installé).
- **Serveurs d'essai** : jamais celui d'une autre session ; vérifier qu'un seul
  processus écoute sur le port.
