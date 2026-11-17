"""Rend le script du skill importable par les tests (il n'est pas un paquet)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
