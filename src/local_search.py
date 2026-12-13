"""Méthode d'optimisation : LNS / recuit simulé avec réparation gloutonne (P4).

Pourquoi cette famille : les 30 instances sont réputées faisables ; la LNS
(Large Neighborhood Search) détruit une petite part d'un planning valide puis le
répare via le GLOUTON de référence — faisabilité mieux maîtrisée que par des
pénalités seules, réutilisation directe de P3, bonnes performances sur les
grandes instances dans un budget de 60 s.

Implémentation :
- état  : couple de jury par étudiant + planning complet (continuité garantie) ;
- destroy : retrait aléatoire ou ciblé (tranche jour) de 5–15 % des étudiants,
  piloté par la graine ; ``repair`` réinsère via ``src.greedy`` (pas de copie) ;
- voisinages : déplacer un créneau, changer la salle d'une finale, changer le
  couple de jury d'un étudiant, permuter les créneaux de deux étudiants ;
- acceptation : recuit simulé (température géométrique décroissante, rehausse
  lorsque la température plancher est atteinte) ;
- invariant  : la MEILLEURE solution valide trouvée est conservée toute la durée ;
- budget     : 60 s MURALES (construction + solution initiale + recherche),
  ``lns.max_iterations`` optionnel pour des essais déterministes bornés ;
- export     : uniquement des solutions valides (validateur), jamais un état de
  recherche intermédiaire.

Tout tirage aléatoire est créé explicitement via ``random.Random(seed)``.
CP-SAT est une option « go/no-go » séparée, pas cette méthode.
"""
from __future__ import annotations

import copy
import math
import random
import time

from src.cpsat import (
    available as cpsat_available,
    place_repaired_sessions,
    repair_subproblem,
)
from src.feasibility import (
    SCHEMA_VERSION,
    State,
    can_place,
    iter_placements,
    place,
    unplace,
)
from src.greedy import (
    MIN_REPAIR_ATTEMPTS,
    place_student,
    precompute_jury_options,
    repair_order,
    solve_greedy,
)
from src.metrics import compute_metrics
from src.model import FIN, PRE, build_model
from src.objective import is_better, score
from validator import validate_solution

OPERATORS = ("destroy_repair", "cpsat_repair", "relocate", "room", "jury", "swap")

DEFAULT_NEIGHBORHOODS = {
    "destroy_repair": 0.55,
    "cpsat_repair": 0.0,
    "relocate": 0.15,
    "room": 0.10,
    "jury": 0.10,
    "swap": 0.10,
}

DEFAULT_LNS = {
    "initial_temperature": 1.0,
    "final_temperature": 0.01,
    "cooling_rate": 0.995,
    "reheat_factor": 0.5,
    "destroy_fraction": [0.05, 0.10, 0.15],
    "targeted_destroy_probability": 0.25,
    "neighborhoods": DEFAULT_NEIGHBORHOODS,
}


# ---------------------------------------------------------------------------
# Lecture de configuration
# ---------------------------------------------------------------------------

def _lns_config(config: dict) -> dict:
    return (config or {}).get("lns", {}) or {}


def _greedy_config(config: dict) -> dict:
    return (config or {}).get("greedy", {}) or {}


def _as_float(config: dict, name: str, default: float) -> float:
    value = config.get(name, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"lns.{name} doit être un nombre, obtenu {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"lns.{name} doit être fini, obtenu {value!r}")
    return number


def _as_int_or_none(config: dict, name: str):
    value = config.get(name)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"lns.{name} doit être un entier ou null, obtenu {value!r}")
    if value < 0:
        raise ValueError(f"lns.{name} doit être >= 0, obtenu {value!r}")
    return value


def _destroy_fractions(config: dict) -> list[float]:
    raw = _lns_config(config).get("destroy_fraction", DEFAULT_LNS["destroy_fraction"])
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        raw = [raw]
    if not isinstance(raw, (list, tuple)) or not raw:
        raw = list(DEFAULT_LNS["destroy_fraction"])
    fractions = []
    for value in raw:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        value = float(value)
        if 0 < value <= 1:
            fractions.append(value)
    return fractions or list(DEFAULT_LNS["destroy_fraction"])


