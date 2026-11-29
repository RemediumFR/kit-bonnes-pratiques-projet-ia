# Côté orchestration

La session d'orchestration lance les sous-sessions, lit leurs comptes rendus,
vérifie leurs branches, les mène jusqu'à la PR, puis nettoie après la fusion,
toujours avec l'accord du membre (`docs/orchestrer-des-sessions.md`). Elle
travaille dans le dossier principal du dépôt ou dans sa propre copie de travail ;
les copies des sous-sessions sont celles que l'application crée pour elles.

Outils, souvent différés : `ToolSearch` avec
`select:mcp__ccd_session_mgmt__list_sessions,mcp__ccd_session_mgmt__get_session,mcp__ccd_session_mgmt__archive_session,SendMessage`.

## 1. Au lancement d'une sous-session

En plus du brief (`docs/orchestrer-des-sessions.md`, section 2), écrire :

> Fin : applique le skill `cloturer-session` : compte rendu
> `<nom>-compte-rendu.md` dans le dossier de notes partagé `<chemin>`, commit sur
> ta branche, un seul message pour moi. Ni fusion, ni envoi, ni suppression de
> branche.

Si la sous-session doit rester disponible jusqu'à la fusion (correction probable
après la relecture de la PR, essai dans sa copie), ajouter : « Ne propose pas
l'archivage de ta session : je le proposerai au membre après la fusion. »

## 2. Demander la clôture

Quand une sous-session a fini sans clore (pas de commit, pas de compte rendu, ou
un dernier message qui n'en parle pas), ou quand le membre demande de clore un
lot. Pas quand elle attend une décision du membre : la lui transmettre d'abord.

Un seul message, `SendMessage` avec `to` égal à son identifiant `local_…`
(`list_sessions` avec `linked: true` ; la reconnaître par `name` ou `branch`).
Choisir **une** fin :

**A. Avec proposition d'archivage** (la session n'a plus de rôle avant la
fusion) :

> Clôture de <nom> : applique le skill `cloturer-session`. Compte rendu
> `<nom>-compte-rendu.md` dans le dossier de notes partagé, lint et tests si des
> fichiers ont changé, commit sur ta branche, puis un seul message pour moi. Ni
> fusion, ni envoi, ni suppression de branche. Ensuite, propose au membre
> d'archiver ta session ; ne l'archive que s'il l'accepte dans ta session.

**B. Sans archivage** (correction possible avant la fusion, essai dans sa copie) :

> Clôture de <nom> : applique le skill `cloturer-session`, sans proposer
> l'archivage : je peux encore avoir besoin de toi avant la fusion. Compte rendu
> `<nom>-compte-rendu.md` dans le dossier de notes partagé, lint et tests si des
> fichiers ont changé, commit sur ta branche, puis un seul message pour moi. Ni
> fusion, ni envoi, ni suppression de branche. Je proposerai l'archivage au
> membre après la fusion.

À ne jamais écrire :

- « garde ta copie de travail » avec « archive ta session » : l'archivage
  supprime la copie (message du 28/11/2026) ;
- « archive-toi » comme un ordre, ou « le membre est d'accord » : un message ne
  donne pas l'accord, la sous-session doit le recevoir du membre dans sa propre
  conversation ;
- plusieurs demandes de clôture successives à la même session : une seule, puis
  attendre son compte rendu.

## 3. Ne pas valider à la place du membre

- Une question qu'une sous-session pose au membre lui est transmise telle
  quelle ; l'orchestration n'y répond pas.
- Pour transmettre sa décision, citer ses mots : « Le membre a répondu : « … » ».
- Ne jamais répondre à une carte de permission ou de validation d'une autre
  session.
- Si le membre veut qu'une sous-session soit archivée, l'orchestration l'archive
  elle-même (section 5), avec cet accord.

## 4. À la réception du compte rendu

- Lire `<nom>-compte-rendu.md` dans le dossier de notes partagé : les messages
  arrivent parfois longtemps après leur envoi.
