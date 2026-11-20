#!/usr/bin/env python3
"""Borne d'optimalite CP-SAT — EXPLORATOIRE, jamais officiel.

Rôle : mesurer A QUELLE DISTANCE les solutions greedy/LNS de la campagne
sont de l'optimum, sur les petites instances. Produit :
  1. une solution au format v4 (schema 4.0) -> validee par l'ORACLE
     (validator.validate_solution) AVANT tout usage ;
  2. les 5 metriques recalculees par src.metrics (double controle) ;
  3. un score officiel (src.objective.score, normalisation greedy) comparable
     a ceux de results/runs.csv ;
  4. une borne inferieure (best_objective_bound) quand le temps est ecoule
     sans preuve d'optimalite.

Le modele CP-SAT replique EXACTEMENT l'oracle (v4.0) :
  - exactement 1 pre-soutenance par etudiant, 1 finale ssi eligible ;
  - jour dans la periode de la phase ; dispo etudiant/enseignant/salle ;
  - binome (president, examinateur) unique par etudiant, partage pre/finale
    (continuite PAR CONSTRUCTION via une variable z[s,pair]) ;
  - roles eligibles + examinateur couvrant le domaine + encadrant exclu du
    jury pour les eligibles (replique de model.jury_candidates) ;
  - pas de chevauchement par enseignant (roles president/examinateur/encadrant
    confondus) ni par salle ; plafonds quotidiens enseignant et salle ;
  - les 5 criteres repliques de validator.compute_metrics, Y COMPRIS :
      * la participation de l'encadrant en finale (charge, presence, attente) ;
      * f4 = groupes par (encadrant, phase) POOLISES : pre = runs de creneaux
        consecutifs par (encadrant, jour), finales = suites contigues dans
        un flux (jour, salle) ; ruptures = somme(n_groupes - 1).

Périmètre : instance par instance, budget en secondes. Statut EXPLORATOIRE :
ecrit uniquement dans results/cpsat/, ne touche ni runs.csv ni la campagne ;
les methodes gelees restent greedy + LNS.

Usage :
  python scripts/cpsat_bound.py --instance small_01 --time 600
  python scripts/cpsat_bound.py --instance medium_01 --time 600 --verbose
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.model import build_model, PRE, FIN  # noqa: E402
from src.greedy import solve_greedy  # noqa: E402
from src.metrics import compute_metrics, METRIC_NAMES  # noqa: E402
from src.objective import score, weights_of  # noqa: E402
import validator as oracle  # noqa: E402

try:
    from ortools.sat.python import cp_model
except ImportError:  # pragma: no cover
    print("ortools manquant. Installer avec : pip install ortools", file=sys.stderr)
    sys.exit(2)

K = 10 ** 6  # echelle entiere de l'objectif (score_officiel * K)


# ---------------------------------------------------------------------------
# compatibilite API ortools (snake_case recent, CamelCase historique)
# ---------------------------------------------------------------------------
def _m(obj, snake, camel):
    """Renvoie la methode snake_case si presente, sinon l'equivalent CamelCase."""
    fn = getattr(obj, snake, None)
    return fn if fn is not None else getattr(obj, camel)


def _val(solver, var):
    """Valeur d'une variable dans la solution (toutes versions d'ortools)."""
    return _m(solver, "value", "Value")(var)


def _prop_or_call(solver, snake, camel):
    """Propriete (API recente) ou methode (API historique) -> valeur."""
    v = getattr(solver, snake, None)
    if v is None:
        return getattr(solver, camel)()
    return v() if callable(v) else v


def _bound(solver):
    """Meilleure borne inferieure (toutes versions d'ortools)."""
    return _prop_or_call(solver, "best_objective_bound", "BestObjectiveBound")


def _obj_value(solver):
    return _prop_or_call(solver, "objective_value", "ObjectiveValue")


def _solver_num_workers(params, n):
    try:
        params.num_workers = n
    except AttributeError:  # anciennes versions
        params.num_search_workers = n


