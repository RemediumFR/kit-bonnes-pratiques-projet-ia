# Plans du mode boosté

Un fichier par plan : `<nom>.md`, en minuscules, chiffres et tirets. Claude
l'écrit à la demande d'un membre (skill `travailler-en-mode-booste`) ; le membre
le valide en envoyant, seul dans son message, `mode boosté : go <nom>`. Le plan
est committé dans la première PR qu'il prévoit : le relecteur voit ce qui a été
validé. Module « mode boosté », à l'essai.

Dernière mise à jour : JJ/MM/AAAA.

## Ce que lit le hook

Le hook `.claude/hooks/push_guard.py` ne lit que le tableau des PR, et seulement
ses colonnes « Branche » et « Base », et la ligne de la pause (ci-dessous) ; le
reste du plan est pour les humains. Il
refuse le mode boosté (« plan absent, vide ou illisible ») si l'une de ces règles
n'est pas tenue :

- un seul tableau a les colonnes « Branche » et « Base », avec sa ligne de
  séparation (`|---|`) sous l'en-tête ;
- une ligne par PR, dans l'ordre de la pile ;
- chaque branche commence par `boost/`, en minuscules, chiffres et tirets, et
  n'apparaît qu'une fois ;
- chaque PR part de la précédente (sa base est la branche de la ligne au-dessus) ;
  la première part du haut de la pile (`stack_status.py`).

Les sections « Pratiques à suivre », « Sessions » et « Outils requis » (skill
`travailler-en-mode-booste`, sections 2 et 8) s'écrivent en listes, jamais en
tableau avec les colonnes « Branche » et « Base » : le hook refuserait un plan à
deux tableaux des PR.

Le hook lit aussi, s'il y en a une, la ligne de la pause : « Pause : toutes les
N PR », seule sur sa ligne (puce ou gras admis), N de 1 à 10. Sans cette ligne,
la pause reste à 5 PR. Une valeur hors de ces bornes, une autre formulation ou
deux lignes « Pause : » font refuser le plan : une faute de frappe ne retire
jamais la pause.

Une fois validé, le plan ne change plus : le hook garde son empreinte, et un plan
modifié suspend le mode boosté jusqu'à une nouvelle validation. L'empreinte porte
sur le texte aux fins de ligne LF : le même plan en CRLF (copie de travail sous
Windows) n'est pas une modification. C'est pourquoi la
date de validation n'est pas écrite dans le fichier : elle figure dans la
conversation et dans la description de chaque PR.

## Modèle

```markdown
# Plan du mode boosté : <titre>

Demandé par <prénom> le <date>.

Pause : toutes les <N> PR

## Ce que j'ai compris

- **La tâche** : …
- **Le contexte** : …
- **Les scénarios de vérification** : … (le détail, PR par PR, dans le tableau)

## Les PR

| Ordre | Branche | Base | Ce qu'elle touche | Scénarios de vérification | Revues prévues | bienvenue.md |
|---|---|---|---|---|---|---|
| 1 | `boost/<nom>/<sujet-1>` | `<haut de la pile>` | … (fichiers générés compris <à adapter : fichiers générés du projet>) | … | /simplify : oui ; structurelle : non (critère non rempli) ; sécurité : oui (droits) | oui |
| 2 | `boost/<nom>/<sujet-2>` | `boost/<nom>/<sujet-1>` | … | … | … | non |

## Pratiques à suivre

Fiche du sous-agent de recherche, vérifiée par Claude. Elle désigne les règles
sans les recopier : chaque session lit les skills que sa ligne nomme.

- **PR 1** : skills … ; liste de contrôle : … ; pièges connus : …
- **PR 2** : …

## Outils requis

Vérifiés sur le poste avant la validation, PR par PR, avec la commande lancée et
sa sortie. Un outil absent ou à la mauvaise version se règle avant la validation.

- **PR 1** : <à adapter : outils du projet et commande qui prouve leur version,
  par exemple `docker info`> ; …
- **PR 2** : …

## Sessions

Une session par PR, qui prépare sans envoyer. En même temps seulement sans aucun
fichier commun ; sinon, ou au moindre doute, l'une après l'autre.

- PR 1, puis PR 2 : l'une après l'autre (fichiers communs : …).

## Hors du plan

Ce qui est volontairement laissé de côté, et ce qui arrêtera la chaîne (les
autres problèmes sont tranchés seul : skill `travailler-en-mode-booste`, section 5).
```
