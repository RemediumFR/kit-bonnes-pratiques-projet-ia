---
name: pause-avant-limite
description: "À suivre quand un long travail commence, avant chaque étape lourde si l'usage du forfait est haut, et quand le membre parle de limite d'usage, de 95 %, de pause ou de réveil. Claude s'arrête à un point stable avant la limite et programme sa reprise après la remise à zéro."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Pause avant la limite d'usage

Module « pause avant la limite d'usage », à l'essai (`docs/questions-ouvertes.md`).
Né d'une demande d'un membre pendant une longue session qui orchestrait plusieurs
sessions liées, hors du projet d'origine : pas encore éprouvé.

But : ne jamais être coupé par la limite d'usage du forfait au milieu d'une
opération qu'il faudrait relancer. À 95 % d'usage ou plus, ne pas commencer une
étape qui risque de dépasser 100 % : s'arrêter à un point stable, puis se faire
réveiller quelques minutes après la remise à zéro.

Une session coupée par la limite ne peut plus rien faire, même pas poser un
réveil. Tout ce qui sert à reprendre doit donc être prêt **avant**.

Exige l'application de bureau Claude : la lecture de l'usage et les tâches
planifiées sont des outils de l'application. Dans un terminal, demander au membre
le pourcentage et l'heure de remise à zéro, et poser le réveil avec `CronCreate`
seulement.

## 1. Lire l'usage

Outil : `mcp__ccd_session_mgmt__get_usage` (sans paramètre). Il est souvent
différé : le charger d'abord avec `ToolSearch`, requête
`select:mcp__ccd_session_mgmt__get_usage,CronCreate,CronDelete,CronList`.

Dans `plan.windows`, chaque fenêtre a `label`, `percentUsed`, `resetsAt` (UTC) et
`resetsIn` :

- `5-hour limit` : la fenêtre principale ;
- `Weekly · all models` : la limite hebdomadaire ;
- `Weekly · <modèle>` : ne compte que si la session utilise ce modèle.

Cas particuliers de `plan.status` :

