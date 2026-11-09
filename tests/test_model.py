"""Tests de src.model — la vue indexée de l'instance (P2).

Cibles vérifiées une fois build_model implémenté :
- indexes par identifiant et ensembles dérivés corrects ;
- periods predefence/final intactes ;
- admissibilité à la finale correctement exposée.
Chaque test est sauté tant que le module est un stub (suite verte + S).
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = json.loads((ROOT / "examples" / "demo_instance.json").read_text(encoding="utf-8"))


class ModelTests(unittest.TestCase):
    def test_build_model_indexes(self):
        from src.model import build_model  # noqa: PLC0415
        model = build_model(DEMO)
        self.skipTest("TODO P2 : build_model en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
