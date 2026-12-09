---
name: ecrire-des-tests
description: "À suivre quand on écrit ou modifie un test pytest (backend, scripts des skills, hooks). Tester le comportement, parcourir les cas limites, prouver l'isolation des données, ne jamais affaiblir un test."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Écrire des tests

## Principes

- **Tester ce que fait le code, pas comment il le fait.** Deux questions : si le
  résultat devenait faux, le test échouerait-il ? Si l'on réorganisait l'intérieur
  sans changer le résultat, passerait-il encore ? Il faut « oui » aux deux.
- **Tests sur PostgreSQL**, comme en production, jamais sur une base simplifiée.
- **Droits de l'application** : les tests agissent avec les droits du compte de
  l'application, pas ceux du propriétaire de la base. Sinon, un droit manquant ou
  une règle de Row-Level Security passerait inaperçu. Chaque connexion des tests
  prend le rôle du compte de l'application (`tests/database_roles.py`, branché par
  `tests/conftest.py`). Pour vérifier l'état de toute la base (« aucune ligne
  créée »), `owner_view`, jamais pour préparer les données.
- **Emplacement** : les tests d'un module vont dans `backend/tests/<module>/`, jamais
  dans l'app elle-même : pytest ne cherche que dans `tests/`, et un test rangé
  ailleurs serait ignoré sans aucun message. Les outils communs (le jeu de données
  fictif, les réglages de test) vivent dans `tests/` : le jeu de données dans
  `tests/fake_tenant.py` (types à importer), ses fixtures et les réglages de test
  dans `tests/conftest.py`, que pytest charge seul et qu'on n'importe jamais.
- **Simuler seulement l'extérieur** : les services tiers du projet (valeur du dépôt
  « services-tiers », dans `DEPOT.md` : par exemple signature électronique,
  messagerie, modèle d'IA). Le reste tourne pour de
  vrai. Mieux vaut aucun test qu'un test qui imite tout. Pour vérifier le
  comportement du code quand quelque chose échoue, provoquer une vraie panne de la
  base (rubrique suivante) plutôt que remplacer une fonction du projet par une
  fausse : un tel test vérifie comment le code est construit, pas ce qu'il fait, et
  peut passer alors que le vrai comportement est faux.
- **Données fictives** générées avec Faker, dans la langue du pays. Jamais de donnée
  réelle. Un test vérifie que la langue réglée est bien celle utilisée.
- **Recherche ou filtre sur des données Faker** : ne comparer que les fiches créées
  par le test, et fixer leurs champs cherchés (l'email compris, car la recherche
  porte aussi sur lui). Une fiche du
  jeu de données fictif peut porter le nom cherché, un email tiré au hasard
  contenir un prénom. Les données Faker sont les mêmes sur le poste et en CI
  (fixture `same_fake_data_everywhere`, `tests/conftest.py`) : dans le projet
  d'origine, un test de recherche passait sur le poste et échouait en CI, parce
  que Faker tire les dates autrement sous Windows.
- **Tests indépendants** : aucun ne dépend de l'ordre ou du résultat d'un autre.
- **Jamais de date ni d'heure calculée dans un paramètre de `parametrize` ou au
  niveau du module** : la calculer dans le test. Ces valeurs sont calculées au
  rassemblement des tests ; dans le projet d'origine, trois tests de dates
  échouaient quand la suite passait minuit, « demain » étant devenu « aujourd'hui ».
- **Ne jamais tricher** : un test qui échoue n'est ni supprimé, ni affaibli, ni
  désactivé. On corrige le code. Si c'est le test qui est faux, l'expliquer dans la PR.
- Ne pas figer le libellé exact d'un message d'erreur, sauf s'il fait partie de
  l'exigence (par exemple le message unique de connexion).

## Provoquer une panne

Pour prouver qu'une action échoue proprement (rien d'écrit à moitié, aucune action
sans sa trace au journal…), un test peut provoquer une vraie panne de la base. Les
tests disposent du compte propriétaire, souvent super-administrateur sur les postes
et en CI : sans cadre, un test pourrait toucher toute la base de développement, ou
faire des changements qui ne s'annulent pas. D'où cinq règles :

