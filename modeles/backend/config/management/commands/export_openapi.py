"""Écrit le schéma OpenAPI de l'API dans un fichier (pont backend et interface).

Le schéma n'est jamais servi par l'application : l'interface en tire ses types
TypeScript et ses schémas de vérification à partir de ce fichier
(frontend/openapi-ts.config.ts, `npm run api:generate`). Il décrit seulement les
adresses et leurs formats, sans aucune donnée ; la commande ne lit pas la base.
La CI vérifie que le fichier committé est à jour (ci-backend.yml), et que les
types générés le sont aussi (ci-frontend.yml).

    python manage.py export_openapi --output ../frontend/openapi.json

Django ne trouve cette commande que si `config` figure dans `INSTALLED_APPS`
(exemple de réglages : config/env.py).

<à adapter : module qui déclare l'API Django Ninja (ici `config.api`, objet `api`).
Si le schéma produit par Django Ninja s'écarte du comportement réel de l'API
(champ déclaré « peut valoir null » que l'API refuse, codes d'erreur communs non
déclarés), le corriger à un seul endroit avant de l'écrire, et le vérifier par
des tests qui comparent le schéma à de vrais appels.>
"""

import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from config.api import api


class Command(BaseCommand):
    help = "Écrit le schéma OpenAPI de l'API dans un fichier (JSON)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--output",
            type=Path,
            required=True,
            help="Fichier à écrire (remplacé s'il existe).",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        output: Path = options["output"]
        schema = api.get_openapi_schema()
        # Clés triées et fin de ligne : le même schéma donne toujours le même
        # fichier, donc une différence visible seulement quand l'API change.
        text = json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True)
        output.write_text(text + "\n", encoding="utf-8", newline="\n")
        operations = sum(len(methods) for methods in schema["paths"].values())
        self.stdout.write(
            f"Schéma OpenAPI écrit dans {output} ({operations} adresses)."
        )