- `not_applicable` (clé d'API, Bedrock, Vertex, passerelle) : pas de limite de
  forfait, le skill ne s'applique pas ;
- `unavailable` : la note dit si une nouvelle lecture peut aboutir. Réessayer une
  fois avant l'étape lourde suivante. Si l'usage reste illisible, travailler par
  petites étapes avec un point stable (commit) après chacune, et le dire au membre
  en une ligne.

Convertir `resetsAt` en heure locale, sans calcul de tête : Paris est à UTC+1 en
hiver et UTC+2 en été, et le poste peut être ailleurs. Sous Windows (PowerShell,
ou `powershell.exe -NoProfile -Command "…"` depuis Git Bash) :

```powershell
$t = [datetimeoffset]::Parse('2026-11-27T02:09:59.980Z').ToLocalTime().AddSeconds(1); $w = $t.AddMinutes(5); "reset {0:dd/MM HH:mm zzz} | cron {1} {2} {3} {4} * | fireAt {5}" -f $t, $w.Minute, $w.Hour, $w.Day, $w.Month, $w.ToString("yyyy-MM-dd'T'HH:mm:00zzz"); [TimeZoneInfo]::Local.Id
```

Ailleurs : `date -d '2026-11-27T02:09:59Z' '+%d/%m %H:%M %z'` (GNU) ou
l'équivalent BSD.

## 2. Quand relire

- Au démarrage d'un long travail ; dire alors au membre le pourcentage et l'heure
  de remise à zéro.
- Avant chaque étape lourde : essais dans le navigateur, gros calcul ou
  construction, série de sous-agents ou de sessions liées, fusion avec contrôles,
  longue relecture, série complète des tests.
- Après chaque étape lourde, pour en mesurer le coût (section 3).

Inutile de relire avant une étape légère (une modification, un commit, un
message) tant qu'on est sous 90 %.

## 3. Estimer le coût d'une étape

Noter au fil de la session le pourcentage avant et après chaque étape lourde, par
exemple : « essais dans le navigateur : 58 → 64 % (6 points) ». Le coût probable
d'une étape est celui de l'étape passée la plus proche par sa nature, avec une
marge de moitié (6 points → compter 9).

Sans historique, toute étape lourde est risquée au-delà de 95 %. Les sessions et
sous-agents qui tournent en parallèle puisent dans la même limite : ajouter ce
qu'ils consomment pendant l'étape. Repère constaté dans un autre projet
(28/11/2026) : six à sept sous-agents lancés en même temps ont pris 24 à 30 points
de la limite de 5 heures en 25 à 40 minutes.

## 4. À 95 % ou plus : décider

Avant l'étape suivante, comparer son coût estimé à ce qui reste
(100 − `percentUsed`).

- **Elle tient largement** (étape légère, ou coût estimé nettement sous le
  reste) : continuer, et relire l'usage avant l'étape suivante.
- **Elle risque d'être coupée** : ne pas la commencer. Passer à la section 5.

On décide sur la fenêtre la plus contraignante. Si la limite hebdomadaire est elle
aussi à 95 % ou plus, la reprise attend sa propre remise à zéro, souvent dans
plusieurs jours : le dire au membre.

## 5. Faire la pause

1. **Point stable.** Finir l'opération en cours si elle est courte, sinon la
   ramener proprement à l'état d'avant : aucun fichier à moitié modifié, aucune
   fusion entamée. Commit sur la branche de travail si les règles du projet le
   prévoient ; aucun envoi que le plan validé ne prévoit pas.
2. **Parallèle.** Ne lancer aucune nouvelle session liée ni aucun sous-agent ;
   demander à ceux qui tournent de s'arrêter à un point stable.
3. **Fichier de reprise**, si le travail est long ou si le réveil démarre une
   session neuve (section 6). Le placer hors du dépôt : dans le dossier de notes
   partagé des sessions liées s'il y en a un, sinon dans
   `~/.claude/reprises/<projet>-<AAAA-MM-JJ>.md`. Y écrire : dossier et branche,
   dernier commit, étapes faites, étape suivante et ordre de la suite, sessions
   liées et leur état, identifiant du réveil. Ni secret ni donnée personnelle.
4. **Réveil** (section 6), puis prévenir le membre (section 8) et **terminer le
   tour**. Pas de boucle d'attente ni de `sleep` : le réveil ne se déclenche que
   si la session est inactive.

## 6. Programmer le réveil

Heure : 5 minutes après `resetsAt`, en heure locale, en évitant les minutes :00 et
:30 (avec une remise à zéro à 3 h 10, réveil à 3 h 15).

| Outil | Avantage | Limite |
|---|---|---|
| `CronCreate` avec `recurring: false` | réveille **cette** session, avec tout son contexte | disparaît si l'application ou la session se ferme |
| `mcp__scheduled-tasks__create_scheduled_task` avec `fireAt` | survit à la fermeture : la tâche part au prochain lancement de l'application | démarre une session **neuve**, sans mémoire de celle-ci |

**Par défaut : `CronCreate`**, plus un fichier de reprise si le travail est long.
Prendre la tâche planifiée quand l'application risque d'être fermée avant la
remise à zéro (le membre s'en va, attente de la limite hebdomadaire) ou quand le
contexte de la session est presque plein. Jamais les deux pour la même reprise :
deux sessions reprendraient le même travail en même temps.

- `CronCreate` : `cron` à 5 champs en heure **locale** avec jour et mois fixés
  (`"15 3 27 11 *"`), `recurring: false`, `prompt`. Garder l'identifiant rendu,
  pour `CronDelete` (`id`) ; `CronList` affiche les réveils posés. Annoncer l'heure
  que donne le résultat, pas celle de l'expression.
- Tâche planifiée : `taskId` (kebab-case, par exemple `reprise-<projet>`),
  `title`, `description`, `prompt`, `fireAt` au format ISO avec décalage
  (`"2026-11-27T03:15:00+01:00"`). Suppression :
  `mcp__scheduled-tasks__delete_scheduled_task` (`taskId`).

Le prompt du réveil doit se suffire à lui-même. Modèle :

> Reprise après la remise à zéro de la limite d'usage. 1) Charger et lire
> `mcp__ccd_session_mgmt__get_usage` ; si la fenêtre de 5 h est encore à 95 % ou
> plus, poser un nouveau réveil 5 minutes après le nouveau `resetsAt`, le dire en
> une ligne et s'arrêter. 2) Lire le fichier de reprise `<chemin absolu>`.
> 3) Vérifier l'état : dossier `<chemin>`, branche `<branche>`, dernier commit
> `<hash>`. 4) Reprendre à `<étape>`, puis `<suite, dans l'ordre>`. 5) Si tout est
> déjà fini, le dire en une ligne et ne rien faire d'autre. Suivre le skill
> `pause-avant-limite` pendant la suite.

Pour une tâche planifiée, écrire en plus le chemin absolu du projet et le contexte
utile : la session neuve ne sait rien.

Avec le mode boosté : le réveil reprend la chaîne à l'étape notée, dans les mêmes
règles ; il ne vaut jamais validation. Si la chaîne était arrêtée pour une autre
raison (skill `travailler-en-mode-booste`, section 5), il le dit et attend le
membre.

## 7. Filet de sécurité

Si l'usage est déjà haut au début d'un long travail (vers 60 % ou plus, ou si
plusieurs étapes lourdes restent à faire), poser le réveil **dès maintenant**, avec
un fichier de reprise tenu à jour : si la session est coupée malgré tout, la
reprise est prête. Le supprimer (`CronDelete`, ou `delete_scheduled_task`) quand
tout est fini avant la remise à zéro, et le dire.

## 8. Ce qu'on dit au membre

Une ou deux lignes, heures locales :

- Démarrage : « Limite de 5 h : 67 %, remise à zéro à 3 h 10 (heure de Paris). Je
  relirai l'usage avant chaque étape lourde ; réveil de secours posé pour le
  27 novembre à 3 h 15, supprimé si tout finit avant. »
- Pas de pause : « 96 % ; l'étape suivante est légère (environ 1 point), je
  continue. »
- Pause : « 96 %, remise à zéro à 3 h 10. Pause avant les essais dans le
  navigateur (environ 6 points) ; reprise à 3 h 15 par réveil, état noté dans
  `<fichier>`. »

## Interdits

- Ne jamais activer l'usage supplémentaire payant (`extraUsage`), même si cela
  éviterait la pause. S'il est déjà activé par le membre, faire quand même la
  pause et le signaler.
- Ne jamais modifier les réglages du compte ni ceux de l'application, et ne pas
  changer de modèle ou d'effort pour économiser l'usage sans demande du membre.
- Ne pas utiliser `ScheduleWakeup` : il ne sert qu'au mode `/loop`.
