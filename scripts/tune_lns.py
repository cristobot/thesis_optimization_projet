import csv, json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.local_search import solve_lns_with_stats

args = sys.argv[1:]

def opt(flag, default):
    return args[args.index(flag) + 1] if flag in args else default

TIME_LIMIT = float(opt("--time", 20))
override = opt("--instances", None)
seed_override = opt("--seeds", None)
# P1 (16/11) : les sondes de ponderation utilisent le prefixe "probe-" ;
# le filtre les accepte en plus des profils "tuning-" (comportement par defaut inchange).
profiles = [a for a in args if a.startswith(("tuning-", "probe-"))] or ["tuning-03", "tuning-04", "tuning-05"]
tuning = json.loads((ROOT / "configs" / "tuning.json").read_text(encoding="utf-8"))
base = json.loads((ROOT / "configs" / "default.json").read_text(encoding="utf-8"))
out_dir = ROOT / "results" / "tuning"
out_dir.mkdir(parents=True, exist_ok=True)

rows = []
for pid in profiles:
    profile = next(r for r in tuning["tuning_runs"] if r["id"] == pid)
    config = json.loads(json.dumps(base))
    config.setdefault("lns", {}).update(profile["lns"])
    config["lns"].pop("max_iterations", None)
    if "objective" in profile:
        config["objective"] = profile["objective"]
    for name in (override.split(",") if override else profile["instances"]):
        instance = json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))
        scores = []
        for seed in ([int(x) for x in seed_override.split(",")] if seed_override else profile["seeds"]):
            _sol, st = solve_lns_with_stats(instance, seed, TIME_LIMIT, config)
            scores.append(st["best_score"])
            m = st["best_metrics_oracle"]
            rows.append({
                "profile": pid, "instance": name, "seed": seed,
                "iterations": st["iterations"], "accepted": st["accepted"],
                "improved": st["improved"], "best_score": st["best_score"],
                **{k: m[k] for k in ("teacher_presence_days", "teacher_idle_slots",
                                     "teacher_load_range", "supervisor_group_breaks",
                                     "distinct_jury_pairs")},
            })
        print(pid, name, "score médian", round(statistics.median(scores), 4),
              "min", round(min(scores), 4), "max", round(max(scores), 4), flush=True)

out_file = out_dir / f"tuning_{int(TIME_LIMIT)}s_{'_'.join(profiles)}.csv"
with open(out_file, "w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)