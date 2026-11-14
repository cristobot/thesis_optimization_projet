import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.local_search import solve_lns_with_stats

flags = [a for a in sys.argv[1:] if a.startswith("--")]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
name = args[0] if args else "large_01"
if "--nostruct" in flags:  # mesure uniquement, jamais à commiter
    import src.feasibility as feas
    feas._structure_errors = lambda m, s: []
instance = json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))
config = json.loads((ROOT / "configs" / "default.json").read_text(encoding="utf-8"))
config.setdefault("lns", {}).pop("max_iterations", None)
if len(args) > 1:  # ex. : python scripts/probe_lns.py large_01 tuning-03
    tuning = json.loads((ROOT / "configs" / "tuning.json").read_text(encoding="utf-8"))
    profile = next(r for r in tuning["tuning_runs"] if r["id"] == args[1])
    config["lns"].update(profile["lns"])
    config["lns"].pop("max_iterations", None)

TIME = 20
if "--fixed" in flags:  # trajectoire déterministe, pour comparer des temps
    config["lns"]["max_iterations"] = 1500
    TIME = 600
    
_sol, s = solve_lns_with_stats(instance, seed=0, time_limit_s=TIME, config=config)
print("iterations/s :", round(s["iterations"] / s["elapsed_seconds"], 1))
print("acceptées    :", s["accepted"], "/", s["iterations"])
print("améliorations:", s["improved"])
print("stop         :", s["stop_reason"])
print("initial      :", s["initial_metrics"])
print("final oracle :", s["best_metrics_oracle"])
print("opérateurs   :", {k: f"{s['operator_successes'][k]}/{s['operator_attempts'][k]}"
                         for k in s["operator_attempts"]})
print("temps (s)   :", s["elapsed_seconds"])