# Journal des problèmes

Problèmes techniques dont la cause a demandé un diagnostic poussé, résolus ou non,
pour s'y référer s'ils reviennent. Complète `docs/plan-et-decisions.md`.

À lire quand un problème résiste, avant de le diagnostiquer : il est peut-être déjà
connu. À mettre à jour à la fin d'un diagnostic poussé (critères ci-dessous), même
sans solution.

Dernière mise à jour : JJ/MM/AAAA.

## Quand consigner un problème

Le critère est la complexité du diagnostic, pas la gravité. Consigner un problème
quand au moins une de ces conditions est remplie :

- plusieurs pistes ont dû être essayées ou écartées pour trouver la cause ;
- une première explication s'est révélée fausse ;
- la cause reste inconnue : noter ce qui a été essayé, statut « ouvert ».

Ne pas consigner une erreur dont le message donne directement la cause (faute de
frappe, dépendance manquante…) et qui est corrigée du premier coup.

Ailleurs :

- incident de sécurité (secret exposé, accès suspect, fuite de données) :
  `docs/securite.md` ;
- erreurs de l'application chez les clients : à traiter avec le suivi des erreurs.

## Comment le consigner

Claude Code propose l'entrée à la fin du diagnostic ; elle est relue et validée par
le membre avant d'être ajoutée. Une entrée par problème, la plus récente en premier :

- **titre**, date, **statut** : résolu, contourné (parade sans correction de la
  cause) ou ouvert ;
- **symptôme** : ce qu'on voyait ;
- **contexte** : poste, versions, ce qui avait changé juste avant ;
- **pistes écartées** : chaque essai, avec sa commande ou sa preuve et son résultat ;
- **cause** : en distinguant ce qui est vérifié de ce qui est déduit ;
- **solution ou parade**, et où elle est appliquée (document, commit) ;
- **pour le reconnaître** : le signe qui permet de l'identifier s'il revient ;
- **conversation** : le fichier archivé dans `docs/archives/conversations/`, si le
  membre archive ses conversations (skill `archiver-les-conversations`).

Jamais de secret ni de donnée personnelle. La règle durable qui en découle (une
parade, une limite) va dans le document thématique, qui renvoie à l'entrée ; le
journal garde l'histoire du diagnostic. Si un problème consigné revient, le noter
dans son entrée ; à la deuxième fois, proposer un contrôle automatique qui
l'empêche (`CLAUDE.md`, « Façon de travailler »).

## Entrées

Aucune pour l'instant.
