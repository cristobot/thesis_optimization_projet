#!/usr/bin/env python3
"""Analyse des résultats expérimentaux (P5).

Entrée : results/runs.csv + results/run_manifest.csv + results/environment/.
Sorties : tableaux %validité par méthode/taille, médianes et étendues des temps
et des 5 métriques, comparaisons appariées, figures dans results/figures/.

    python scripts/analyze.py --runs results/runs.csv --out results/figures/
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

# Configurer le cache de Matplotlib dans un dossier local accessible
mpl_cache_dir = Path(__file__).resolve().parents[1] / "results" / "figures" / ".mpl_cache"
mpl_cache_dir.mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(mpl_cache_dir)

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.objective import score as compute_score  # noqa: E402
from validator import load_json  # noqa: E402

METRIC_NAMES = [
    "teacher_presence_days",
    "teacher_idle_slots",
    "teacher_load_range",
    "supervisor_group_breaks",
    "distinct_jury_pairs",
]


def classify_size(instance_id: str) -> str:
    iid = instance_id.lower()
    if iid.startswith("small"):
        return "Small"
    elif iid.startswith("medium"):
        return "Medium"
    elif iid.startswith("large"):
        return "Large"
    return "Demo"


def median(values: list[float]) -> float:
    if not values:
        return 0.0
    sorted_v = sorted(values)
    n = len(sorted_v)
    mid = n // 2
    if n % 2 == 1:
        return sorted_v[mid]
    return (sorted_v[mid - 1] + sorted_v[mid]) / 2.0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Analyse des résultats de runs.csv (P5)")
    parser.add_argument("--runs", type=Path, default=REPO_ROOT / "results" / "runs.csv",
                        help="Chemin de results/runs.csv")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "figures",
                        help="Dossier de sortie pour les tableaux et graphiques")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "default.json",
                        help="Configuration pour le calcul des scores pondérés")
    args = parser.parse_args(argv)

    if not args.runs.exists():
        print(f"Erreur : fichier {args.runs} introuvable.")
        return 1

    config = load_json(args.config) if args.config.exists() else {}
    args.out.mkdir(parents=True, exist_ok=True)

    rows = []
    with open(args.runs, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    if not rows:
        print("Aucun run consigné dans runs.csv pour le moment.")
        return 0

    print(f"=== Analyse de {len(rows)} enregistrements dans {args.runs.name} ===")

    # Regroupements : (method, size)
    grouped = defaultdict(list)
    by_instance_method = defaultdict(list)

    for r in rows:
        size = classify_size(r["instance_id"])
        method = r["method"]
        grouped[(method, size)].append(r)
        by_instance_method[(r["instance_id"], method)].append(r)

    # 1. Synthèse par méthode et taille
    summary_lines = [
        "# Synthèse des performances expérimentales",
        "",
        "| Méthode | Taille | Runs totaux | Runs valides | Taux validité | Médiane temps (s) | Présence (méd) | Attente (méd) | Écart (méd) | Groupes (méd) | Couples (méd) |",
        "|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]

    methods_order = sorted({m for m, _ in grouped.keys()})
    sizes_order = ["Small", "Medium", "Large", "Demo"]

    stats_for_plot = defaultdict(dict)

    for m in methods_order:
        for sz in sizes_order:
            subset = grouped.get((m, sz), [])
            if not subset:
                continue
            total_n = len(subset)
            valid_subset = [r for r in subset if r["valid"] == "True"]
            valid_n = len(valid_subset)
            valid_pct = (valid_n / total_n * 100) if total_n > 0 else 0.0

            times = [float(r["total_seconds"]) for r in subset if r.get("total_seconds")]
            med_time = median(times) if times else 0.0

            m_values = {}
            for k in METRIC_NAMES:
                vals = [float(r[k]) for r in valid_subset if r.get(k)]
                m_values[k] = median(vals) if vals else 0.0

            stats_for_plot[m][sz] = {
                "valid_pct": valid_pct,
                "med_time": med_time,
                "metrics": m_values,
            }

            summary_lines.append(
                f"| {m} | {sz} | {total_n} | {valid_n} | {valid_pct:.1f}% | {med_time:.3f} | "
                f"{m_values['teacher_presence_days']:.1f} | {m_values['teacher_idle_slots']:.1f} | "
                f"{m_values['teacher_load_range']:.1f} | {m_values['supervisor_group_breaks']:.1f} | "
                f"{m_values['distinct_jury_pairs']:.1f} |"
            )

    # Sauvegarde du tableau en Markdown
    md_path = args.out / "summary_table.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(summary_lines) + "\n")

    print("\n" + "\n".join(summary_lines))
    print(f"\nTableau sauvegardé dans : {md_path.relative_to(REPO_ROOT)}")

    # 2. Génération de graphiques avec matplotlib (si présent)
    try:
        import matplotlib
        matplotlib.use("Agg")  # Mode sans affichage graphique interactif
        import matplotlib.pyplot as plt

        # Graphique 1 : Taux de validité
        fig, ax = plt.subplots(figsize=(8, 5))
        valid_sizes = [sz for sz in sizes_order if any(sz in stats_for_plot[m] for m in methods_order)]
        if valid_sizes:
            x = range(len(valid_sizes))
            width = 0.35
            for idx, m in enumerate(methods_order):
                rates = [stats_for_plot[m].get(sz, {}).get("valid_pct", 0.0) for sz in valid_sizes]
                offset = (idx - 0.5) * width if len(methods_order) > 1 else 0
                ax.bar([i + offset for i in x], rates, width=width, label=m)

            ax.set_xlabel("Taille d'instance")
            ax.set_ylabel("Taux de validité (%)")
            ax.set_title("Taux de validité par taille et par méthode")
            ax.set_xticks(list(x))
            ax.set_xticklabels(valid_sizes)
            ax.set_ylim(0, 105)
            ax.legend()
            ax.grid(axis="y", linestyle="--", alpha=0.7)
            fig.tight_layout()
            valid_plot_path = args.out / "taux_validite.png"
            fig.savefig(valid_plot_path, dpi=150)
            plt.close(fig)
            print(f"Graphique sauvegardé : {valid_plot_path.relative_to(REPO_ROOT)}")

    except Exception as e:
        print(f"(Note : génération des graphiques PNG omise : {e})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