def _neighborhood_weights(config: dict) -> dict[str, float]:
    raw = _lns_config(config).get("neighborhoods", DEFAULT_NEIGHBORHOODS)
    if not isinstance(raw, dict):
        raise ValueError("lns.neighborhoods doit être un objet {opérateur: poids}")
    unknown = set(raw) - set(OPERATORS)
    if unknown:
        raise ValueError(f"lns.neighborhoods : opérateurs inconnus {sorted(unknown)}")
    weights: dict[str, float] = {}
    for name in OPERATORS:
        value = raw.get(name, 0.0)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"lns.neighborhoods[{name}] doit être un nombre")
        value = float(value)
        if value < 0 or not math.isfinite(value):
            raise ValueError(f"lns.neighborhoods[{name}] doit être fini et >= 0")
        weights[name] = value
    if sum(weights.values()) <= 0:
        weights = dict(DEFAULT_NEIGHBORHOODS)
    return weights


def _temperature_settings(config: dict) -> tuple[float, float, float, float]:
    cfg = _lns_config(config)
    initial = _as_float(cfg, "initial_temperature", DEFAULT_LNS["initial_temperature"])
    final = _as_float(cfg, "final_temperature", DEFAULT_LNS["final_temperature"])
    cooling = _as_float(cfg, "cooling_rate", DEFAULT_LNS["cooling_rate"])
    reheat = _as_float(cfg, "reheat_factor", DEFAULT_LNS["reheat_factor"])
    if initial <= 0:
        raise ValueError("lns.initial_temperature doit être > 0")
    if final <= 0:
        raise ValueError("lns.final_temperature doit être > 0")
    if not (0 < cooling < 1):
        raise ValueError("lns.cooling_rate doit être dans ]0, 1[")
    if not (0 < reheat <= 1):
        raise ValueError("lns.reheat_factor doit être dans ]0, 1]")
    return initial, final, cooling, reheat


# ---------------------------------------------------------------------------
# Utilitaires de solution / état
# ---------------------------------------------------------------------------

def _sorted_sessions(sessions) -> list[dict]:
    return sorted(
        (dict(session) for session in sessions),
        key=lambda s: (s["day"], s["slot"], s["student_id"], s["phase"]),
    )


def _solution_from_sessions(model, sessions: list[dict]) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "instance_id": model.instance_id,
        "sessions": _sorted_sessions(sessions),
    }


def _jury_map(sessions: list[dict]) -> dict[str, tuple[str, str]]:
    """Couple (président, examinateur) par étudiant, lu sur la pré-soutenance."""
    return {
        session["student_id"]: (session["president_id"], session["examiner_id"])
        for session in sessions
        if session["phase"] == PRE
    }


def _build_initial(instance: dict, config: dict) -> dict:
    """Solution initiale = glouton P3. Erreur explicite si P3 est bloquant."""
    try:
        return solve_greedy(instance, config)
    except RuntimeError as exc:  # RuntimeError du glouton, ou autre
        raise RuntimeError(
            "LNS: impossible de construire une solution initiale. "
            "Le glouton P3 a échoué ; fournir ``initial_solution``. "
            "Détail : " + str(exc)
        ) from exc


def _random_feasible_placement(state, model, student_id, phase, president,
                               examiner, rng: random.Random, limit: int = 64,
                               accept=None):
    """Échantillonne uniformément une position faisable (réservoir borné).

    ``accept`` filtre les positions (ex. changer de salle sans changer l'heure).
    Retourne un dict de séance ou ``None`` si aucune position ne convient.
    """
    reservoir: list[dict] = []
    seen = 0
    for session in iter_placements(state, student_id, phase, president, examiner):
        if accept is not None and not accept(session):
            continue
        seen += 1
        if len(reservoir) < limit:
            reservoir.append(session)
        else:
            index = rng.randrange(seen)
            if index < limit:
                reservoir[index] = session
    return rng.choice(reservoir) if reservoir else None