# ---------------------------------------------------------------------------
# construction du modele
# ---------------------------------------------------------------------------
def build_cp_model(mv, instance, ref_metrics, config):
    """Construit le modele. mv = vue build_model ; ref = metriques greedy.

    Retourne (cp_model, V) avec V = dictionnaire de toutes les variables
    utiles a l'extraction et au controle.
    """
    mdl = cp_model.CpModel()
    nb = _m(mdl, "new_bool_var", "NewBoolVar")
    _new_int_var = _m(mdl, "new_int_var", "NewIntVar")

    def ni(name, lb, ub):  # wrapper : (nom, borne_basse, borne_haute) -> new_int_var(lb, ub, name)
        return _new_int_var(lb, ub, name)
    add, eq1 = _m(mdl, "add", "Add"), _m(mdl, "add_exactly_one", "AddExactlyOne")
    maxeq, mineq = _m(mdl, "add_max_equality", "AddMaxEquality"), _m(mdl, "add_min_equality", "AddMinEquality")

    teachers = mv.teachers
    rooms = mv.rooms
    students = mv.students
    tids, rids, sids = mv.teacher_ids, mv.room_ids, mv.student_ids
    nslots = mv.slots_per_day
    active_days = sorted(mv.pre_days | mv.final_days)
    n_sessions = mv.n_sessions

    y = {}        # (sid, phase, d, t) -> Bool : session au creneau
    z = {}        # (sid, pair) -> Bool : binome de l'etudiant
    r = {}        # (sid, d, t, room) -> Bool : finale dans la salle
    b = {}        # (sid, tch) -> Bool : tch dans le binome de sid
    w = {}        # (sid, phase, d, t, tch) -> Bool : participation president/exam
    occ = {}      # (tch, d, t) -> Bool : tch occupe (tout role confondu)
    occr = {}     # (room, d, t) -> Bool : salle occupeee
    present = {}  # (tch, d) -> Bool : tch present ce jour
    mid = {}      # (tch, d, t) -> Bool : creneau d'attente
    pb = {}       # (sup, d, t) -> Bool : pre d'un etudiant de sup au creneau
    pst = {}      # (sup, d, t) -> Bool : debut de run pre
    fb = {}       # (d, room, t, sup) -> Bool : finale de sup au creneau du flux
    fst = {}      # (d, room, t, sup) -> Bool : debut de groupe finale
    hpre = {}     # sup -> Bool : sup a au moins un run pre
    hfin = {}     # sup -> Bool : sup a au moins un groupe finale
    used = {}     # pair -> Bool : binome utilise

    sup_of = mv.supervisor_of
    sup_pre = {}   # sup -> [sid]
    sup_fin = {}   # sup -> [sid] (eligibles uniquement)
    for sid in sids:
        sup_pre.setdefault(sup_of[sid], []).append(sid)
        if students[sid].eligible_final:
            sup_fin.setdefault(sup_of[sid], []).append(sid)

    # -- 1. slots : dispo etudiant (+ dispo encadrant pour les finales) ------
    for sid in sids:
        st = students[sid]
        for phase in mv.phases_of(sid):
            slots = list(mv.slots_for(sid, phase))
            if phase == FIN:
                slots = [(d, t) for (d, t) in slots if (d, t) in teachers[st.supervisor].avail]
            if not slots:
                raise RuntimeError(
                    f"aucun creneau possible pour {sid}/{phase} "
                    "(l'instance est faisable cote greedy : bug de modelisation)")
            for (d, t) in slots:
                y[(sid, phase, d, t)] = nb(f"y_{sid}_{phase}_{d}_{t}")
            eq1([y[(sid, phase, d, t)] for (d, t) in slots])

    # -- 2. binomes : candidats repliques de model.jury_candidates -----------
    for sid in sids:
        cands = mv.jury_candidates(sid)
        if not cands:
            raise RuntimeError(f"aucun binome admissible pour {sid}")
        for pair in cands:
            z[(sid, pair)] = nb(f"z_{sid}_{pair[0]}_{pair[1]}")
        eq1([z[(sid, pair)] for pair in cands])
        cand_tch = sorted({t for pair in cands for t in pair})
        for tch in cand_tch:
            v = b[(sid, tch)] = nb(f"b_{sid}_{tch}")
            containing = [z[(sid, pair)] for pair in cands if tch in pair]
            for zz in containing:
                add(zz <= v)
            add(v <= sum(containing))

    # -- 3. salles pour les finales ------------------------------------------
    r_slot = {}   # (d, t, rid) -> [vars] ; r_sup : (d, t, rid, sup) -> [vars]
    r_sup = {}
    for (sid, phase, d, t) in [k for k in y if k[1] == FIN]:
        terms = []
        for rid in rids:
            if (d, t) not in rooms[rid].avail:
                continue
            v = r[(sid, d, t, rid)] = nb(f"r_{sid}_{d}_{t}_{rid}")
            terms.append(v)
            r_slot.setdefault((d, t, rid), []).append(v)
            r_sup.setdefault((d, t, rid, sup_of[sid]), []).append(v)
        if terms:
            add(sum(terms) == y[(sid, FIN, d, t)])
        else:
            # aucune salle dispo a ce creneau : la finale y est interdite
            add(y[(sid, FIN, d, t)] == 0)

    # -- 4. participations enseignant (president/examinateur + encadrant) ----
    w_slot = {}   # (d, t, tch) -> [vars]
    for (sid, phase, d, t) in sorted(y):
        yy = y[(sid, phase, d, t)]
        cand_tch = sorted({tc for pair in mv.jury_candidates(sid) for tc in pair})
        for tch in cand_tch:
            if (d, t) in teachers[tch].avail:
                v = w[(sid, phase, d, t, tch)] = nb(f"w_{sid}_{phase}_{d}_{t}_{tch}")
                w_slot.setdefault((d, t, tch), []).append(v)
                add(v <= b[(sid, tch)])
                add(v <= yy)
                add(v >= b[(sid, tch)] + yy - 1)
            else:
                # enseignant absent de ce creneau : un binome le contenant est interdit
                add(b[(sid, tch)] + yy <= 1)

    # occupation enseignant : w (roles) + y (encadrant en finale)
    for tch in tids:
        for d in active_days:
            for t in range(nslots):
                terms = list(w_slot.get((d, t, tch), []))
                terms += [y[(s, FIN, d, t)] for s in sup_fin.get(tch, []) if (s, FIN, d, t) in y]
                v = occ[(tch, d, t)] = nb(f"occ_{tch}_{d}_{t}")
                add(v == sum(terms))  # Bool == somme : force somme <= 1 (pas de chevauchement)
            add(sum(occ[(tch, d, t)] for t in range(nslots)) <= teachers[tch].cap)

    # occupation salles
    for rid in rids:
        for d in mv.final_days:
            for t in range(nslots):
                terms = r_slot.get((d, t, rid), [])
                if not terms:
                    continue
                v = occr[(rid, d, t)] = nb(f"occr_{rid}_{d}_{t}")
                add(v == sum(terms))
            add(sum(occr[(rid, d, t)] for t in range(nslots) if (rid, d, t) in occr)
                <= rooms[rid].cap)

    # -- 5. f1 : jours de presence -------------------------------------------
    for tch in tids:
        for d in active_days:
            v = present[(tch, d)] = nb(f"pres_{tch}_{d}")
            for t in range(nslots):
                add(occ[(tch, d, t)] <= v)
            add(v <= sum(occ[(tch, d, t)] for t in range(nslots)))
    f1 = ni("f1", 0, len(tids) * len(active_days))
    add(f1 == sum(present.values()))

    # -- 6. f2 : creneaux d'attente (trous entre 1re et derniere seance) ------
    for tch in tids:
        for d in active_days:
            for t in range(1, nslots - 1):
                occs_before = [occ[(tch, d, u)] for u in range(t)]
                occs_after = [occ[(tch, d, u)] for u in range(t + 1, nslots)]
                bef, aft = nb(f"bef_{tch}_{d}_{t}"), nb(f"aft_{tch}_{d}_{t}")
                for ov in occs_before:
                    add(ov <= bef)
                add(bef <= sum(occs_before))
                for ov in occs_after:
                    add(ov <= aft)
                add(aft <= sum(occs_after))
                v = mid[(tch, d, t)] = nb(f"mid_{tch}_{d}_{t}")
                add(v <= 1 - occ[(tch, d, t)])
                add(v <= bef)
                add(v <= aft)
                add(v >= (1 - occ[(tch, d, t)]) + bef + aft - 2)
    f2 = ni("f2", 0, len(tids) * len(active_days) * nslots)
    add(f2 == sum(mid.values()))

    # -- 7. f3 : ecart de charge (max - min sur TOUS les enseignants) ---------
    loads = {}
    for tch in tids:
        v = loads[tch] = ni(f"load_{tch}", 0, n_sessions)
        add(v == sum(occ[(tch, d, t)] for d in active_days for t in range(nslots)))
    maxl = ni("maxload", 0, n_sessions)
    minl = ni("minload", 0, n_sessions)
    maxeq(maxl, [loads[tch] for tch in tids])
    mineq(minl, [loads[tch] for tch in tids])
    f3 = ni("f3", 0, n_sessions)
    add(f3 == maxl - minl)

    # -- 8. f4 : ruptures de groupes (replique exacte de l'oracle) ------------
    # pre : runs de creneaux consecutifs par (encadrant, jour), puis poolises
    pre_terms = {}
    for sup, lst in sup_pre.items():
        terms_sup = []
        for d in mv.pre_days:
            for t in range(nslots):
                terms = [y[(s, PRE, d, t)] for s in lst if (s, PRE, d, t) in y]
                if not terms:
                    continue
                v = pb[(sup, d, t)] = nb(f"pb_{sup}_{d}_{t}")
                for yy in terms:
                    add(yy <= v)
                add(v <= sum(terms))
                if t == 0:
                    terms_sup.append(v)  # premier creneau : toujours un debut de run
                else:
                    s_ = pst[(sup, d, t)] = nb(f"pst_{sup}_{d}_{t}")
                    add(s_ <= v)
                    if (sup, d, t - 1) in pb:
                        add(s_ <= 1 - pb[(sup, d, t - 1)])
                        add(s_ >= v - pb[(sup, d, t - 1)])
                    else:
                        add(s_ >= v)
                    terms_sup.append(s_)
        if terms_sup:
            pre_terms[sup] = terms_sup
    # finales : suites contigues par flux (jour, salle), puis poolises
    fin_terms = {}
    for (d, t, rid, sup) in sorted(r_sup):
        terms = r_sup[(d, t, rid, sup)]
        v = fb[(d, rid, t, sup)] = nb(f"fb_{d}_{rid}_{t}_{sup}")
        add(v == sum(terms))  # au plus une seance par (flux, creneau) -> exact
        if sup not in fin_terms:
            fin_terms[sup] = []
        if t == 0:
            fin_terms[sup].append(v)
        else:
            s_ = fst[(d, rid, t, sup)] = nb(f"fst_{d}_{rid}_{t}_{sup}")
            add(s_ <= v)
            if (d, rid, t - 1, sup) in fb:
                add(s_ <= 1 - fb[(d, rid, t - 1, sup)])
                add(s_ >= v - fb[(d, rid, t - 1, sup)])
            else:
                add(s_ >= v)
            fin_terms[sup].append(s_)
    f4_expr = 0
    for sup, terms in pre_terms.items():
        h = hpre[sup] = nb(f"hp_{sup}")
        for v in terms:
            add(v <= h)
        add(h <= sum(terms))
        f4_expr = f4_expr + sum(terms) - h
    for sup, terms in fin_terms.items():
        h = hfin[sup] = nb(f"hf_{sup}")
        for v in terms:
            add(v <= h)
        add(h <= sum(terms))
        f4_expr = f4_expr + sum(terms) - h
    f4 = ni("f4", 0, 2 * n_sessions)
    add(f4 == f4_expr)

    # -- 9. f5 : binomes distincts (comptes sur les pre-soutenances) ----------
    pairs_universe = sorted({pair for sid in sids for pair in mv.jury_candidates(sid)})
    for pair in pairs_universe:
        v = used[pair] = nb(f"u_{pair[0]}_{pair[1]}")
        zs = [z[(sid, pair)] for sid in sids if (sid, pair) in z]
        for zz in zs:
            add(zz <= v)
        add(v <= sum(zs))
    f5 = ni("f5", 0, len(pairs_universe))
    add(f5 == sum(used.values()))

    # -- 10. objectif : somme ponderee normalisee (meme formule que le sujet) -
    weights = weights_of(config)
    floor = float(config.get("objective", {}).get("normalization_floor", 1))
    fvars = {
        "teacher_presence_days": f1,
        "teacher_idle_slots": f2,
        "teacher_load_range": f3,
        "supervisor_group_breaks": f4,
        "distinct_jury_pairs": f5,
    }
    coeffs, obj_terms = {}, []
    for name in METRIC_NAMES:
        norm = max(floor, float(ref_metrics.get(name, 0)))
        c = round(K * weights[name] / norm)
        coeffs[name] = c
        obj_terms.append(c * fvars[name])
    _m(mdl, "minimize", "Minimize")(sum(obj_terms))

    V = {"y": y, "z": z, "r": r, "f": fvars, "coeffs": coeffs, "K": K}
    return mdl, V


