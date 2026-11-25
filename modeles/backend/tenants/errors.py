"""Erreurs levées quand une règle d'isolation entre locataires serait enfreinte.

Elles signalent toujours un défaut du code, jamais une erreur de saisie : elles
ne sont pas destinées à être affichées à l'utilisateur.
"""


class NoCurrentTenantError(RuntimeError):
    """Une donnée métier est lue ou écrite sans locataire courant.

    Sans locataire courant, l'application refuse plutôt que de renvoyer les
    données de tous les locataires (voir `tenants.context`).
    """


class CrossTenantError(RuntimeError):
    """Une opération mélangerait les données de deux locataires.

    Par exemple : enregistrer une ligne d'un autre locataire que le locataire
    courant, ou relier une ligne à une ligne d'un autre locataire.
    """
