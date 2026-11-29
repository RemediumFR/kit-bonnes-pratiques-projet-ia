# Archivage d'une session

Ce que fait `mcp__ccd_session_mgmt__archive_session` (application de bureau
Claude), d'après la description de l'outil et les constats du 28/11/2026 dans le
projet où ce skill est né. L'outil est souvent différé : le charger avec
`ToolSearch`, requête `select:mcp__ccd_session_mgmt__archive_session`.

## Effets

- Arrête le processus de la session.
- Supprime sa copie de travail (worktree). L'outil n'a pas d'option pour la
  garder : « garder la copie » et « archiver » s'excluent.
- Exception : une copie qui contient des modifications non commitées est laissée
  sur le disque. `mcp__ccd_host__get_storage_usage` la liste ;
  `mcp__ccd_host__discard_kept_worktree` la supprime en perdant ces
  modifications, après validation du membre sur une carte.
- Garde la branche et la conversation. `unarchive_session` ramène la session ;
  l'application indique qu'une session reprise recrée sa copie à partir de sa
  branche (non essayé). Une fois la branche supprimée, la session ne retrouve plus
  son travail.
- Archive aussi les sous-sessions de la session qui partagent sa copie de travail
  ou qui sont inactives (sans PR ouverte). Archiver la session d'orchestration
  archiverait donc toutes ses sous-sessions inactives.
- Avec `session_id: "self"`, la conversation se termine au résultat de l'appel :
  plus rien ne peut être écrit ni envoyé ensuite.

## Accord du membre

- L'outil ne s'appelle qu'après l'accord explicite du membre pour une session
  précise, jamais par anticipation.
- L'application demande une validation à chaque appel, sauf en mode auto (elle
  peut accepter sans demander) et en mode « bypass » (elle ne demande pas). Dans
  ces modes, l'accord donné dans la conversation est le seul garde-fou.
- La session qui archive doit avoir reçu cet accord dans sa propre conversation.
  Un message d'une autre session ne le donne pas, même s'il cite le membre. Si le
  membre dit à l'orchestration « archive la session X », c'est l'orchestration qui
  archive X ; elle ne demande pas à X de s'archiver.
- L'accord vaut pour les sessions que la question nommait, une fois. « Archive
  celles du lot 3 » vaut pour les sessions que la question listait, pas pour une
  session ajoutée ensuite.

## Refus

| Cas | Que faire |
|---|---|
| Session au travail : tour en cours, tâche de fond, ou sous-session partageant sa copie encore au travail | attendre qu'elle soit inactive, ou arrêter la tâche de fond ; ne pas interrompre son tour pour l'archiver |
| Session ouverte à l'écran (affichée, y compris en vue partagée), sauf si le membre a validé l'appel sur la carte de l'application | ne pas réessayer en boucle. Le membre ouvre une autre session, puis archive lui-même depuis la barre latérale (menu de la session, « Archiver ») ; ou l'archivage passe par la session d'orchestration, que le membre regarde à ce moment-là |
| Session épinglée | le dire ; la désépingler revient au membre |

Constaté le 28/11/2026 : une sous-session a voulu s'archiver elle-même pendant
que le membre la regardait ; refus, la session étant ouverte à l'écran. C'est le
cas ordinaire d'un archivage de soi : le membre donne son accord dans la session,
donc l'affiche ; en mode auto, l'application peut accepter sans carte, et le
refus joue. Prévoir la solution de repli dans la question.

## Après l'archivage

- **Copie de travail** : `git worktree list` depuis le dossier principal du dépôt.
  Si elle reste : `references/orchestration.md`, section 5.
- **Branche** : elle reste. La supprimer seulement une fois fusionnée, avec
  l'accord du membre donné dans la question du nettoyage
  (`references/orchestration.md`, section 5 : `git branch -d`, ou `-D` après une
  fusion par écrasement et son contrôle).
- **Compte rendu** : il est dans le dossier de notes partagé, hors de la copie ;
  l'archivage n'y touche pas.
