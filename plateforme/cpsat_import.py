#!/usr/bin/env python3
"""Import plateforme : solutions CP-SAT -> fichiers schema 3.0 pour le visualiseur.

Le visualiseur en ligne (ratheil.info/outils/soutenances) ne lit que le schema
3.0 ; nos solutions CP-SAT sont produites en 4.0 (results/cpsat/). Ce script
applique la conversion officielle (reutilise scripts/convert_to_visualizer.py,
aucune donnee modifiee : schema_version "4.0"->"3.0" + "capacity": 4 sur les
salles), applique les MEMES controles que le JavaScript de la plateforme, et
n'ecrit que des fichiers que la plateforme acceptera.

Usage :
  python plateforme/cpsat_import.py                   # toutes les solutions de results/cpsat/
  python plateforme/cpsat_import.py --only small_01   # une seule instance
  python plateforme/cpsat_import.py --also-lns-best   # ajoute la meilleure LNS de
                                                      # campagne par instance, pour
                                                      # comparaison visuelle cote a cote

Sortie : plateforme/import/<id>.instance.viz.json       (a charger EN PREMIER)
         plateforme/import/<id>.cpsat.solution.viz.json (solution exacte)
         plateforme/import/<id>.lns-best.solution.viz.json (option --also-lns-best)

Le pack data/ n'est jamais modifie ; le pipeline officiel (campaign-v1) est
intact. Statut CP-SAT : EXPLORATOIRE, jamais officiel.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT_DIR = Path(__file__).resolve().parent / "import"
CPSAT_DIR = ROOT / "results" / "cpsat"
SUFFIX = ".cpsat.solution.json"


def load_converter():
    """Reutilise le convertisseur officiel (meme code, memes controles)."""
    spec = importlib.util.spec_from_file_location(
        "convert_to_visualizer", ROOT / "scripts" / "convert_to_visualizer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def best_lns_seed_per_instance():
    """Meilleure graine LNS de campagne par instance (score officiel recalcule)."""
    from src.metrics import METRIC_NAMES
    from src.objective import score

    config = json.loads(
        (ROOT / "configs" / "final.json").read_text(encoding="utf-8"))
    greedy_ref, best = {}, {}
    with (ROOT / "results" / "runs.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            iid = row["instance_id"]
            metr = {k: int(row[k]) for k in METRIC_NAMES}
            if row["method"] == "greedy":
                greedy_ref.setdefault(iid, metr)
            elif row["method"] == "lns" and row["valid"] == "True" and iid in greedy_ref:
                s = score(metr, config, reference=greedy_ref[iid])
                if iid not in best or s < best[iid][0]:
                    best[iid] = (s, row["seed"])
    return best


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Convertit les solutions CP-SAT v4.0 en fichiers schema 3.0 "
                    "pour le visualiseur en ligne.")
    ap.add_argument("--only", metavar="INSTANCE_ID", default=None,
                    help="limiter a une instance (ex. small_01)")
    ap.add_argument("--also-lns-best", action="store_true",
                    help="convertir aussi la meilleure LNS de campagne par "
                         "instance (comparaison visuelle sur la plateforme)")
    ap.add_argument("--out", default=str(OUT_DIR),
                    help=f"dossier de sortie (defaut : {OUT_DIR})")
    args = ap.parse_args()

    conv = load_converter()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    sol_files = sorted(CPSAT_DIR.glob(f"*{SUFFIX}"))
    if args.only:
        sol_files = [f for f in sol_files
                     if f.name[: -len(SUFFIX)] == args.only]
    if not sol_files:
        raise SystemExit(
            f"aucune solution CP-SAT trouvee dans {CPSAT_DIR}"
            + (f" pour « {args.only} »" if args.only else ""))

    lns_best = best_lns_seed_per_instance() if args.also_lns_best else {}

    table = []
    for sol_path in sol_files:
        iid = sol_path.name[: -len(SUFFIX)]
        inst_path = ROOT / "data" / f"{iid}.json"
        if not inst_path.exists():
            print(f"[SKIP] {iid} : instance data/{iid}.json introuvable")
            continue

        # fichier potentiellement en cours d'ecriture par la campagne -> tolerant
        try:
            sol = conv.load_json_strict(sol_path)
        except SystemExit as exc:
            print(f"[SKIP] {iid} : solution non conforme ({exc})")
            continue
        except (json.JSONDecodeError, OSError) as exc:
            print(f"[SKIP] {iid} : fichier illisible (campagne en cours ?) -> {exc}")
            continue

        inst = conv.load_json_strict(inst_path)
        src_version = inst.get("schema_version")

        inst_out = conv.convert_instance(inst)
        errors, warnings = [], []
        conv.validate_instance_v3(inst_out, errors, src_version)
        if errors:
            print(f"[REJET] {iid} : instance refusee par le visualiseur :")
            for e in errors:
                print(f"  ERREUR : {e}")
            continue
        inst_file = out_dir / f"{iid}.instance.viz.json"
        inst_file.write_text(
            json.dumps(inst_out, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

        errors, warnings = [], []
        conv.validate_solution_v3(sol, inst, errors, warnings)
        if errors:
            print(f"[REJET] {iid} : solution refusee par le visualiseur :")
            for e in errors:
                print(f"  ERREUR : {e}")
            continue
        sol_file = out_dir / f"{iid}.cpsat.solution.viz.json"
        sol_file.write_text(
            json.dumps(conv.convert_solution(sol), ensure_ascii=False, indent=2)
            + "\n", encoding="utf-8")

        for w in warnings:
            print(f"  (attention) {iid} : {w}")

        row = {"instance": iid, "inst_file": inst_file.name,
               "sol_file": sol_file.name, "extra": None}
        summary_path = CPSAT_DIR / f"{iid}.cpsat.summary.json"
        try:
            d = json.loads(summary_path.read_text(encoding="utf-8"))
            row["cpsat_score"] = d.get("cpsat_score_recomputed")
            row["lns_best"] = d.get("lns_campaign_best")
            row["proved"] = d.get("optimal_proved")
        except (json.JSONDecodeError, OSError):
            pass

        if args.also_lns_best and iid in lns_best:
            _, seed = lns_best[iid]
            lns_path = ROOT / "results" / "solutions" / "lns" / \
                f"{iid}.lns.seed{seed}.json"
            if lns_path.exists():
                lns_sol = conv.load_json_strict(lns_path)
                errors, warnings = [], []
                conv.validate_solution_v3(lns_sol, inst, errors, warnings)
                if not errors:
                    lns_file = out_dir / f"{iid}.lns-best.solution.viz.json"
                    lns_file.write_text(
                        json.dumps(conv.convert_solution(lns_sol),
                                   ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
                    row["extra"] = lns_file.name
                else:
                    print(f"[SKIP] {iid} : meilleure LNS refusee par les "
                          "controles (inattendu) :")
                    for e in errors:
                        print(f"  ERREUR : {e}")

        table.append(row)
        print(f"[OK] {iid} -> {inst_file.relative_to(ROOT)}")
        print(f"     solution exacte -> {sol_file.relative_to(ROOT)}"
              + (f" | comparaison -> {row['extra']}" if row["extra"] else ""))

    if not table:
        raise SystemExit("aucun fichier converti (tout a ete rejete).")

    print("\n=== FICHIERS PRETS POUR LA PLATEFORME ===")
    for r in table:
        sc = r.get("cpsat_score")
        lb = r.get("lns_best")
        pr = "OPTIMALITE PROUVEE" if r.get("proved") else "FEASIBLE"
        s_sc = f"{sc:.4f}" if isinstance(sc, float) else "n/a"
        s_lb = f"{lb:.4f}" if isinstance(lb, float) else "n/a"
        print(f"  {r['instance']:10s} CP-SAT {s_sc} (vs LNS best {s_lb}, {pr})")
        print(f"      chargement : 1) {r['inst_file']}  2) {r['sol_file']}"
              + (f"  [3) {r['extra']} : comparaison]" if r["extra"] else ""))
    print("\nOrdre obligatoire : l'instance d'abord, puis la solution.")
    print("Solutions CP-SAT = EXPLORATOIRES (methodes officielles gelees : "
          "greedy + LNS, campaign-v1).")


if __name__ == "__main__":
    main()
