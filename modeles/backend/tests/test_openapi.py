"""Schéma OpenAPI écrit pour l'interface (pont backend et interface).

Le schéma sert à l'interface, qui en tire ses types : il doit dire exactement ce
que fait l'API. Ce test vérifie que la commande écrit le schéma de l'API tel
quel ; la CI vérifie que frontend/openapi.json est à jour (ci-backend.yml).

<à adapter : ajouter les tests qui comparent le schéma aux modèles et à de vrais
appels, si le schéma est corrigé avant d'être écrit (voir
config/management/commands/export_openapi.py).>
"""

import functools
import json
from pathlib import Path
from typing import Any

from django.core.management import call_command

from config.api import api


@functools.cache
def _schema_text() -> str:
    """Le schéma, produit une seule fois pour ces tests : dans le projet
    d'origine, chaque production prenait environ 0,2 s, et les tests en
    demandaient des dizaines."""
    return json.dumps(api.get_openapi_schema())


def schema() -> dict[str, Any]:
    """Le schéma tel que l'écrit la commande `export_openapi` (codes en texte).
    Une copie neuve à chaque appel : un test qui la modifie ne gêne pas les
    autres."""
    result: dict[str, Any] = json.loads(_schema_text())
    return result


def test_export_openapi_writes_the_exact_schema(tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"

    call_command("export_openapi", output=output)

    written = json.loads(output.read_text(encoding="utf-8"))
    assert written == schema()
    assert written["paths"], "Le schéma ne décrit aucune adresse."
