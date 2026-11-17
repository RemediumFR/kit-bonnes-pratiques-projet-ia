"""Lecture des variables d'environnement : une variable absente refuse le démarrage.

Toute la configuration passe par des variables d'environnement, documentées sans
valeur réelle dans `.env.example` ; jamais de valeur par défaut (CLAUDE.md). Ces
fonctions lèvent `ImproperlyConfigured`, qui arrête Django au démarrage en nommant
la variable fautive, sans jamais afficher sa valeur.

Utilisation dans `config/settings.py`, avec les deux comptes de la base
(docs/architecture.md, « Droits limités du compte de la base ») :

    from django.core.exceptions import ImproperlyConfigured

    from config.env import require_bool_env, require_env, require_list_env

    SECRET_KEY = require_env("APP_SECRET_KEY")
    DEBUG = require_bool_env("APP_DEBUG")
    ALLOWED_HOSTS = require_list_env("APP_ALLOWED_HOSTS")

    database_server = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": require_env("APP_DB_NAME"),
        "HOST": require_env("APP_DB_HOST"),
        "PORT": require_env("APP_DB_PORT"),
    }
    # Nom du compte de l'application, auquel la migration donne ses droits
    # (lu aussi par les outils de test, tests/database_roles.py).
    APP_DATABASE_USER = require_env("APP_DB_APP_USER")
    owner_database_user = require_env("APP_DB_USER")
    if APP_DATABASE_USER == owner_database_user:
        # L'application garderait les droits du propriétaire.
        raise ImproperlyConfigured(
            "APP_DB_APP_USER doit être différent de APP_DB_USER."
        )
    INSTALLED_APPS = [
        ...,
        # Pour la commande `export_openapi` (config/management/commands/) :
        # Django ne cherche les commandes que dans les apps installées.
        "config",
    ]

    DATABASES = {
        # Toutes les requêtes de l'application : droits limités aux lignes.
        "default": {
            **database_server,
            "USER": APP_DATABASE_USER,
            "PASSWORD": require_env("APP_DB_APP_PASSWORD"),
        },
        # Migrations seulement : `python manage.py migrate --database owner`.
        "owner": {
            **database_server,
            "USER": owner_database_user,
            "PASSWORD": require_env("APP_DB_PASSWORD"),
        },
    }

Le préfixe `APP_` est à remplacer par celui de la partie de l'application
(`.env.example`), le même partout : réglages, `.env.example`, docker-compose.yml
et CI.
"""

import os

from django.core.exceptions import ImproperlyConfigured


def require_env(name: str) -> str:
    """Renvoie la variable d'environnement `name`, ou refuse le démarrage."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(
            f"Variable d'environnement manquante ou vide : {name} "
            "(voir .env.example à la racine du dépôt)."
        )
    return value


def require_bool_env(name: str) -> bool:
    """Renvoie la variable `name` lue comme booléen : « true » ou « false »."""
    value = require_env(name).lower()
    if value not in ("true", "false"):
        raise ImproperlyConfigured(
            f"Variable d'environnement {name} : « true » ou « false » attendu."
        )
    return value == "true"


def require_list_env(name: str) -> list[str]:
    """Renvoie la variable `name` découpée aux virgules : au moins un élément."""
    items = [item.strip() for item in require_env(name).split(",") if item.strip()]
    if not items:
        # Par exemple « , » : la variable n'est pas vide, mais la liste l'est.
        raise ImproperlyConfigured(
            f"Variable d'environnement {name} : au moins une valeur attendue."
        )
    return items


def require_positive_int_env(name: str) -> int:
    """Renvoie la variable `name` lue comme nombre entier strictement positif."""
    value = require_env(name)
    if not (value.isascii() and value.isdigit()) or int(value) == 0:
        raise ImproperlyConfigured(
            f"Variable d'environnement {name} : nombre entier positif attendu."
        )
    return int(value)
