"""Lecture / écriture JSON pour instances et solutions (P1).

Utilise `validator.load_json` afin de garantir :
- le rejet des clés JSON dupliquées ;
- le rejet des nombres non finis (NaN, Infinity) ;
- le chargement fidèle des entiers JSON stricts.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Racine du dépôt = parent de src/ ; nécessaire pour importer validator.py.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validator import load_json  # noqa: E402


def load_instance(path: str | Path) -> dict:
    """Charger une instance (data/*.json) via le parseur strict du validateur.

    >>> load_instance("examples/demo_instance.json")["instance_id"]
    'demo_pedagogique'
    """
    return load_json(path)


def load_solution(path: str | Path) -> dict:
    """Charger un fichier de solution (results/solutions/...)."""
    return load_json(path)


def as_int_list(values) -> list[int]:
    """Normaliser une collection en liste d'entiers Python stricte.

    Lève ValueError si un élément est un booléen ou un décimal —
    le schéma v4 interdit ces lexèmes.
    """
    result = []
    for value in values:
        if type(value) is not int:
            raise ValueError(
                f"attendu un entier JSON strict, obtenu {value!r} ({type(value).__name__})"
            )
        result.append(value)
    return result


def save_json(data, path: str | Path) -> None:
    """Écrire un dictionnaire JSON (UTF-8, sans liste de clés dupliquées).

    Les entiers Python restent des entiers JSON, donc conformes au contrat v4.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