def _place_pair_random(state, model, student_id, pair, rng, phase_first, accept=None) -> bool:
    """Placer pré + finale avec le même couple, à des positions tirées au hasard."""
    president, examiner = pair
    if model.students[student_id].eligible_final:
        phases = [phase_first, FIN if phase_first == PRE else PRE]
    else:
        phases = [PRE]
    for phase in phases:
        session = _random_feasible_placement(
            state, model, student_id, phase, president, examiner, rng, accept=accept
        )
        if session is None:
            return False
        place(state, session)
    return True


# ---------------------------------------------------------------------------
# Opérateurs de voisinage (chaque opérateur travaille sur une COPIE)
# ---------------------------------------------------------------------------

def _repair_student(state, model, options, jury, student_id, rng,
                    phase_first, max_backtracks) -> bool:
    """Replacer UN étudiant en essayant d'abord son couple de jury précédent."""
    pairs = list(options.get(student_id, []))
    if not pairs:
        return False

    previous = jury.get(student_id)
    if previous is not None:
        if previous in pairs:
            pairs.remove(previous)
        pairs.insert(0, previous)
    else:
        rng.shuffle(pairs)

    placed = place_student(
        state,
        model,
        student_id,
        pairs,
        phase_first=phase_first,
        max_backtracks=max_backtracks,
    )
    if placed is None:
        return False
    first = placed[0]
    jury[student_id] = (first["president_id"], first["examiner_id"])
    return True


def _select_destroyed(current, model, rank, rng, config) -> list[str]:
    lns_cfg = _lns_config(config)
    fractions = _destroy_fractions(config)
    total = len(model.student_ids)

    fraction = rng.choice(fractions)
    count = min(total, max(1, int(round(total * fraction))))
    cap = lns_cfg.get("max_destroy_students")
    if isinstance(cap, int) and not isinstance(cap, bool) and cap >= 1:
        count = min(count, cap)
    targeted = rng.random() < _as_float(
        lns_cfg, "targeted_destroy_probability",
        DEFAULT_LNS["targeted_destroy_probability"],
    )
    destroyed = []
    if targeted and current.sessions:
        day = rng.choice(sorted({session["day"] for session in current.sessions.values()}))
        pool = sorted({
            session["student_id"]
            for session in current.sessions.values()
            if session["day"] == day
        })
        destroyed = rng.sample(pool, min(count, len(pool)))
    if len(destroyed) < count:
        already = set(destroyed)
        remaining = [sid for sid in model.student_ids if sid not in already]
        extra = rng.sample(remaining, min(count - len(destroyed), len(remaining)))
        destroyed.extend(extra)
    return destroyed


def _destroy_repair(current, model, options, jury, rank, rng, config) -> dict | None:
    """Détruire un sous-ensemble d'étudiants puis réparer avec le glouton P3."""
    candidate = current.copy()
    candidate_jury = dict(jury)
    destroyed = _select_destroyed(current, model, rank, rng, config)

    targeted_ids = set(destroyed)
    for session in list(candidate.sessions.values()):
        if session["student_id"] in targeted_ids:
            unplace(candidate, session)

    greedy_cfg = _greedy_config(config)
    phase_first = greedy_cfg.get("schedule_phase_first", "predefence")
    configured = int(greedy_cfg.get("max_backtracks_per_student", MIN_REPAIR_ATTEMPTS))
    max_backtracks = max(MIN_REPAIR_ATTEMPTS, configured)

    for student_id in sorted(destroyed, key=lambda sid: rank.get(sid, 0)):
        if not _repair_student(
            candidate, model, options, candidate_jury, student_id,
            rng, phase_first, max_backtracks,
        ):
            return None

    if not candidate.is_complete():
        return None
    return {"state": candidate, "jury": candidate_jury}