# ---------------------------------------------------------------------------
# extraction
# ---------------------------------------------------------------------------
def extract_solution(mv, solver, V):
    """Reconstruit la solution v4 depuis les variables CP-SAT."""
    pair_of = {}
    for (sid, pair), zv in V["z"].items():
        if _val(solver, zv):
            pair_of[sid] = pair
    room_of = {}
    for (sid, d, t, rid), rv in V["r"].items():
        if _val(solver, rv):
            room_of[(sid, d, t)] = rid
    sessions = []
    for (sid, phase, d, t) in sorted(V["y"]):
        if not _val(solver, V["y"][(sid, phase, d, t)]):
            continue
        pair = pair_of.get(sid)
        if pair is None:
            raise RuntimeError(f"pas de binome pour {sid}")
        room = None
        if phase == FIN:
            room = room_of.get((sid, d, t))
            if room is None:
                raise RuntimeError(f"pas de salle pour la finale de {sid}")
        sessions.append({
            "student_id": sid, "phase": phase, "day": d, "slot": t,
            "room_id": room, "president_id": pair[0], "examiner_id": pair[1],
        })
    return {"schema_version": "4.0", "instance_id": mv.instance_id, "sessions": sessions}


def lns_scores_from_runs(runs_csv, instance_id, config, ref_metrics):
    """Scores LNS de la campagne (recalculs depuis les metriques du CSV)."""
    rows = []
    with open(runs_csv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["instance_id"] != instance_id or row["method"] != "lns" or row["valid"] != "True":
                continue
            metr = {name: int(row[name]) for name in METRIC_NAMES}
            rows.append(score(metr, config, reference=ref_metrics))
    return rows


# ---------------------------------------------------------------------------
# programme principal
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Borne d'optimalite CP-SAT (EXPLORATOIRE)")
    ap.add_argument("--instance", default="small_01")
    ap.add_argument("--time", type=float, default=600.0, help="budget solveur en secondes")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4))
    ap.add_argument("--config", default=str(ROOT / "configs" / "final.json"))
    ap.add_argument("--runs-csv", default=str(ROOT / "results" / "runs.csv"))
    ap.add_argument("--out", default=str(ROOT / "results" / "cpsat"))
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    instance = json.loads((ROOT / "data" / f"{args.instance}.json").read_text(encoding="utf-8"))
    if oracle.validate_instance(instance):
        print("instance invalide selon l'oracle : abandon", file=sys.stderr)
        return 2
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    mv = build_model(instance)

    # reference gloutonne (normalisation officielle) + garde-fou de coherence
    greedy_sol = solve_greedy(instance, config)
    greedy_metrics = compute_metrics(instance, greedy_sol["sessions"])
    greedy_vec = tuple(greedy_metrics[k] for k in METRIC_NAMES)
    print(f"[ref] greedy metrics = {greedy_vec}")

    with open(args.runs_csv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["instance_id"] == args.instance and row["method"] == "greedy":
                camp = tuple(int(row[k]) for k in METRIC_NAMES)
                if camp != greedy_vec:
                    print(f"[WARN] metriques greedy != campagne : {greedy_vec} vs {camp}")
                break

    greedy_score = score(greedy_metrics, config, reference=greedy_metrics)
    lns_rows = lns_scores_from_runs(args.runs_csv, args.instance, config, greedy_metrics)
    lns_best = min(lns_rows) if lns_rows else None
    lns_med = statistics.median(lns_rows) if lns_rows else None
    if lns_rows:
        print(f"[ref] greedy score = {greedy_score:.6f} | LNS campagne : "
              f"mediane={lns_med:.6f} meilleure={lns_best:.6f}")
    else:
        print(f"[ref] greedy score = {greedy_score:.6f} | LNS campagne : aucune ligne valide")

    # modele
    mdl, V = build_cp_model(mv, instance, greedy_metrics, config)
    build_s = time.perf_counter() - t0
    print(f"[build] modele construit en {build_s:.1f}s")

    # warm start : le planning greedy comme point de depart.
    # NB : z est partagee entre pre et finale (continuite par construction) ->
    # deduplication OBLIGATOIRE : hint double => MODEL_INVALID cote solveur.
    add_hint = _m(mdl, "add_hint", "AddHint")
    hinted = set()

    def _hint(var, value=1):
        name = getattr(var, "name", None)
        if name is None:
            name = var.Name()
        if name not in hinted:
            hinted.add(name)
            add_hint(var, value)

    for s in greedy_sol["sessions"]:
        sid, phase, d, t = s["student_id"], s["phase"], s["day"], s["slot"]
        if (sid, phase, d, t) in V["y"]:
            _hint(V["y"][(sid, phase, d, t)])
        pair = (s["president_id"], s["examiner_id"])
        if (sid, pair) in V["z"]:
            _hint(V["z"][(sid, pair)])
        if phase == FIN and s["room_id"] and (sid, d, t, s["room_id"]) in V["r"]:
            _hint(V["r"][(sid, d, t, s["room_id"])])

    # resolution
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(args.time)
    _solver_num_workers(solver.parameters, args.workers)
    solver.parameters.random_seed = 0
    if args.verbose:
        try:
            solver.parameters.log_search_progress = True
        except AttributeError:
            pass
    status = solver.solve(mdl)
    solve_s = _prop_or_call(solver, "wall_time", "WallTime")

    name = _m(solver, "status_name", "StatusName")(status)
    print(f"[solve] statut={name} en {solve_s:.1f}s")
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("pas de solution : rien n'est ecrit (le modele ne remplace jamais la campagne)")
        return 1

    # extraction + filet de securite : oracle PUIS src.metrics
    solution = extract_solution(mv, solver, V)
    check = oracle.validate_solution(instance, solution)
    if not check["valid"]:
        print("[ERREUR] solution CP-SAT rejettee par l'oracle :")
        for e in check["errors"][:10]:
            print("  -", e)
        (out_dir / f"{args.instance}.cpsat.rejected.json").write_text(
            json.dumps({"solution": solution, "errors": check["errors"]},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        return 1
    metrics = compute_metrics(instance, solution["sessions"])
    vec = tuple(metrics[k] for k in METRIC_NAMES)
    oracle_vec = tuple(check["metrics"][k] for k in METRIC_NAMES)
    if vec != oracle_vec:
        print(f"[ERREUR] divergence src.metrics vs oracle : {vec} vs {oracle_vec}")
        return 1
    fvals = {k: _val(solver, V["f"][k]) for k in METRIC_NAMES}
    if tuple(fvals[k] for k in METRIC_NAMES) != vec:
        print(f"[WARN] objectifs CP-SAT != metriques : "
              f"{tuple(fvals[k] for k in METRIC_NAMES)} vs {vec}")
    print(f"[ctrl] metriques = {vec}")

    cpsat_score = score(metrics, config, reference=greedy_metrics)
    bound = _bound(solver)
    bound_score = bound / K if bound is not None else None
    obj_score = _obj_value(solver)

    # ecriture (results/cpsat/ uniquement)
    (out_dir / f"{args.instance}.cpsat.solution.json").write_text(
        json.dumps(solution, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / f"{args.instance}.cpsat.validation.json").write_text(
        json.dumps(check, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {
        "status": "EXPLORATOIRE - jamais officiel ; methodes gelees = greedy + LNS",
        "instance": args.instance,
        "solver_status": name,
        "time_budget_s": args.time,
        "build_seconds": round(build_s, 3),
        "solve_seconds": round(float(solve_s), 3),
        "workers": args.workers,
        "seed": 0,
        "optimal_proved": status == cp_model.OPTIMAL,
        "cpsat_objective_scaled": obj_score,
        "cpsat_score_recomputed": round(cpsat_score, 9),
        "best_bound_score": round(bound_score, 9) if bound_score is not None else None,
        "metrics": dict(zip(METRIC_NAMES, vec)),
        "greedy_metrics": dict(zip(METRIC_NAMES, greedy_vec)),
        "greedy_score": round(greedy_score, 9),
        "lns_campaign_median": round(lns_med, 9) if lns_med is not None else None,
        "lns_campaign_best": round(lns_best, 9) if lns_best is not None else None,
        "objective_weights_scaled": V["coeffs"],
        "gap_lns_best_vs_bound_pct": (
            round(100 * (lns_best - bound_score) / bound_score, 3)
            # le gap vs borne n'a de sens que si l'OPTIMALITE est prouvee ;
            # avec une borne partielle il serait surestime (borne trop faible)
            if status == cp_model.OPTIMAL and lns_best is not None and bound_score > 0 else None),
        "gap_lns_best_vs_cpsat_pct": (
            round(100 * (lns_best - cpsat_score) / cpsat_score, 3)
            if lns_best is not None and cpsat_score > 0 else None),
    }
    (out_dir / f"{args.instance}.cpsat.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("-" * 64)
    print(f"score greedy (campagne)         : {greedy_score:.6f}")
    if lns_best is not None:
        print(f"score LNS campagne (meilleur)   : {lns_best:.6f}")
    print(f"score CP-SAT (revalide oracle)  : {cpsat_score:.6f}")
    if bound_score is not None and bound_score > 0:
        print(f"borne inferieure CP-SAT         : {bound_score:.6f}"
              + ("  (OPTIMALITE PROUVEE)" if status == cp_model.OPTIMAL else "  (borne partielle)"))
    if lns_best is not None and bound_score is not None and bound_score > 0:
        if status == cp_model.OPTIMAL:
            print(f"distance LNS -> optimum         : {(lns_best - bound_score) / bound_score * 100:.2f} %")
        else:
            print("borne partielle : trop faible pour situer l'ecart exact a l'optimum "
                  "(gap LNS/borne non significatif)")
    if lns_best is not None and cpsat_score > 0:
        print(f"distance LNS -> solution CP-SAT : {(lns_best - cpsat_score) / cpsat_score * 100:.2f} %")
    print(f"sortie : {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
