"""Row-Level Security : la seconde barrière de l'isolation entre locataires.

La première barrière est dans le code (manager filtré, écritures vérifiées :
tenants/models.py). La seconde est dans PostgreSQL : sur chaque table de
données métier, une règle (« policy ») ne laisse lire, modifier, supprimer ou
écrire que les lignes du locataire courant, transmis par le code dans le
réglage `TENANT_SETTING` défini ici (envoyé par tenants/context.py). Sans
locataire courant, aucune ligne.

La règle s'applique au compte de l'application, pas au compte propriétaire
des tables, qui lance les migrations (docs/architecture.md, « Droits limités
du compte de la base »). Pas de `FORCE ROW LEVEL SECURITY` : le propriétaire
n'y est pas soumis.

Toute nouvelle table de données métier reçoit sa règle dans la migration qui
la crée :

    operations = [
        migrations.CreateModel(...),
        tenant_row_security("monapp_matable"),
    ]

Un test vérifie que chaque table de données métier a la sienne
(tests/tenants/test_row_level_security.py).

Les migrations déjà appliquées gardent le SQL produit au moment où elles ont
tourné : ne jamais changer le sens de cette fonction, ni le nom du réglage
ci-dessous. Une règle différente demande une nouvelle fonction et une nouvelle
migration.
"""

import re

from django.db import migrations

# Réglage de connexion PostgreSQL qui porte le locataire courant, lu par les
# règles. Son nom est écrit dans les règles des bases existantes : le renommer
# laisserait ces bases sans aucune ligne visible. Un nom à point : PostgreSQL
# l'accepte sans déclaration préalable. Le préfixe est libre : le choisir une
# fois pour toutes au démarrage du projet.
TENANT_SETTING = "app.current_tenant_id"

# Nom de la règle, le même sur chaque table (le test la cherche par ce nom).
POLICY_NAME = "tenant_isolation"

# Noms de table et de colonne écrits dans le code (jamais une saisie), vérifiés
# quand même : ils sont insérés tels quels dans l'ordre SQL.
_IDENTIFIER = re.compile(r"[a-z_][a-z0-9_]*")

# Locataire courant tel que la base le lit : vide (aucun locataire) devient
# NULL, et une ligne n'est jamais égale à NULL : sans locataire, aucune ligne.
_CURRENT_TENANT = f"NULLIF(current_setting('{TENANT_SETTING}', true), '')::uuid"


def tenant_row_security(
    table: str, tenant_column: str = "tenant_id"
) -> migrations.RunSQL:
    """Opération de migration : active la Row-Level Security sur `table`.

    `tenant_column` : la colonne qui désigne le locataire de la ligne (`id`
    pour la table des locataires elle-même). Une seule règle couvre lecture,
    modification, suppression (USING) et écriture (WITH CHECK : une ligne
    écrite ou modifiée doit rester dans le locataire courant).
    """
    for name in (table, tenant_column):
        if not _IDENTIFIER.fullmatch(name):
            raise ValueError(f"Nom de table ou de colonne inattendu : {name!r}")
    condition = f"{tenant_column} = {_CURRENT_TENANT}"
    return migrations.RunSQL(
        sql=[
            f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY",
            (
                f"CREATE POLICY {POLICY_NAME} ON {table} "
                f"USING ({condition}) WITH CHECK ({condition})"
            ),
        ],
        reverse_sql=[
            f"DROP POLICY {POLICY_NAME} ON {table}",
            f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY",
        ],
    )
