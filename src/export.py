"""Export d'une solution conforme au schéma v4 (P1).

Garanties attendues avant d'ajouter un fichier à results/solutions/ :
- aucune clé inconnue (le validateur refuse les champs supplémentaires) ;
- entiers JSON stricts (jamais 1.0 ni 1e0) ;
- room_id = null en pré-soutenance, identifiant de salle existant en finale ;
- instance_id exactement égal à celui de l'instance.

À BOOSTSTRAP : le contrôle complet passe par validator.validate_solution.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validator import validate_solution  # noqa: E402
from src.io import load_instance, save_json  # noqa: E402


def export_solution(solution: dict, path: str | Path, instance_path: str | Path) -> None:
    """Écrire une solution sur disque, uniquement si elle est valide selon le validateur.

    Contract : si validate_solution renvoie valid=False, aucune écriture n'a lieu
    (on refuse d'« exporter un planning invalide »).
    """
    instance = load_instance(instance_path)
    report = validate_solution(instance, solution)
    if not report["valid"]:
        raise ValueError(
            "Export refusé : la solution est invalide. Erreurs du validateur :\n  - "
            + "\n  - ".join(report["errors"][:10])
        )
    save_json(solution, path)
