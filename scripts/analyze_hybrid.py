#!/usr/bin/env python3
"""Analyser les campagnes exploratoires LNS+CP-SAT."""
from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.objective import score  # noqa: E402
from validator import load_json  # noqa: E402

METRICS = (
    "teacher_presence_days",
    "teacher_idle_slots",
    "teacher_load_range",
    "supervisor_group_breaks",
    "distinct_jury_pairs",
)


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def median_or_none(values):
    usable = [float(value) for value in values if value not in ("", None)]
    return statistics.median(usable) if usable else None


def fmt(value):
    if value is None:
        return "n/a"
    return f"{value:.3f}"


def pct(value, baseline):
    if value is None or baseline in (None, 0):
        return "n/a"
    return f"{(value - baseline) / baseline * 100:+.1f} %"


def size_of(instance_id: str) -> str:
    return instance_id.split("_", 1)[0]


def main(argv=None) -> int:
    final_config = load_json(REPO_ROOT / "configs" / "final.json")
    lines = [
        "# Analyse LNS + CP-SAT",
        "",
        "Campagnes exploratoires séparées de `campaign-v1`.",
        "La configuration `lns_cpsat` active un opérateur de réparation CP-SAT",
        "dans la LNS/recuit ; l'acceptation et les métriques officielles restent inchangées.",
        "Les références `lns` des phases screen et validate sont réutilisées de",
        "`results/sensitivity/{screen,validate}/weights_baseline_runs.csv` (même configuration et même machine).",
        "Le score officiel est une pénalité normalisée : plus il est bas, meilleur est le résultat.",
        "",
    ]

    any_data = False
    for phase in ("gono", "screen", "validate"):
        phase_dir = REPO_ROOT / "results" / "hybrid" / phase
        baseline = load_csv(phase_dir / "lns_runs.csv")
        hybrid = load_csv(phase_dir / "lns_cpsat_runs.csv")
        if not baseline and not hybrid:
            continue
        any_data = True

        greedy_rows = load_csv(REPO_ROOT / "results" / "runs.csv")
        references = {
            row["instance_id"]: {metric: float(row[metric]) for metric in METRICS}
            for row in greedy_rows
            if row.get("method") == "greedy" and row.get("valid") == "True"
        }

        for rows in (baseline, hybrid):
            for row in rows:
                if row.get("valid") != "True":
                    continue
                ref = references.get(row["instance_id"])
                if ref is None:
                    continue
                values = {metric: float(row[metric]) for metric in METRICS}
                row["_score"] = score(values, final_config, reference=ref)

        base_index = {
            (row["instance_id"], row["seed"]): row
            for row in baseline if row.get("valid") == "True" and "_score" in row
        }

        lines.extend([f"## Phase {phase}", ""])
        for label, rows in (("lns", baseline), ("lns_cpsat", hybrid)):
            valid = [row for row in rows if row.get("valid") == "True"]
            lines.append(f"- `{label}` : {len(valid)}/{len(rows)} valides")
            base_scores = [
                row["_score"] for row in valid
                if (row["instance_id"], row["seed"]) in base_index
            ]
            hybrid_scores = [
                row["_score"] for row in valid if "_score" in row
            ]
            if base_scores:
                reference = median_or_none(base_scores)
                lines.append(f"- `{label}` : score officiel médian {fmt(reference)}")
            paired = []
            for row in valid:
                key = (row["instance_id"], row["seed"])
                if "_score" in row and key in base_index:
                    paired.append(row["_score"] - base_index[key]["_score"])
            if paired:
                lines.append(
                    f"- delta apparié du score officiel : {fmt(median_or_none(paired))}"
                )
        lines.append("")

        lines.extend([
            "| Méthode | " + " | ".join(METRICS) + " |",
            "| --- | " + " | ".join(["---:"] * len(METRICS)) + " |",
        ])
        for label, rows in (("lns", baseline), ("lns_cpsat", hybrid)):
            valid = [row for row in rows if row.get("valid") == "True"]
            cells = [fmt(median_or_none([row[m] for row in valid])) for m in METRICS]
            lines.append(f"| `{label}` | " + " | ".join(cells) + " |")
        lines.append("")

        lines.extend([
            "Deltas appariés médians par taille (variation relative entre parenthèses) :",
            "",
            "| Taille | n | score | " + " | ".join(METRICS) + " |",
            "| --- | ---: | ---: | " + " | ".join(["---:"] * len(METRICS)) + " |",
        ])
        for size in ("small", "medium", "large"):
            pairs = []
            for row in hybrid:
                if row.get("valid") != "True" or "_score" not in row:
                    continue
                if size_of(row["instance_id"]) != size:
                    continue
                base_row = base_index.get((row["instance_id"], row["seed"]))
                if base_row is not None:
                    pairs.append((row, base_row))
            if not pairs:
                continue
            score_delta = median_or_none([
                h["_score"] - b["_score"] for h, b in pairs
            ])
            cells = [fmt(score_delta)]
            for metric in METRICS:
                delta = median_or_none([
                    float(h[metric]) - float(b[metric]) for h, b in pairs
                ])
                base_median = median_or_none([b[metric] for _, b in pairs])
                implied = None if base_median is None or delta is None else base_median + delta
                cells.append(f"{fmt(delta)} ({pct(implied, base_median)})")
            lines.append(f"| {size} | {len(pairs)} | " + " | ".join(cells) + " |")
        lines.append("")

        stats_dir = phase_dir / "stats" / "lns_cpsat"
        stat_files = sorted(stats_dir.glob("*.stats.json")) if stats_dir.exists() else []
        if stat_files:
            calls = []
            successes = []
            optimal = []
            for path in stat_files:
                data = json.loads(path.read_text(encoding="utf-8"))
                calls.append(data.get("cpsat_calls", 0))
                successes.append(data.get("cpsat_successes", 0))
                optimal.append(data.get("cpsat_optimal", 0))
            total_calls = sum(calls)
            total_success = sum(successes)
            total_optimal = sum(optimal)
            success_rate = f"{total_success / total_calls * 100:.1f} %" if total_calls else "n/a"
            optimal_rate = f"{total_optimal / total_calls * 100:.1f} %" if total_calls else "n/a"
            lines.extend([
                "Statistiques CP-SAT :",
                "",
                f"- appels : {total_calls}",
                f"- sous-problèmes résolus : {total_success} ({success_rate})",
                f"- optimalité prouvée : {total_optimal} ({optimal_rate})",
                "",
            ])

    if not any_data:
        lines.append("Aucune campagne hybride exécutée pour l'instant.\n")

    lines.extend([
        "## Limites",
        "",
        "L'objectif CP-SAT minimise désormais la somme pondérée normalisée des cinq critères,",
        "avec les poids officiels et la référence transmise par la LNS. Le recuit reste seul juge de l'amélioration.",
        "Dans `_cpsat_repair`, la faisabilité locale est vérifiée par `place()` et `is_complete()` ;",
        "`validator.validate_solution()` est appelé à la fin du run dans `src/experiment.py`.",
        "L'oracle valide donc la solution finale enregistrée, pas chaque candidat du recuit.",
        "",
    ])

    out_path = REPO_ROOT / "results" / "hybrid" / "analyse_hybrid.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