1. **Seulement dans un test ordinaire**, dans la transaction que PostgreSQL annule à
   la fin du test. Jamais dans un test `transaction=True`, qui enregistre réellement
   ses changements, ni dans un autre fil d'exécution, qui a sa propre connexion.
   (Avec les outils du kit, un test `transaction=True` échoue d'ailleurs : à la
   fin, Django vide les tables avec le compte de l'application, qui n'en a pas le
   droit.)
2. **Liste fermée de pannes**, toutes annulées avec la transaction : retirer un droit
   au compte de l'application sur une table ; imposer un délai maximal à une
   requête ; bloquer une ligne depuis une seconde connexion. Tout le reste est
   interdit : comptes de la base (mot de passe, droits du compte, création,
   suppression), bases, réglages du serveur (`ALTER SYSTEM`), conteneurs, fichiers.
3. **Un seul outil** : `tests/database_faults.py`. Il refuse d'agir hors de la base
   de test ou hors de la transaction d'un test. Une panne de la liste qui n'y est pas
   encore s'y ajoute, avec son test, le jour où un test en a besoin ; jamais de
   panne écrite directement dans un test.
4. **Le code de l'application n'importe jamais rien de `tests/`** : vérifié par ruff
   (règle TID251, `ruff.toml`).
5. **Les grosses pannes** (base arrêtée, réseau coupé, charge) relèvent du « MVP
   stress-testé », sur un environnement jetable, jamais sur la base de
   développement (`docs/listes-de-controle.md`).

Simuler une fonction du projet reste exclu. Si un cas ne peut être couvert ni par
une vraie panne ni par un service extérieur simulé, en décider au cas par cas avec
l'équipe.

## Isolation : obligatoire pour tout endpoint

Utiliser l'outil de test commun, qui crée un jeu de données fictif complet en une
ligne (`make_tenant()` : un locataire avec un utilisateur de chaque rôle et leurs
données), et vérifier :

- un utilisateur du locataire A ne lit ni ne modifie une donnée du locataire B ;
- chaque règle de visibilité entre rôles (valeur du dépôt
  « regles-de-visibilite », dans `DEPOT.md` : par exemple « un utilisateur ne
  lit ni ne modifie ce qui est confié à un autre » ; « un administrateur
  voit tout son locataire ») ;
- une donnée hors de portée renvoie 404, jamais 403.

Avec le module « plusieurs entreprises clientes », les barrières elles-mêmes (accès
filtré, écritures vérifiées, Row-Level Security, service de visibilité) ont leurs
tests dans `tests/tenants/` ; un test d'endpoint vérifie seulement que l'endpoint
s'appuie sur elles. Un test qui ouvre un locataire (`tenant_context`) a accès à la
base : le marquer `django_db`.

## Cas limites à parcourir

Pour chaque fonctionnalité, se demander lesquels s'appliquent :

- champ vide ou absent ;
- saisie invalide (format, type) ;
- valeurs extrêmes : montant à 0, négatif, très grand ;
- arrondis au centime (montants en `Decimal`) ;
- dates : passé ou futur interdit, changement d'heure, fuseau horaire ;
- deux personnes qui modifient la même fiche (champ `version`) ;
- gros volumes (des milliers de lignes) ;
- caractères spéciaux : accents, apostrophes (« D'Arcy »), tirets, espaces.

## Prouver que les tests détectent une erreur

À l'essai : pratique propre au kit, absente du projet d'origine ; l'équipe la
garde, la corrige ou la retire après ses premiers usages
(`docs/questions-ouvertes.md`).

Pour une règle importante (contrôle de version, liste des champs acceptés, portée) :
casser volontairement le code, un point à la fois, constater les tests en échec,
puis restaurer. Noter le résultat dans la PR.

## Couverture

La couverture (part du code exécutée par les tests) est mesurée et affichée dans la
CI. Elle sert d'indicateur : ne pas écrire de test inutile pour la faire monter.

## Rapport

Indiquer la commande lancée et un extrait du résultat. Pour un test de bug : le
résultat avant correction (échec) et après (succès).

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : tester le comportement, pas
  l'implémentation.
- everything-claude-code d'affaan-m (licence MIT) : les familles de cas limites.
