"""Tests de la stratégie multiobjectif (P4).

Cibles :
- le score est calculé à partir de critères NORMALISÉS (échelle explicite) ;
- départage lexicographique : ordre figé sans influencer le score de recherche ;
- poids nuls / absents ne font pas planter le score ;
- le vecteur complet des 5 métriques reste visibles dans les résultats.
Tant que src.objective est un stub, tout est sauté.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ObjectiveTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(
            (ROOT / "configs" / "default.json").read_text(encoding="utf-8")
        )

    def test_score_computable(self):
        from src.objective import score
        self.skipTest("TODO P4 : score en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
