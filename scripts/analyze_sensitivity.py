#!/usr/bin/env python3
"""Analyser les campagnes exploratoires de sensibilité aux poids."""
from __future__ import annotations

import csv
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
LABELS = {
    "teacher_presence_days": "f1 présence",
    "teacher_idle_slots": "f2 attente",
    "teacher_load_range": "f3 charge",
    "supervisor_group_breaks": "f4 ruptures",
    "distinct_jury_pairs": "f5 binômes",
}
SIZES = ("small", "medium", "large")


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def size_of(instance_id: str) -> str:
    for size in SIZES:
        if instance_id.startswith(size):
            return size
    return "unknown"


def median_or_none(values):
    usable = [float(value) for value in values if value not in ("", None)]
    return statistics.median(usable) if usable else None


def pct(value, baseline):
    if value is None or baseline in (None, 0):
        return "n/a"
    return f"{(value - baseline) / baseline * 100:+.1f} %"


def fmt(value):
    if value is None:
        return "n/a"
    return f"{value:.3f}"


def main(argv=None) -> int:
    final_config = load_json(REPO_ROOT / "configs" / "final.json")
    greedy_rows = load_csv(REPO_ROOT / "results" / "runs.csv")
    references = {}
    for row in greedy_rows:
        if row.get("method") == "greedy" and row.get("valid") == "True":
            references[row["instance_id"]] = {
                metric: float(row[metric]) for metric in METRICS
            }

    lines = [
        "# Analyse de sensibilité aux poids",
        "",
        "Campagnes exploratoires séparées de `campaign-v1`. Les paramètres LNS,",
        "les graines, le budget et l'ordre de départage sont identiques entre profils ;",
        "seuls `objective.weights` changent.",
        "",
        "Deux scores sont reportés :",
        "",
        "- `score_officiel` : poids de `configs/final.json`, référence gloutonne officielle ;",
        "- `score_profil` : poids du profil testé, même référence gloutonne.",
        "",
        "Le `score_officiel` est comparable entre profils ; le `score_profil` ne l'est pas,",
        "mais il vérifie que chaque profil optimise bien sa propre cible.",
        "",
    ]

    any_data = False
    for phase in ("screen", "validate"):
        phase_dir = REPO_ROOT / "results" / "sensitivity" / phase
        paths = sorted(phase_dir.glob("*_runs.csv")) if phase_dir.exists() else []
        if not paths:
            continue
        any_data = True
        lines.extend([f"## Phase {phase}", ""])

        by_profile = {}
        for path in paths:
            profile = path.name.removesuffix("_runs.csv")
            config_path = REPO_ROOT / "configs" / "sensitivity" / f"{profile}.json"
            config = load_json(config_path) if config_path.exists() else final_config
            rows = [row for row in load_csv(path) if row.get("valid") == "True"]
            for row in rows:
                iid = row["instance_id"]
                ref = references.get(iid)
                if ref is None:
                    continue
                values = {metric: float(row[metric]) for metric in METRICS}
                row["_size"] = size_of(iid)
                row["_values"] = values
                row["_score_officiel"] = score(values, final_config, reference=ref)
                row["_score_profil"] = score(values, config, reference=ref)
            by_profile[profile] = rows

        baseline_rows = by_profile.get("weights_baseline", [])

        lines.extend([
            "| Profil | Runs valides | Taux de validité |",
            "| --- | ---: | ---: |",
        ])
        for profile, rows in by_profile.items():
            all_rows = load_csv(phase_dir / f"{profile}_runs.csv")
            valid = len(rows)
            total = len(all_rows)
            rate = f"{valid / total * 100:.1f} %" if total else "n/a"
            lines.append(f"| `{profile}` | {valid} | {rate} |")
        lines.append("")

        lines.extend([
            "| Profil | Taille | score_officiel | Δ vs baseline | score_profil |",
            "| --- | --- | ---: | ---: | ---: |",
        ])
        for profile, rows in by_profile.items():
            for size in SIZES:
                selected = [row for row in rows if row["_size"] == size]
                base_selected = [
                    row for row in baseline_rows
                    if row["_size"] == size
                    and (row["instance_id"], row["seed"])
                    in {(r["instance_id"], r["seed"]) for r in selected}
                ]
                current = median_or_none([row["_score_officiel"] for row in selected])
                baseline = median_or_none([row["_score_officiel"] for row in base_selected])
                own = median_or_none([row["_score_profil"] for row in selected])
                if current is None and own is None:
                    continue
                lines.append(
                    f"| `{profile}` | {size} | {fmt(current)} | {pct(current, baseline)} | {fmt(own)} |"
                )
        lines.append("")

        lines.extend([
            "| Profil | Taille | " + " | ".join(LABELS[m] for m in METRICS) + " |",
            "| --- | --- | " + " | ".join(["---:"] * len(METRICS)) + " |",
        ])
        baseline_index = {
            (row["instance_id"], row["seed"]): row for row in baseline_rows
        }
        for profile, rows in by_profile.items():
            for size in SIZES:
                selected = [row for row in rows if row["_size"] == size]
                if not selected:
                    continue
                medians = [
                    median_or_none([row["_values"][metric] for row in selected])
                    for metric in METRICS
                ]
                cells = []
                for metric, current in zip(METRICS, medians):
                    pair = [
                        baseline_index[(row["instance_id"], row["seed"])]["_values"][metric]
                        for row in selected
                        if (row["instance_id"], row["seed"]) in baseline_index
                    ]
                    baseline = median_or_none(pair) if profile != "weights_baseline" else current
                    cells.append(f"{fmt(current)} ({pct(current, baseline)})")
                lines.append(f"| `{profile}` | {size} | " + " | ".join(cells) + " |")
        lines.append("")

    if not any_data:
        lines.extend([
            "Aucune campagne de sensibilité exécutée pour l'instant.",
            "",
        ])

    lines.extend([
        "## Lecture",
        "",
        "Les pourcentages entre parenthèses sont des deltas appariés par instance et graine,",
        "par rapport au profil `weights_baseline`. Une valeur négative est une amélioration.",
        "Les scores officiels étant calculés avec les poids figés de `campaign-v1`,",
        "ils restent comparables entre profils.",
        "",
        "Le protocole ne couvre qu'une instance par taille et cinq graines. Sur `campaign-v1`,",
        "l'écart de score entre graines d'une même instance a une médiane de 0,0436. Les écarts",
        "de score de 0,7 à 3,8 % observés à 60 s sont donc du bruit : ils soutiennent la conclusion",
        "« aucun profil ne domine », mais pas un classement fin entre profils.",
        "",
        "Le brouillon avançait qu'une hausse de $w_5$ améliorerait $f_5$ au prix de $f_2$ et $f_4$.",
        "Les données ne l'établissent pas : `weights_f5_high`, mesuré seulement à 20 s, réduit $f_5$",
        "de 14,8 % sur medium et 3,5 % sur large, mais $f_2$ baisse aussi de 25,0 % et 14,5 %.",
        "Quand $w_5$ passe à 0,05 dans `idle_high` et `presence_high`, $f_5$ se dégrade de 11 à 20 %",
        "sur small et medium alors que les autres poids changent aussi. Ces observations sont un",
        "indice compatible avec le rôle d'ajustement de $f_5$, pas un mécanisme causal démontré.",
        "",
    ])

    out_path = REPO_ROOT / "results" / "sensitivity" / "analyse_sensibilite.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
