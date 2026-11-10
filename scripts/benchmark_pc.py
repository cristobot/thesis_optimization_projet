#!/usr/bin/env python3
"""Benchmark de calibration des PC candidats (P1).

But : comparer OBJECTIVEMENT plusieurs machines avant de choisir la machine
de campagne. Le score est purement descriptif — les résultats FINAUX resteront
mesurés sur UNE SEULE machine (cf. docs/protocole_experimental.md §3).

Charge FIXE et identique sur toutes les machines :
1. charge NumPy : opérations matricielles v4 (graine et tailles figées) ;
2. charge solveur : exécution de src.greedy sur data/small_01.json (échec
   noté honnêtement, jamais masqué — temps laissé vide, motif en note).

Protocole :
- threads BLAS forcés à 1 AVANT l'import de NumPy (règle de campagne) ;
- --repeats répétitions (défaut 3) ; seule la MÉDIANE est retenue ;
- aucune parallélisation : mesurer la machine telle que la campagne la vois.

Sortie : results/environment/benchmark_<hostname>.csv
Colonnes : machine_id, cpu, logical_cores, physical_cores, ram_gb, python,
           run_id, seconds, repeats, note, date

Usage :
    python scripts/benchmark_pc.py
    python scripts/benchmark_pc.py --repeats 5 --data data/small_01.json
"""
from __future__ import annotations

import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# --- Threads figés AVANT tout import scientific (ordre non négociable) ---
for _var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import capture_env  # fiche machine (même machine, mêmes champs)


def bench_numpy(size: int = 384) -> float:
    """Opérations NumPy à graine fixe : matmul + SVD + tri (retourne des secondes)."""
    import numpy as np

    rng = np.random.default_rng(42)
    a = rng.random((size, size))
    b = rng.random((size, size))
    t0 = time.perf_counter()
    _ = a @ b                       # produit matriciel
    _ = np.linalg.svd(a[: (size // 2), : (size // 2)], compute_uv=False)
    _ = np.sort(rng.random(size * 64))
    _ = np.median(a) + np.std(b)
    return time.perf_counter() - t0


def bench_greedy(data_path: Path) -> tuple[float | None, str]:
    """Un seul run glouton sur l'instance fournie.

    Retourne (seconds, note) : seconds vaut None si la construction échoue ou
    est indisponible ; la note l'explique (aucun échec masqué).
    """
    from src.greedy import solve_greedy
    from src.io import load_instance

    config = {"greedy": {}}
    try:
        instance = load_instance(data_path)
    except Exception as exc:  # instance illisible : charge du solveur impossible
        return None, f"instance illisible : {type(exc).__name__}"
    t0 = time.perf_counter()
    try:
        solve_greedy(instance, config)
        return time.perf_counter() - t0, "construction complete"
    except NotImplementedError:
        return None, "solveur pas encore implemente (stub)"
    except Exception as exc:
        elapsed = time.perf_counter() - t0
        # seconds = None : un temps « brut non comparable » ne doit jamais
        # ressembler à une mesure acceptée en CSV ; le brut va dans la note.
        return None, (f"ECHEC construction ({type(exc).__name__}) "
                      f"apres {elapsed:.3f} s - temps non comparable")


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark des PC candidats (P1)")
    parser.add_argument("--data", type=Path, default=REPO_ROOT / "data" / "small_01.json",
                        help="instance pour la charge solveur (défaut : data/small_01.json)")
    parser.add_argument("--repeats", type=int, default=3,
                        help="répétitions de chaque mesure (défaut : 3) ; médiane retenue")
    parser.add_argument("--out-dir", type=Path,
                        default=REPO_ROOT / "results" / "environment")
    args = parser.parse_args(argv)

    if args.repeats < 1:
        parser.error("--repeats doit être >= 1")

    machine = capture_env.capture()
    t_numpy: float | None = None
    note_numpy = "ok"
    try:
        t_numpy = statistics.median(bench_numpy() for _ in range(args.repeats))
    except Exception as exc:
        note_numpy = f"NumPy indisponible/echec : {type(exc).__name__}"
        print(f"[benchmark] {note_numpy}", file=sys.stderr)

    t_greedy, note_greedy = bench_greedy(args.data)
    if t_greedy is not None and args.repeats > 1:
        # Répéter ne change pas le déterminisme du glouton : cela élimine
        # seulement l'effet de cache froid de la première exécution.
        times = [bench_greedy(args.data)[0] for _ in range(1, args.repeats)]
        times = [t for t in times if t is not None] + [t_greedy]
        t_greedy = statistics.median(times)

    out_path = args.out_dir / f"benchmark_{machine['hostname']}.csv"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    header = ("machine_id,cpu,logical_cores,physical_cores,ram_gb,python,"
              "run_id,seconds,repeats,note,date")
    numpy_s = "" if t_numpy is None else f"{t_numpy:.4f}"
    greedy_s = "" if t_greedy is None else f"{t_greedy:.4f}"
    lines = [
        header,
        ",".join([
            machine["hostname"],
            (machine["cpu"] or "").replace(",", ";"),
            str(machine["logical_cores"]),
            str(machine["physical_cores"]),
            str(machine["ram_gb"]),
            machine["python"] or "",
            "numpy_charge_fixe",
            numpy_s,
            str(args.repeats) if t_numpy is not None else "",
            note_numpy,
            now,
        ]),
        ",".join([
            machine["hostname"],
            (machine["cpu"] or "").replace(",", ";"),
            str(machine["logical_cores"]),
            str(machine["physical_cores"]),
            str(machine["ram_gb"]),
            machine["python"] or "",
            "greedy_solver_load",
            greedy_s,
            str(args.repeats) if t_greedy is not None else "",
            note_greedy,
            now,
        ]),
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[benchmark] {machine['hostname']} "
          f"cpu={machine['logical_cores']}c ram={machine['ram_gb']}Go")
    print(f"[benchmark] numpy_charge_fixe : {numpy_s or 'n.d.'} s (mediane, {args.repeats} reps)")
    print(f"[benchmark] greedy_solver_load : {greedy_s or 'n.d.'} s — {note_greedy}")
    print(f"[benchmark] fichier ecrit : {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