def _cpsat_repair(current, model, options, jury, rank, rng, config, deadline=None) -> dict | None:
    """Réparer un sous-problème avec CP-SAT, sous réserve du budget restant."""
    cpsat_cfg = config.get("cpsat", {}) or {}
    if not cpsat_cfg.get("enabled"):
        return None
    if not cpsat_available():
        raise RuntimeError("cpsat_repair demandé mais ortools n'est pas installé")

    sub_limit = float(cpsat_cfg.get("sub_time_limit_s", 2.0))
    if deadline is not None:
        sub_limit = min(sub_limit, max(0.0, deadline - time.perf_counter()))
    if sub_limit <= 0:
        return None

    destroyed = _select_destroyed(current, model, rank, rng, config)
    current_sessions = dict(current.sessions)
    candidate = current.copy()
    targeted_ids = set(destroyed)
    for session in list(candidate.sessions.values()):
        if session["student_id"] in targeted_ids:
            unplace(candidate, session)

    repaired = repair_subproblem(
        model=model,
        fixed_state=candidate,
        destroyed=destroyed,
        jury=jury,
        current_sessions=current_sessions,
        config=config,
        time_limit_s=sub_limit,
        seed=rng.randrange(1_000_000),
    )
    if repaired is None:
        return None
    sessions, optimal, _bound, chosen_jury = repaired
    try:
        place_repaired_sessions(candidate, sessions)
    except ValueError:
        return None
    if not candidate.is_complete():
        return None
    new_jury = dict(jury)
    new_jury.update(chosen_jury)
    return {"state": candidate, "jury": new_jury, "cpsat_optimal": optimal}


def _relocate(current, model, options, jury, rng, config) -> dict | None:
    """Déplacer un étudiant vers un nouveau créneau (jury inchangé)."""
    student_id = rng.choice(model.student_ids)
    pair = jury.get(student_id)
    if pair is None:
        return None
    candidate = current.copy()
    old_positions = set()
    for session in list(candidate.sessions.values()):
        if session["student_id"] == student_id:
            old_positions.add(
                (session["phase"], session["day"], session["slot"], session["room_id"])
            )
            unplace(candidate, session)
    greedy_cfg = _greedy_config(config)
    phase_first = greedy_cfg.get("schedule_phase_first", "predefence")

    def is_new_position(session):
        return (
            session["phase"], session["day"], session["slot"], session["room_id"]
        ) not in old_positions

    if not _place_pair_random(
        candidate, model, student_id, pair, rng, phase_first, accept=is_new_position
    ):
        return None
    if not candidate.is_complete():
        return None
    return {"state": candidate, "jury": dict(jury)}


def _change_room(current, model, options, jury, rng, config) -> dict | None:
    """Changer la salle d'une soutenance finale, à créneau et jury inchangés."""
    finals = [s for s in current.sessions.values() if s["phase"] == FIN]
    if not finals:
        return None
    session = rng.choice(finals)
    old_room = session["room_id"]
    candidate = current.copy()
    unplace(candidate, session)
    alternatives = []
    for room in model.room_ids:
        if room == old_room:
            continue
        proposal = dict(session)
        proposal["room_id"] = room
        if can_place(candidate, proposal):
            alternatives.append(proposal)
    if not alternatives:
        return None
    place(candidate, rng.choice(alternatives))
    if not candidate.is_complete():
        return None
    return {"state": candidate, "jury": dict(jury)}


def _change_jury(current, model, options, jury, rng, config) -> dict | None:
    """Changer le couple de jury d'un étudiant, à positions libres."""
    choices = [sid for sid in model.student_ids if len(options.get(sid, ())) > 1]
    if not choices:
        return None
    student_id = rng.choice(choices)
    previous = jury.get(student_id)
    pairs = [pair for pair in options[student_id] if pair != previous]
    if not pairs:
        return None
    rng.shuffle(pairs)
    if previous is not None:
        pairs.append(previous)

    candidate = current.copy()
    for session in list(candidate.sessions.values()):
        if session["student_id"] == student_id:
            unplace(candidate, session)

    greedy_cfg = _greedy_config(config)
    phase_first = greedy_cfg.get("schedule_phase_first", "predefence")
    configured = int(greedy_cfg.get("max_backtracks_per_student", MIN_REPAIR_ATTEMPTS))
    max_backtracks = max(MIN_REPAIR_ATTEMPTS, configured)
    placed = place_student(
        candidate, model, student_id, pairs,
        phase_first=phase_first,
        max_backtracks=max_backtracks,
    )
    if placed is None or not candidate.is_complete():
        return None
    candidate_jury = dict(jury)
    candidate_jury[student_id] = (placed[0]["president_id"], placed[0]["examiner_id"])
    return {"state": candidate, "jury": candidate_jury}


