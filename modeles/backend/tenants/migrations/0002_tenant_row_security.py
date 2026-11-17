"""Row-Level Security sur la table des locataires (tenants/row_security.py).

Un locataire ne voit que sa propre ligne. Créer un locataire demande donc
d'ouvrir ce locataire d'abord (tenants/services/tenants.py, `new_tenant`).

Si cette app est la première du projet à créer des tables, la migration des
droits du compte de l'application (database/migrations/app_account_privileges.py)
se place entre 0001 et celle-ci.
"""

from django.db import migrations

from tenants.row_security import tenant_row_security


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0001_initial"),
    ]

    operations = [
        tenant_row_security("tenants_tenant", tenant_column="id"),
    ]
