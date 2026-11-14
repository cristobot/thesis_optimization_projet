#!/usr/bin/env python3
"""Revalider tous les JSON de results/solutions/ (P5 + P2).

    python scripts/validate_all.py

Pour chaque solution :
1. exécuter validator.validate_solution(instance, solution) — oracle ;
2. comparer aux 5 métriques de src.metrics (doivent être IDENTIQUES) ;
3. rapporter toute divergence dans results/validations/divergences.csv.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.io import load_instance, load_solution  # noqa: E402
from src.metrics import compute_metrics  # noqa: E402
from validator import validate_solution  # noqa: E402

METRIC_KEYS = (
    "teacher_presence_days",
    "teacher_idle_slots",
    "teacher_load_range",
    "supervisor_group_breaks",
    "distinct_jury_pairs",
)


def find_instance_file(instance_id: str) -> Path | None:
    # 1. Dans data/
    candidates = [
        REPO_ROOT / "data" / f"{instance_id}.json",
        REPO_ROOT / "examples" / f"{instance_id}.json",
    ]
    for c in candidates:
        if c.exists():
            return c

    # 2. Chercher dans data/manifest.json
    manifest_path = REPO_ROOT / "data" / "manifest.json"
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)
            for entry in m.get("instances", []):
                if entry.get("instance_id") == instance_id:
                    fname = entry.get("filename") or f"{instance_id}.json"
                    target = REPO_ROOT / "data" / fname
                    if target.exists():
                        return target

    # 3. Cas particulier de la démo
    if instance_id == "demo_pedagogique":
        demo = REPO_ROOT / "examples" / "demo_instance.json"
        if demo.exists():
            return demo

    # 4. Recherche par parcours
    for p in (REPO_ROOT / "data").glob("*.json"):
        if p.stem == instance_id:
            return p
    return None


def main() -> int:
    solutions_dir = REPO_ROOT / "results" / "solutions"
    divergences_csv = REPO_ROOT / "results" / "validations" / "divergences.csv"
    divergences_csv.parent.mkdir(parents=True, exist_ok=True)

    solution_files = sorted(solutions_dir.rglob("*.json"))
    print(f"=== Revalidation de toutes les solutions ({len(solution_files)} trouvées) ===")

    divergences = []
    total_checked = 0
    valid_count = 0

    for s_file in solution_files:
        total_checked += 1
        rel_s_file = s_file.relative_to(REPO_ROOT)
        try:
            sol = load_solution(s_file)
        except Exception as e:
            divergences.append({
                "solution_file": str(rel_s_file),
                "instance_id": "unknown",
                "valid": "False",
                "status": "LOAD_ERROR",
                "detail": f"Erreur lecture JSON: {e}",
            })
            continue

        iid = sol.get("instance_id")
        inst_file = find_instance_file(iid)
        if not inst_file:
            divergences.append({
                "solution_file": str(rel_s_file),
                "instance_id": iid or "null",
                "valid": "False",
                "status": "INSTANCE_NOT_FOUND",
                "detail": f"Instance '{iid}' introuvable dans data/ ou examples/",
            })
            continue

        instance = load_instance(inst_file)
        oracle_report = validate_solution(instance, sol)

        if not oracle_report["valid"]:
            divergences.append({
                "solution_file": str(rel_s_file),
                "instance_id": iid,
                "valid": "False",
                "status": "ORACLE_INVALID",
                "detail": "; ".join(oracle_report.get("errors", [])[:3]),
            })
            continue

        valid_count += 1
        oracle_m = oracle_report["metrics"]

        # Calcul interne pour comparaison
        try:
            internal_m = compute_metrics(instance, sol["sessions"])
            diffs = []
            for k in METRIC_KEYS:
                if oracle_m.get(k) != internal_m.get(k):
                    diffs.append(f"{k}: oracle={oracle_m.get(k)} vs internal={internal_m.get(k)}")
            if diffs:
                divergences.append({
                    "solution_file": str(rel_s_file),
                    "instance_id": iid,
                    "valid": "True",
                    "status": "METRICS_DIVERGENCE",
                    "detail": " | ".join(diffs),
                })
        except Exception as e:
            divergences.append({
                "solution_file": str(rel_s_file),
                "instance_id": iid,
                "valid": "True",
                "status": "INTERNAL_METRICS_ERROR",
                "detail": f"Exception lors de compute_metrics: {e}",
            })

    # Écriture de divergences.csv
    headers = ["solution_file", "instance_id", "valid", "status", "detail"]
    with open(divergences_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for d in divergences:
            writer.writerow(d)

    print(f"Total vérifié : {total_checked}")
    print(f"Valides par l'oracle : {valid_count} / {total_checked}")
    print(f"Anomalies / divergences détectées : {len(divergences)}")
    if divergences:
        print(f"Détails consignés dans : {divergences_csv.relative_to(REPO_ROOT)}")
        for d in divergences[:5]:
            print(f"  - [{d['status']}] {d['solution_file']} : {d['detail']}")
        return 1
    else:
        print("Toutes les solutions vérifiées sont valides et 100% concordantes avec l'oracle.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