def _swap(current, model, options, jury, rng, config) -> dict | None:
    """Permuter les créneaux (et salles) de deux étudiants de même éligibilité."""
    by_eligibility: dict[bool, list[str]] = {True: [], False: []}
    for sid in model.student_ids:
        by_eligibility[model.students[sid].eligible_final].append(sid)
    group = by_eligibility[True] if len(by_eligibility[True]) >= 2 else by_eligibility[False]
    if len(group) < 2:
        return None
    first_id, second_id = rng.sample(group, 2)

    first_sessions = {s["phase"]: s for s in current.sessions.values()
                      if s["student_id"] == first_id}
    second_sessions = {s["phase"]: s for s in current.sessions.values()
                       if s["student_id"] == second_id}
    if set(first_sessions) != set(second_sessions) or not first_sessions:
        return None

    candidate = current.copy()
    for session in list(first_sessions.values()) + list(second_sessions.values()):
        unplace(candidate, session)

    proposals = []
    for phase in first_sessions:
        for source, own in ((first_sessions[phase], second_sessions[phase]),
                            (second_sessions[phase], first_sessions[phase])):
            proposal = {
                "student_id": own["student_id"],
                "phase": phase,
                "day": source["day"],
                "slot": source["slot"],
                "room_id": source["room_id"],
                "president_id": own["president_id"],
                "examiner_id": own["examiner_id"],
            }
            proposals.append(proposal)

    for proposal in proposals:
        if not can_place(candidate, proposal):
            return None
        place(candidate, proposal)
    if not candidate.is_complete():
        return None
    return {"state": candidate, "jury": dict(jury)}


def _apply_operator(name, current, model, options, jury, rank, rng, config, deadline=None):
    if name == "destroy_repair":
        return _destroy_repair(current, model, options, jury, rank, rng, config)
    if name == "cpsat_repair":
        return _cpsat_repair(current, model, options, jury, rank, rng, config, deadline)
    if name == "relocate":
        return _relocate(current, model, options, jury, rng, config)
    if name == "room":
        return _change_room(current, model, options, jury, rng, config)
    if name == "jury":
        return _change_jury(current, model, options, jury, rng, config)
    if name == "swap":
        return _swap(current, model, options, jury, rng, config)
    raise ValueError(f"opérateur inconnu : {name!r}")


# ---------------------------------------------------------------------------
# Recuit simulé
# ---------------------------------------------------------------------------

def _accept(candidate_score: float, current_score: float,
            temperature: float, rng: random.Random) -> bool:
    """Critère de Metropolis du recuit simulé (minimisation)."""
    if candidate_score <= current_score:
        return True
    if temperature <= 0:
        return False
    delta = (candidate_score - current_score) / temperature
    if delta > 700:  # exp(-700) ~ 1e-304 : évite l'underflow sans changer le verdict
        return False
    return rng.random() < math.exp(-delta)


def _cool(temperature: float, initial: float, final: float,
          cooling_rate: float, reheat_factor: float) -> float:
    """Refroidissement géométrique, avec rehausse quand le plancher est atteint."""
    temperature *= cooling_rate
    if temperature < final:
        temperature = min(initial, initial * reheat_factor)
    return temperature

def _temperature_at(progress: float, initial: float, final: float) -> float:
    """Décroissance géométrique selon la progression (0 -> 1), sans rehausse."""
    progress = min(1.0, max(0.0, progress))
    return initial * (final / initial) ** progress


