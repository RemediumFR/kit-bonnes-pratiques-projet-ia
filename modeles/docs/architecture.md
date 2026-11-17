# Architecture

Architecture, stack, principes de données et décisions de mise en œuvre. Complète
`docs/plan-et-decisions.md` ; les règles de code sont dans `CLAUDE.md`.

À lire avant de toucher à la structure ou aux données. À mettre à jour à chaque
décision de structure, de stack, de données ou de mise en œuvre, au format ci-dessous
(contexte, décision, conséquences, date).

Dernière mise à jour : JJ/MM/AAAA.

## Vue d'ensemble

<à adapter : les parties de l'application, ce que chacune détient, comment elles
communiquent (par API uniquement), où elles sont installées.>

## Rester réversible vers un SaaS

Un passage ultérieur au SaaS (tout hébergé chez nous) doit rester possible sans
réécriture. Règles appliquées dès le départ :

1. Tout tourne en conteneurs Docker.
2. Toute la configuration passe par variables d'environnement, préfixées par partie
   de l'application ; chaque conteneur ne reçoit que les siennes.
3. Chaque table métier porte un identifiant de locataire (`tenant_id`), même si une
   installation n'en sert qu'un. <à adapter : à retirer si le projet n'a jamais
   qu'un locataire.>
4. Les parties ne communiquent que par API ; réseaux Docker séparés entre parties
   qui ne doivent pas se joindre.
5. Un export complet des données d'un client est disponible.

## Stack technique (inscrite dans `CLAUDE.md`)

| Couche | Choix |
|---|---|
| Backend | Python 3.12, Django (version LTS) + Django Ninja |
| Dépendances Python | uv, versions figées dans `uv.lock` |
| Base de données | PostgreSQL 17 ; Row-Level Security si plusieurs locataires |
| Frontend | React + TypeScript + Tailwind (Vite) |
| Tâches de fond | File de tâches sur PostgreSQL (Procrastinate) |
| Supervision | Sentry, ou équivalent auto-hébergé |

## Décisions de mise en œuvre

Une rubrique par sujet (par exemple « Isolation des données », « Connexion et
sessions », « Droits limités du compte de la base », « Journal d'audit »), avec la
date et la PR d'origine, puis un tableau :

| Décision | Contexte | Conséquences |
|---|---|---|
| <à adapter : la décision, en gras> | <pourquoi il fallait décider, options écartées> | <ce que cela implique, où c'est appliqué, ce qui reste à faire> |

## Principes de données

- Transactions : toute écriture en plusieurs étapes dans `transaction.atomic()`.
- Verrouillage optimiste (champ `version`) sur les fiches modifiables à plusieurs.
- Journal d'audit de toute consultation ou modification d'une donnée sensible : on
  ne fait qu'y ajouter des lignes, dans la même transaction que l'action, sans
  donnée personnelle.
- Identifiants aléatoires (UUID) plutôt que des numéros qui se suivent.
- Deux comptes de base : le propriétaire, pour les migrations ; l'application, aux
  droits limités aux lignes.
- Sauvegardes : <à adapter : fréquence, conservation, site distinct, test de
  restauration régulier.>
