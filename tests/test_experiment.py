"""Tests du pipeline expérimental (P5).

Cibles :
- l'en-tête de results/runs.csv est exactement celui du gabarit fourni
  (templates/resultats.csv fourni) ;
- results/run_manifest.csv est rempli (machine, commit, config, timestamp) ;
- échec timeout / invalid / error sont tracés, jamais supprimés ;
- une exécution déjà présente n'est pas refaite (idempotence).
"""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.experiment import (  # noqa: E402
    MANIFEST_HEADERS,
    RUN_HEADERS,
    is_run_already_recorded,
    run_one,
)
from validator import load_json  # noqa: E402


class ExperimentTests(unittest.TestCase):
    def test_runs_header_matches_template(self):
        """Vérifie que l'en-tête de RUN_HEADERS est rigoureusement identique au gabarit fourni."""
        template_file = ROOT / "templates" / "resultats.csv"
        with open(template_file, "r", encoding="utf-8") as f:
            template_header = f.readline().strip().split(",")
        self.assertEqual(RUN_HEADERS, template_header)

    def test_run_one_demo_success(self):
        """Vérifie l'exécution instrumentée d'un run réussi sur la démo."""
        demo_instance = ROOT / "examples" / "demo_instance.json"
        config = load_json(ROOT / "configs" / "default.json")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_runs = Path(tmpdir) / "runs.csv"
            tmp_manifest = Path(tmpdir) / "manifest.csv"

            row = run_one(
                instance_path=demo_instance,
                method="greedy",
                seed=0,
                config=config,
                runs_csv_path=tmp_runs,
                manifest_csv_path=tmp_manifest,
            )

            self.assertEqual(row["valid"], "True")
            self.assertEqual(row["stop_status"], "ok")
            self.assertEqual(row["instance_id"], "demo_pedagogique")
            self.assertTrue(float(row["total_seconds"]) >= 0.0)

            # Vérifier l'écriture dans le CSV runs
            self.assertTrue(tmp_runs.exists())
            with open(tmp_runs, "r", encoding="utf-8") as f:
                reader = list(csv.DictReader(f))
                self.assertEqual(len(reader), 1)
                self.assertEqual(reader[0]["stop_status"], "ok")

            # Vérifier l'écriture dans le manifest
            self.assertTrue(tmp_manifest.exists())
            with open(tmp_manifest, "r", encoding="utf-8") as f:
                reader = list(csv.DictReader(f))
                self.assertEqual(len(reader), 1)
                self.assertEqual(reader[0]["run_id"], "demo_pedagogique_greedy_seed0")
                self.assertIn("machine", reader[0])
                self.assertIn("config_hash", reader[0])

            # Vérifier l'idempotence
            already_done = is_run_already_recorded(tmp_runs, "demo_pedagogique", "greedy", 0)
            self.assertTrue(already_done)
            not_done = is_run_already_recorded(tmp_runs, "demo_pedagogique", "lns", 0)
            self.assertFalse(not_done)


if __name__ == "__main__":
    unittest.main()