# ---------------------------------------------------------------------------
# Boucle LNS
# ---------------------------------------------------------------------------

def solve_lns_with_stats(
    instance: dict,
    seed: int,
    time_limit_s: float,
    config: dict,
    initial_solution: dict | None = None,
) -> tuple[dict, dict]:
    """Exécuter la LNS et retourner (meilleure solution valide, statistiques)."""
    started = time.perf_counter()
    config = config or {}
    limit = float(time_limit_s) if time_limit_s is not None else float(
        config.get("time_limit_s", 60)
    )
    if limit <= 0:
        raise ValueError("time_limit_s doit être strictement positif")
    deadline = started + limit

    lns_cfg = _lns_config(config)
    max_iterations = _as_int_or_none(lns_cfg, "max_iterations")
    initial_temperature, final_temperature, cooling_rate, reheat_factor = (
        _temperature_settings(config)
    )
    weights = _neighborhood_weights(config)
    operator_names = list(weights)
    operator_weights = [weights[name] for name in operator_names]

    rng = random.Random(seed)
    model = build_model(instance)

    if initial_solution is None:
        initial_solution = _build_initial(instance, config)
    initial_solution = _solution_from_sessions(model, initial_solution["sessions"])

    initial_report = validate_solution(instance, initial_solution)
    if not initial_report["valid"]:
        raise RuntimeError(
            "LNS: la solution initiale est invalide : "
            + "; ".join(initial_report["errors"][:5])
        )
    # Temps écoulé jusqu'à la PREMIÈRE solution valide (construction initiale
    # + validation). Consommé par l'instrumentation de P5 (runs.csv) :
    # build_seconds = initial_seconds, first_feasible_seconds = initial_seconds.
    initial_seconds = time.perf_counter() - started

    reference = compute_metrics(instance, initial_solution["sessions"])
    current_state = State.from_solution(model, initial_solution)
    current_metrics = dict(reference)
    current_score = score(current_metrics, config, reference=reference)
    initial_score = current_score
    cpsat_config = dict(config)
    cpsat_config["_cpsat_reference"] = dict(reference)

    best_sessions = _sorted_sessions(initial_solution["sessions"])
    best_metrics = dict(current_metrics)
    best_score = current_score

    jury = _jury_map(best_sessions)
    options = precompute_jury_options(model)
    rank = {sid: index for index, sid in enumerate(repair_order(model))}

    # Les opérateurs relisent ``schedule_phase_first`` dans la config : une
    # seule source de vérité (règle inter-modules n°3 de docs/interfaces.md).

    temperature = initial_temperature
    iterations = 0
    accepted = 0
    improved = 0
    operator_attempts = {name: 0 for name in OPERATORS}
    operator_successes = {name: 0 for name in OPERATORS}
    cpsat_calls = 0
    cpsat_successes = 0
    cpsat_optimal = 0
    stop_reason = "iterations"

    while True:
        if max_iterations is not None and iterations >= max_iterations:
            stop_reason = "iterations"
            break
        if time.perf_counter() >= deadline:
            stop_reason = "timeout"
            break
        iterations += 1
        
        progress = (time.perf_counter() - started) / limit
        if max_iterations:
            progress = max(progress, iterations / max_iterations)
        temperature = _temperature_at(
            progress, initial_temperature, final_temperature
        )

        operator = rng.choices(operator_names, weights=operator_weights, k=1)[0]
        operator_attempts[operator] += 1
        result = _apply_operator(
            operator, current_state, model, options, jury, rank, rng, cpsat_config, deadline
        )
        if operator == "cpsat_repair":
            cpsat_calls += 1
        if result is None:
            temperature = _cool(
                temperature, initial_temperature, final_temperature,
                cooling_rate, reheat_factor,
            )
            continue
        operator_successes[operator] += 1
        if operator == "cpsat_repair":
            cpsat_successes += 1
            cpsat_optimal += int(bool(result.get("cpsat_optimal")))

        candidate_state = result["state"]
        candidate_jury = result["jury"]
        if not candidate_state.is_complete():
            temperature = _cool(
                temperature, initial_temperature, final_temperature,
                cooling_rate, reheat_factor,
            )
            continue

        candidate_metrics = candidate_state.metrics()
        candidate_score = score(candidate_metrics, config, reference=reference)

        if _accept(candidate_score, current_score, temperature, rng):
            current_state = candidate_state
            current_metrics = candidate_metrics
            current_score = candidate_score
            jury = candidate_jury
            accepted += 1

        if is_better(candidate_metrics, best_metrics, config, reference=reference):
            best_sessions = _sorted_sessions(candidate_state.sessions.values())
            best_metrics = dict(candidate_metrics)
            best_score = candidate_score
            improved += 1

        temperature = _cool(
            temperature, initial_temperature, final_temperature,
            cooling_rate, reheat_factor,
        )

    best_solution = _solution_from_sessions(model, best_sessions)
    best_report = validate_solution(instance, best_solution)
    if not best_report["valid"]:
        # Filet de sécurité : ne jamais retourner un planning invalide.
        fallback_report = validate_solution(instance, initial_solution)
        if not fallback_report["valid"]:
            raise RuntimeError(
                "LNS: ni la meilleure solution ni la solution initiale ne sont valides."
            )
        best_solution = initial_solution
        best_report = fallback_report
        best_metrics = dict(reference)
        best_score = initial_score

    elapsed = time.perf_counter() - started
    stats = {
        "instance_id": model.instance_id,
        "seed": seed,
        "iterations": iterations,
        "max_iterations": max_iterations,
        "accepted": accepted,
        "improved": improved,
        "stop_reason": stop_reason,
        "elapsed_seconds": round(elapsed, 6),
        "initial_seconds": round(initial_seconds, 6),
        "initial_metrics": dict(reference),
        "best_metrics_internal": dict(best_metrics),
        "best_metrics_oracle": dict(best_report["metrics"]),
        "initial_score": round(initial_score, 12),
        "best_score": round(best_score, 12),
        "temperature_final": round(temperature, 12),
        "operator_attempts": operator_attempts,
        "operator_successes": operator_successes,
        "cpsat_calls": cpsat_calls,
        "cpsat_successes": cpsat_successes,
        "cpsat_optimal": cpsat_optimal,
    }
    return best_solution, stats


