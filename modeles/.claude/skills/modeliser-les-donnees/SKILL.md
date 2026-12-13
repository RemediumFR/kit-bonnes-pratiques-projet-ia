---
name: modeliser-les-donnees
description: "À suivre quand on crée ou modifie une table, un modèle Django ou une migration. Multi-locataire, montants, dates, index, requêtes, migrations réversibles et droits limités."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Modéliser les données

Parcourir chaque point, l'annoncer dans le plan, puis le reprendre dans la rubrique
« Choix » de la PR. Un point sans objet est noté comme tel, avec sa raison.

## Isolation et traçabilité

- (Plusieurs locataires) Le modèle hérite du modèle de base multi-locataire
  (`TenantScopedModel`, `tenants/models.py`) et porte un `tenant_id`.
- Les requêtes passent par le manager filtré par locataire ; jamais de
  `.objects.all()` non filtré.
- La politique de Row-Level Security PostgreSQL couvre la nouvelle table :
  `tenant_row_security("<app>_<table>")` dans la migration qui la crée
  (`tenants/row_security.py`) ; sinon `tests/tenants/test_row_level_security.py`
  échoue.
- Fiche modifiable par plusieurs utilisateurs : champ `version` (verrouillage
  optimiste).
- Consultation et modification d'une donnée sensible (`CLAUDE.md`) : inscrites au
  journal d'audit.

## Types

- Montants : `DecimalField`, jamais `FloatField`.
- Dates et heures : avec fuseau horaire (`USE_TZ` actif, `DateTimeField`).
- Aucune donnée personnelle dans les noms de tables, de champs ou d'index, ni dans
  les valeurs par défaut.

## Performance

- Index sur `tenant_id` et sur les colonnes souvent filtrées ou jointes.
- Pas de requête par ligne affichée (problème « N+1 ») : `select_related` et
  `prefetch_related` ; vérifier le nombre de requêtes dans un test si la page liste
  des éléments.
- Durée maximale par requête (`statement_timeout`) respectée : pas de requête qui
  parcourt toute une table sans nécessité.

## Migrations

- Chaque migration est réversible : vérifier qu'elle se défait
  (`migrate <app> <migration précédente>`). Une migration de données a son code
  de retour arrière.
- `makemigrations --check` passe : aucune migration oubliée.
- Écritures en plusieurs étapes dans `transaction.atomic()`.

## Droits et extérieur

- Le compte de l'application n'a que les droits nécessaires : jamais de droits
  d'administration de la base.
- Toute opération vers l'extérieur (email, signature électronique, autre service) peut être
  relancée sans effet en double : identifiant unique de demande, état enregistré
  avant l'envoi.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- everything-claude-code d'affaan-m (licence MIT) : listes de contrôle Django et PostgreSQL.
- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : opérations relançables sans doublon.
- Carrousel de JPLoft (@jploftofficial, 30/09/2026) sur le passage d'un prototype en
  production.
