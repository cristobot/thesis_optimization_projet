"""Tableau 6 du rapport : LNS seule contre LNS + CP-SAT (campagne cpsat_full).

Pour chaque instance, médiane des graines critère par critère pour chaque
méthode, puis score pondéré normalisé par le glouton de campaign-v1. Affiche
par taille le gain médian de chaque méthode sur le glouton et la variation
médiane de chaque critère de l'hybride par rapport à la LNS (positif = hybride
moins bon), ainsi que le nombre d'instances où l'hybride est moins bon.

Usage :
    python scripts/compare_hybrid.py [--out results/cpsat_full/comparaison_lns.txt]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.metrics import METRIC_NAMES  # noqa: E402
from src.objective import score  # noqa: E402

SIZES = ("small", "medium", "large")


def load(path: Path, method: str) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["method"] == method and row["valid"] == "True":
                runs.setdefault(row["instance_id"], []).append({m: int(row[m]) for m in METRIC_NAMES})
    return runs


def median_vector(runs: list[dict]) -> dict:
    return {m: statistics.median(r[m] for r in runs) for m in METRIC_NAMES}


def rel_change(new: float, old: float) -> float:
    if old == 0:
        return 0.0 if new == 0 else float("inf")
    return 100 * (new - old) / old


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--official", type=Path, default=REPO_ROOT / "results" / "runs.csv")
    ap.add_argument("--hybrid", type=Path, default=REPO_ROOT / "results" / "cpsat_full" / "runs.csv")
    ap.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "final.json")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "cpsat_full" / "comparaison_lns.txt")
    args = ap.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    greedy = {k: v[0] for k, v in load(args.official, "greedy").items()}
    lns = load(args.official, "lns")
    hybrid = load(args.hybrid, "lns_cpsat")
    common = sorted(set(greedy) & set(lns) & set(hybrid))

    lines = [
        "LNS seule contre LNS + CP-SAT (mediane des graines par instance)",
        f"Instances comparees : {len(common)} ; executions hybrides valides : "
        f"{sum(len(hybrid[i]) for i in common)}",
        "Gains en % sur le glouton (negatif = mieux) ; colonnes fk : variation de l'hybride vs LNS en %",
        "",
        f"{'Taille':<8}{'n':>4}{'LNS':>8}{'Hybride':>9}" + "".join(f"{'f' + str(k):>9}" for k in range(1, 6)),
    ]
    worse = 0
    for size in SIZES:
        insts = [i for i in common if i.startswith(size)]
        if not insts:
            continue
        g_lns = [score(median_vector(lns[i]), config, reference=greedy[i]) - 1 for i in insts]
        g_hyb = [score(median_vector(hybrid[i]), config, reference=greedy[i]) - 1 for i in insts]
        worse += sum(h > l for h, l in zip(g_hyb, g_lns))
        crit = [
            statistics.median(rel_change(median_vector(hybrid[i])[m], median_vector(lns[i])[m]) for i in insts)
            for m in METRIC_NAMES
        ]
        lines.append(f"{size:<8}{len(insts):>4}{100 * statistics.median(g_lns):>8.1f}"
                     f"{100 * statistics.median(g_hyb):>9.1f}" + "".join(f"{c:>+9.1f}" for c in crit))
    lines += ["", f"Hybride moins bon que la LNS (score median) sur {worse} / {len(common)} instances"]

    text = "\n".join(lines) + "\n"
    print(text, end="")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"\nEcrit dans {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
