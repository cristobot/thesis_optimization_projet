"""Tests du pipeline expérimental (P5).

Cibles :
- l'en-tête de results/runs.csv est exactement celui du gabarit fourni
  (templates/resultats.csv fourni) ;
- results/run_manifest.csv est rempli (machine, commit, config, timestamp) ;
- échec timeout / invalid / error sont tracés, jamais supprimés ;
- une exécution déjà présente n'est pas refaite (idempotence).
Tant que src.experiment est un stub, tout est sauté.
"""
import unittest


class ExperimentTests(unittest.TestCase):
    def test_runs_header_matches_template(self):
        from src.experiment import run_one
        self.skipTest("TODO P5 : run_one en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
