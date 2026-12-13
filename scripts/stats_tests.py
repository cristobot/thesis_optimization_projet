"""Tests statistiques appariés glouton vs LNS sur la campagne officielle.

Pour chaque instance, on prend la médiane des graines de la LNS critère par
critère, puis le score pondéré normalisé de ce vecteur (référence = glouton de
la même instance, donc score du glouton = 1). L'écart LNS − glouton est testé
par instance :

- test des signes unilatéral (H1 : la LNS fait mieux plus souvent que moins) ;
- test de Wilcoxon des rangs signés, exact, unilatéral (H1 : écart < 0).

Seules les instances où les deux méthodes ont une solution valide sont
comparées ; leur nombre est affiché. Le script vérifie aussi, critère par
critère, sur combien d'instances la LNS améliore, égale ou dégrade le glouton.

Usage :
    python scripts/stats_tests.py [--runs results/runs.csv] [--config configs/final.json]
                                  [--out results/figures/stats_tests.txt]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from scipy.stats import binomtest, wilcoxon

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.metrics import METRIC_NAMES  # noqa: E402
from src.objective import score  # noqa: E402

SIZES = ("small", "medium", "large")


def load_runs(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def paired_vectors(rows: list[dict], reference: str, method: str):
    """{instance: (vecteur_reference, vecteur_median_methode, nb_graines_valides)}."""
    ref, runs = {}, defaultdict(list)
    for row in rows:
        if row["valid"] != "True":
            continue
        vec = {m: int(row[m]) for m in METRIC_NAMES}
        if row["method"] == reference:
            ref[row["instance_id"]] = vec
        elif row["method"] == method:
            runs[row["instance_id"]].append(vec)
    pairs = {}
    for inst in sorted(set(ref) & set(runs)):
        med = {m: statistics.median(v[m] for v in runs[inst]) for m in METRIC_NAMES}
        pairs[inst] = (ref[inst], med, len(runs[inst]))
    return pairs


def tests(diffs: list[float]) -> dict:
    better = sum(d < 0 for d in diffs)
    worse = sum(d > 0 for d in diffs)
    out = {"n": len(diffs), "better": better, "worse": worse, "ties": len(diffs) - better - worse}
    out["sign_p"] = binomtest(better, better + worse, 0.5, alternative="greater").pvalue if better + worse else None
    nonzero = [d for d in diffs if d != 0]
    out["wilcoxon_p"] = wilcoxon(nonzero, alternative="less", method="exact").pvalue if nonzero else None
    out["median_gain_pct"] = 100 * statistics.median(diffs) if diffs else None
    return out


def fmt_p(p) -> str:
    return "n/a" if p is None else f"{p:.3g}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=Path, default=REPO_ROOT / "results" / "runs.csv")
    ap.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "final.json")
    ap.add_argument("--reference", default="greedy")
    ap.add_argument("--method", default="lns")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "figures" / "stats_tests.txt")
    args = ap.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    pairs = paired_vectors(load_runs(args.runs), args.reference, args.method)

    diffs, per_size = {}, defaultdict(list)
    crit = {m: {"better": 0, "ties": 0, "worse": 0, "rel": defaultdict(list)} for m in METRIC_NAMES}
    for inst, (ref, med, _) in pairs.items():
        size = inst.split("_")[0]
        diffs[inst] = score(med, config, reference=ref) - 1.0
        per_size[size].append(diffs[inst])
        for m in METRIC_NAMES:
            key = "better" if med[m] < ref[m] else "worse" if med[m] > ref[m] else "ties"
            crit[m][key] += 1
            crit[m]["rel"][size].append(100 * (med[m] - ref[m]) / max(1, ref[m]))

    lines = [
        f"Tests apparies {args.method} vs {args.reference} - {args.runs.relative_to(REPO_ROOT).as_posix() if args.runs.is_relative_to(REPO_ROOT) else args.runs}",
        f"Instances comparees (solution valide pour les deux methodes) : {len(pairs)}",
        f"Graines valides par instance ({args.method}) : min {min(p[2] for p in pairs.values())}, "
        f"max {max(p[2] for p in pairs.values())}",
        "Ecart = Score(mediane des graines) - Score(glouton) ; negatif = amelioration.",
        "Tests unilateraux : signes (binomial) et Wilcoxon exact des rangs signes.",
        "",
        f"{'Taille':<8}{'n':>4}{'mieux':>7}{'egal':>6}{'pire':>6}{'gain med. %':>13}{'p signes':>12}{'p Wilcoxon':>12}",
    ]
    groups = [(s, per_size[s]) for s in SIZES if per_size[s]] + [("toutes", list(diffs.values()))]
    for name, d in groups:
        t = tests(d)
        lines.append(f"{name:<8}{t['n']:>4}{t['better']:>7}{t['ties']:>6}{t['worse']:>6}"
                     f"{t['median_gain_pct']:>13.1f}{fmt_p(t['sign_p']):>12}{fmt_p(t['wilcoxon_p']):>12}")

    lines += ["", "Critere par critere (nombre d'instances ; variation mediane en % par taille) :",
              f"{'Critere':<26}{'mieux':>7}{'egal':>6}{'pire':>6}" + "".join(f"{s:>9}" for s in SIZES) + f"{'toutes':>9}"]
    for m in METRIC_NAMES:
        c = crit[m]
        all_rel = [v for s in SIZES for v in c["rel"][s]]
        lines.append(f"{m:<26}{c['better']:>7}{c['ties']:>6}{c['worse']:>6}"
                     + "".join(f"{statistics.median(c['rel'][s]):>9.1f}" if c["rel"][s] else f"{'':>9}" for s in SIZES)
                     + f"{statistics.median(all_rel):>9.1f}")

    text = "\n".join(lines) + "\n"
    print(text, end="")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"\nEcrit dans {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