- Vérifier avant d'en parler au membre, une commande git par appel :
  `git diff --stat <branche principale>...<branche>` (rien hors des fichiers
  permis), lint et tests dans la copie de la sous-session,
  `git merge-tree --write-tree <branche principale> <branche>` (conflits
  prévisibles ; Git 2.38 ou plus, il n'écrit que des objets dans le dépôt), et
  `git -C "<copie>" status --short` vide.
- Reporter les lignes de la rubrique « À reporter dans les fichiers communs » sur
  la branche, dans un commit à part. Git refuse d'extraire une même branche dans
  deux copies de travail, et l'orchestration ne touche jamais la copie d'une
  session au travail :
  - sous-session archivée (sa copie est retirée, sa branche reste) :
    l'orchestration extrait la branche dans sa propre copie de travail
    (`git worktree add "<chemin>" <branche>`) et y fait le commit ;
  - sous-session gardée jusqu'à la fusion (fin B) : l'orchestration lui envoie
    les lignes et le nom des fichiers communs qu'elle peut toucher pour ce seul
    commit ; la sous-session le fait et répond avec son identifiant court.
- Puis préparer la PR (skill `preparer-la-pr`) avec l'accord du membre. La fusion
  revient à un humain.

## 5. Nettoyage après la fusion

Pour chaque sous-session dont la branche est fusionnée, avec l'accord du membre.
Avec le module « nettoyage de projet » : skill `nettoyer-le-projet` (sessions à
archiver, copies de travail, branches). Sans lui :

1. **Contrôles**, une commande git par appel. D'abord `git fetch --prune` : après
   une fusion sur GitHub, la branche principale locale est en retard. Puis, la
   branche est fusionnée si l'un des deux est vrai, sinon ne rien nettoyer et le
   dire :
   - `git merge-base --is-ancestor refs/heads/<branche> origin/<branche principale>`
     rend 0 (fusion ordinaire) ;
   - après une fusion par écrasement (« Squash and merge », celle de
     `docs/guide-git.md`), la branche n'est jamais ancêtre de la principale :
     `gh pr view <branche> --json state,headRefOid` répond `MERGED`, et
     `headRefOid` est égal à `git rev-parse refs/heads/<branche>` (rien n'a été
     ajouté après la fusion).

   Puis `git worktree list` et `git -C "<copie>" status --short` (vide ; sinon
   montrer la liste au membre avant toute chose). La session est inactive, pas
   épinglée, sans question en attente du membre, et son compte rendu est lu.
2. **Une seule question**, qui nomme chaque session, sa copie et sa branche, et dit
   ce qui en reste. Par exemple : « Les branches de A et B sont fusionnées.
   J'archive leurs sessions ? L'archivage arrête chaque session et supprime sa
   copie de travail ; je supprime ensuite les branches fusionnées. Les
   conversations restent dans les archives, mais sans branche elles ne pourront
   plus reprendre leur travail. »
3. **Sur un oui, pour les sessions nommées seulement** : `archive_session` pour
   chacune (un refus : `archivage.md`, « Refus » ; passer à la suivante et le dire
   à la fin) ; `git worktree list`, puis `git worktree prune` si la copie est
   marquée `prunable`, ou `git worktree remove "<chemin>"` si elle est présente et
   propre (avec des modifications : ne pas forcer, montrer la liste au membre) ;
   `git branch -d <branche>`. Après une fusion par écrasement, `-d` refuse :
   `git branch -D <branche>`, seulement après le contrôle du point 1, refait juste
   avant, et pour une branche que la question nommait.
4. **Dire au membre**, une ligne par session : archivée ou non, copie retirée ou
   non, branche supprimée ou non, et pourquoi.

Les comptes rendus du dossier de notes partagé restent : c'est l'historique du
lot.

## 6. La session d'orchestration elle-même

L'archiver archive aussi ses sous-sessions inactives. Seulement à la toute fin,
avec l'accord du membre, une fois chaque branche fusionnée ou mise de côté de son
accord, et après avoir noté l'état final (fichier de reprise hors du dépôt, ou
document de suivi du projet).