def solve_lns(
    instance: dict,
    seed: int,
    time_limit_s: float,
    config: dict,
    initial_solution: dict | None = None,
) -> dict:
    """Améliorer une solution initiale par LNS / recuit dans un budget mural.

    Contract : retourne TOUJOURS une solution valide au sens du validateur,
    ou lève une erreur explicite. Aucun état de recherche intermédiaire n'est
    exporté.
    """
    solution, _stats = solve_lns_with_stats(
        instance,
        seed,
        time_limit_s,
        config,
        initial_solution=initial_solution,
    )
    return solution


def solve_lns_cpsat_with_stats(
    instance: dict,
    seed: int,
    time_limit_s: float,
    config: dict,
    initial_solution: dict | None = None,
) -> tuple[dict, dict]:
    """LNS/recuit avec un opérateur CP-SAT activé dans une configuration copiée."""
    hybrid_config = copy.deepcopy(config or {})
    cpsat_cfg = hybrid_config.setdefault("cpsat", {})
    cpsat_cfg["enabled"] = True
    cpsat_cfg.setdefault("sub_time_limit_s", 2.0)
    lns_cfg = hybrid_config.setdefault("lns", {})
    neighborhoods = dict(lns_cfg.get("neighborhoods") or DEFAULT_NEIGHBORHOODS)
    if neighborhoods.get("cpsat_repair", 0.0) <= 0:
        neighborhoods["cpsat_repair"] = float(cpsat_cfg.get("neighborhood_weight", 0.25))
    lns_cfg["neighborhoods"] = neighborhoods
    return solve_lns_with_stats(
        instance, seed, time_limit_s, hybrid_config, initial_solution=initial_solution
    )
