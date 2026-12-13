"""Exécution instrumentée d'un run / d'une campagne (P5).

Responsabilités :
- chronométrer CONSTRUIRE / RECHERCHER / TOTAL / première solution valide
  (le budget 60 s commence APRÈS le chargement des données) ;
- appeler src.solve, exporter, puis VALIDER avec validator.validate_solution ;
- écrire un runs.csv (par défaut results/runs.csv, en-tête exact de
  templates/resultats.csv) :
      instance_id,method,seed,build_seconds,search_seconds,total_seconds,
      first_feasible_seconds,stop_status,valid,teacher_presence_days,
      teacher_idle_slots,teacher_load_range,supervisor_group_breaks,
      distinct_jury_pairs,solution_file,validation_file
- écrire un manifeste (par défaut results/run_manifest.csv) : run_id, machine,
  git_commit, config_hash, timestamp, commande ;
- les campagnes exploratoires peuvent fournir run_tag, results_root et des
  chemins de CSV dédiés sans écraser la campagne officielle ;
- stop_status : ok / timeout / error / invalid / no_solution ;
- NE JAMAIS supprimer un échec du CSV ; reprise possible (idempotence).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.io import load_instance, save_json  # noqa: E402
from src.solve import solve_with_stats  # noqa: E402
from validator import validate_solution  # noqa: E402

RUNS_CSV_PATH = REPO_ROOT / "results" / "runs.csv"
MANIFEST_CSV_PATH = REPO_ROOT / "results" / "run_manifest.csv"
TEMPLATE_CSV_PATH = REPO_ROOT / "templates" / "resultats.csv"

RUN_HEADERS = [
    "instance_id", "method", "seed",
    "build_seconds", "search_seconds", "total_seconds", "first_feasible_seconds",
    "stop_status", "valid",
    "teacher_presence_days", "teacher_idle_slots", "teacher_load_range",
    "supervisor_group_breaks", "distinct_jury_pairs",
    "solution_file", "validation_file",
]

MANIFEST_HEADERS = [
    "run_id", "machine", "git_commit", "config_hash", "timestamp", "command"
]


def _git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip() and proc.stdout.strip() != "HEAD":
            return proc.stdout.strip()
    except Exception:
        pass
    return "unknown"


def _config_hash(config: dict) -> str:
    serialized = json.dumps(config, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:12]


def _ensure_file_with_header(file_path: Path, headers: list[str]) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.exists() or file_path.stat().st_size == 0:
        with open(file_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)


def is_run_already_recorded(runs_csv_path: Path, instance_id: str, method: str, seed: int) -> bool:
    """Vérifier si un run a déjà été consigné dans runs.csv (pour reprise idempotente)."""
    if not runs_csv_path.exists() or runs_csv_path.stat().st_size == 0:
        return False
    with open(runs_csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if (
                row.get("instance_id") == instance_id
                and row.get("method") == method
                and str(row.get("seed")) == str(seed)
            ):
                return True
    return False


def run_one(
    instance_path: str | Path,
    method: str,
    seed: int = 0,
    config: dict | None = None,
    time_limit_s: float | None = None,
    runs_csv_path: Path | None = None,
    manifest_csv_path: Path | None = None,
    command_str: str | None = None,
    run_tag: str | None = None,
    results_root: str | None = None,
) -> dict:
    """Exécuter un run complet, instrumenté, et consigner son résultat.

    Le budget de temps (time_limit_s) commence APRÈS le chargement des données.
    ``run_tag`` et ``results_root`` permettent d'isoler les campagnes
    exploratoires ; sans eux, les chemins officiels restent inchangés.
    """
    if config is None:
        from validator import load_json
        config = load_json(REPO_ROOT / "configs" / "default.json")

    run_tag = run_tag or config.get("run_tag")
    results_root = results_root or config.get("results_root") or "results"
    root_rel = Path(results_root).as_posix().strip("/")

    inst_path = Path(instance_path)
    if not inst_path.is_absolute():
        inst_path = (REPO_ROOT / inst_path).resolve()

    instance = load_instance(inst_path)
    instance_id = instance.get("instance_id", inst_path.stem)

    runs_csv = runs_csv_path or RUNS_CSV_PATH
    manifest_csv = manifest_csv_path or MANIFEST_CSV_PATH

    _ensure_file_with_header(runs_csv, RUN_HEADERS)
    _ensure_file_with_header(manifest_csv, MANIFEST_HEADERS)

    if time_limit_s is None:
        time_limit_s = float(config.get("time_limit_s", 60.0))

    tag_suffix = f".{run_tag}" if run_tag else ""
    tag_dir = f"{run_tag}/" if run_tag else ""
    run_id = f"{instance_id}_{method}_{run_tag}_seed{seed}" if run_tag else f"{instance_id}_{method}_seed{seed}"
    sol_rel_path = (
        f"{root_rel}/solutions/{method}/{tag_dir}"
        f"{instance_id}.{method}{tag_suffix}.seed{seed}.json"
    )
    val_rel_path = (
        f"{root_rel}/validations/{tag_dir}"
        f"{instance_id}.{method}{tag_suffix}.seed{seed}.validation.json"
    )
    stats_rel_path = (
        f"{root_rel}/stats/{tag_dir}"
        f"{instance_id}.{method}{tag_suffix}.seed{seed}.stats.json"
    )
    sol_full_path = REPO_ROOT / sol_rel_path
    val_full_path = REPO_ROOT / val_rel_path

    stop_status = "ok"
    valid = False
    metrics = None
    solution = None
    error_detail = ""

    t_start = time.perf_counter()
    stats: dict = {}
    try:
        solution, stats = solve_with_stats(instance, method, seed, time_limit_s, config)
        total_seconds = time.perf_counter() - t_start
    except TimeoutError as e:
        total_seconds = time.perf_counter() - t_start
        stop_status = "timeout"
        error_detail = str(e)
    except RuntimeError as e:
        total_seconds = time.perf_counter() - t_start
        msg = str(e).lower()
        if "timeout" in msg:
            stop_status = "timeout"
        elif "impossible de placer" in msg or "no solution" in msg:
            stop_status = "no_solution"
        else:
            stop_status = "error"
        error_detail = str(e)
    except Exception as e:
        total_seconds = time.perf_counter() - t_start
        stop_status = "error"
        error_detail = f"{type(e).__name__}: {e}"

    build_seconds = total_seconds
    search_seconds = 0.0
    first_feasible_seconds = ""

    if method == "greedy":
        build_seconds = total_seconds
        search_seconds = 0.0
    elif method in ("lns", "lns_cpsat"):
        # LNS : construction = solution initiale (glouton) jusqu'à sa
        # validation ; recherche = le reste du budget. Si les statistiques
        # sont absentes (ancienne version de local_search), on retombe sur
        # l'ancienne convention (recherche = total).
        initial_seconds = stats.get("initial_seconds")
        if initial_seconds:
            build_seconds = float(initial_seconds)
            search_seconds = max(0.0, total_seconds - build_seconds)
        else:
            search_seconds = total_seconds

    if stats:
        stats_full_path = REPO_ROOT / stats_rel_path
        stats_full_path.parent.mkdir(parents=True, exist_ok=True)
        save_json(stats, stats_full_path)

    # Validation si une solution a été produite
    val_full_path.parent.mkdir(parents=True, exist_ok=True)
    if solution is not None:
        report = validate_solution(instance, solution)
        save_json(report, val_full_path)
        if report.get("valid"):
            valid = True
            stop_status = "ok"
            metrics = report.get("metrics")
            # Première solution valide : à la fin de la construction pour le
            # glouton ; dès la solution initiale pour la LNS (elle est
            # validée avant toute itération).
            first_feasible_seconds = build_seconds if method in ("lns", "lns_cpsat") else total_seconds
            sol_full_path.parent.mkdir(parents=True, exist_ok=True)
            save_json(solution, sol_full_path)
        else:
            valid = False
            stop_status = "invalid"
            sol_rel_path = ""
    else:
        # Aucune solution produite : on écrit le rapport d'erreur
        err_report = {
            "valid": False,
            "errors": [error_detail or f"Aucune solution produite (statut: {stop_status})"],
            "metrics": None,
        }
        save_json(err_report, val_full_path)
        sol_rel_path = ""

    # Construction de la ligne de résultat
    row = {
        "instance_id": instance_id,
        "method": method,
        "seed": seed,
        "build_seconds": f"{build_seconds:.4f}",
        "search_seconds": f"{search_seconds:.4f}",
        "total_seconds": f"{total_seconds:.4f}",
        "first_feasible_seconds": f"{first_feasible_seconds:.4f}" if isinstance(first_feasible_seconds, float) else "",
        "stop_status": stop_status,
        "valid": str(valid),
        "teacher_presence_days": metrics["teacher_presence_days"] if metrics else "",
        "teacher_idle_slots": metrics["teacher_idle_slots"] if metrics else "",
        "teacher_load_range": metrics["teacher_load_range"] if metrics else "",
        "supervisor_group_breaks": metrics["supervisor_group_breaks"] if metrics else "",
        "distinct_jury_pairs": metrics["distinct_jury_pairs"] if metrics else "",
        "solution_file": sol_rel_path if valid else "",
        "validation_file": val_rel_path,
    }

    # Écriture dans runs.csv
    with open(runs_csv, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=RUN_HEADERS)
        writer.writerow(row)

    # Écriture dans run_manifest.csv
    cmd = command_str or (
        f"run_one.py --instance {inst_path.name} --method {method} --seed {seed}"
        + (f" --run-tag {run_tag}" if run_tag else "")
    )
    manifest_row = {
        "run_id": run_id,
        "machine": (config or {}).get("campaign_host") or socket.gethostname(),
        "git_commit": _git_commit(),
        "config_hash": _config_hash(config),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "command": cmd,
    }
    with open(manifest_csv, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_HEADERS)
        writer.writerow(manifest_row)

    return row


def run_campaign(
    config: dict,
    methods: list[str] | None = None,
    seeds: list[int] | None = None,
    time_limit_s: float | None = None,
    runs_csv_path: Path | None = None,
    manifest_csv_path: Path | None = None,
    run_tag: str | None = None,
    results_root: str | None = None,
    instance_paths: list[Path] | None = None,
) -> list[dict]:
    """Boucler instances × méthodes × graines avec reprise idempotente."""
    run_tag = run_tag or config.get("run_tag")
    results_root = results_root or config.get("results_root") or "results"
    runs_csv = runs_csv_path or RUNS_CSV_PATH
    manifest_csv = manifest_csv_path or MANIFEST_CSV_PATH

    _ensure_file_with_header(runs_csv, RUN_HEADERS)
    _ensure_file_with_header(manifest_csv, MANIFEST_HEADERS)

    # Déterminer les méthodes et graines
    target_methods = methods or config.get("methods", ["greedy", "lns"])
    configured_seeds = seeds or config.get("seeds", [0, 1, 2, 3, 4])
    budget = time_limit_s if time_limit_s is not None else float(config.get("time_limit_s", 60.0))

    # Trouver les instances
    data_dir = REPO_ROOT / "data"
    selected_paths = list(instance_paths) if instance_paths is not None else []
    if not selected_paths:
        manifest_path = data_dir / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as f:
                mdata = json.load(f)
                # Manifeste v4 : clé "file" contenant "data/<nom>.json".
                # On la gère en plus de "filename" pour ne pas dépendre de la
                # coïncidence instance_id == nom de fichier.
                for entry in mdata.get("instances", []):
                    fname = entry.get("filename")
                    if not fname:
                        raw = entry.get("file")
                        fname = Path(raw).name if raw else f"{entry['instance_id']}.json"
                    ipath = data_dir / fname
                    if ipath.exists():
                        selected_paths.append(ipath)
        if not selected_paths:
            selected_paths = sorted(data_dir.glob("*.json"))
    instance_paths = selected_paths

    results = []
    for ipath in instance_paths:
        from src.io import load_instance
        try:
            inst = load_instance(ipath)
            iid = inst.get("instance_id", ipath.stem)
        except Exception:
            iid = ipath.stem

        for method in target_methods:
            # Pour greedy (déterministe), une seule exécution (seed=0)
            cur_seeds = [0] if method == "greedy" else configured_seeds

            for s in cur_seeds:
                if is_run_already_recorded(runs_csv, iid, method, s):
                    print(f"[REPRISE] Déjà consigné : instance={iid} method={method} seed={s} -> ignoré")
                    continue

                print(f"[RUN] instance={iid} method={method} seed={s} (budget={budget}s)")
                cmd_str = (
                    f"run_campaign --instance {ipath.name} --method {method} --seed {s}"
                    + (f" --run-tag {run_tag}" if run_tag else "")
                )
                row = run_one(
                    instance_path=ipath,
                    method=method,
                    seed=s,
                    config=config,
                    time_limit_s=budget,
                    runs_csv_path=runs_csv,
                    manifest_csv_path=manifest_csv,
                    command_str=cmd_str,
                    run_tag=run_tag,
                    results_root=results_root,
                )
                results.append(row)

    return results
