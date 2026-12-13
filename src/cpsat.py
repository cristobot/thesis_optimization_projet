"""Prototype CP-SAT utilisé comme opérateur de réparation dans la LNS."""
from __future__ import annotations

from collections import defaultdict

try:
    from ortools.sat.python import cp_model
except ImportError:
    cp_model = None

from src.feasibility import place
from src.metrics import METRIC_NAMES, participants
from src.model import FIN, PRE

PRESENCE = "teacher_presence_days"
IDLE = "teacher_idle_slots"
LOAD_RANGE = "teacher_load_range"
BREAKS = "supervisor_group_breaks"
PAIRS = "distinct_jury_pairs"
SCALE = 10_000


def available() -> bool:
    return cp_model is not None


def _number(value, default):
    if value is None:
        return float(default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"cpsat: nombre invalide {value!r}")
    return float(value)


def _indicator(solver, variables, name, fixed=False):
    if fixed:
        return 1
    variables = list(variables)
    if not variables:
        return None
    indicator = solver.NewBoolVar(name)
    for variable in variables:
        solver.Add(indicator >= variable)
    solver.Add(indicator <= sum(variables))
    return indicator


def _start(solver, current, previous, name):
    if isinstance(current, int) and current == 0:
        return 0
    if isinstance(previous, int) and previous == 1:
        return 0
    if isinstance(previous, int) and previous == 0:
        return current
    start = solver.NewBoolVar(name)
    solver.Add(start <= current)
    solver.Add(start <= 1 - previous)
    solver.Add(start >= current - previous)
    return start


def _coefficients(config):
    objective_cfg = config.get("objective", {}) or {}
    cpsat_cfg = config.get("cpsat", {}) or {}
    source = cpsat_cfg.get("objective") or objective_cfg.get("weights") or {}
    official_weights = objective_cfg.get("weights") or {}
    reference = config.get("_cpsat_reference") or cpsat_cfg.get("reference") or {}
    floor = max(1.0, _number(objective_cfg.get("normalization_floor", 1), 1))
    coefficients = {}
    for metric in METRIC_NAMES:
        weight = _number(
            source.get(metric, official_weights.get(metric, 0)),
            official_weights.get(metric, 0),
        )
        denominator = max(floor, _number(reference.get(metric, 0), 0))
        coefficient = int(round(weight / denominator * SCALE)) if weight > 0 else 0
        if weight > 0 and coefficient == 0:
            coefficient = 1
        coefficients[metric] = coefficient
    return coefficients


def build_variables(model, fixed_state, destroyed, jury, config):
    solver = cp_model.CpModel()
    cpsat_cfg = config.get("cpsat", {}) or {}
    coefficients = _coefficients(config)

    fixed_teacher_slots = defaultdict(set)
    fixed_pre_slots = defaultdict(set)
    fixed_final_supervisors = {}
    fixed_pairs = set()
    for session in fixed_state.sessions.values():
        day = session["day"]
        slot = session["slot"]
        supervisor = model.supervisor_of[session["student_id"]]
        for teacher in participants(session, model.supervisor_of):
            fixed_teacher_slots[(teacher, day)].add(slot)
        if session["phase"] == PRE:
            pair = (session["president_id"], session["examiner_id"])
            fixed_pairs.add(pair)
            fixed_pre_slots[(supervisor, day)].add(slot)
        else:
            fixed_final_supervisors[(day, session["room_id"], slot)] = supervisor

    pair_choices = {}
    for sid in destroyed:
        admissible = set(model.jury_candidates(sid))
        current_pair = jury.get(sid)
        candidate_pairs = admissible & (fixed_pairs | {current_pair})
        if not candidate_pairs:
            candidate_pairs = admissible
        choices = []
        for president, examiner in sorted(candidate_pairs):
            variable = solver.NewBoolVar(f"pair_{sid}_{president}_{examiner}")
            choices.append(((president, examiner), variable))
        if not choices:
            return None
        solver.Add(sum(variable for _pair, variable in choices) == 1)
        pair_choices[sid] = choices

    placements = {}
    variable_by_key = {}
    load_candidates = {teacher: [] for teacher in model.teacher_ids}
    teacher_day_candidates = defaultdict(list)
    teacher_conflicts = defaultdict(list)
    room_conflicts = defaultdict(list)
    pre_sup_candidates = defaultdict(list)
    final_sup_candidates = defaultdict(list)
    pair_placements = defaultdict(list)

    for sid in destroyed:
        supervisor = model.supervisor_of[sid]
        for pair, pair_var in pair_choices[sid]:
            president, examiner = pair
            for phase in model.phases_of(sid):
                key = (sid, phase)
                entries = []
                rooms = (None,) if phase == PRE else model.room_ids
                for day, slot in model.slots_for(sid, phase):
                    members = (president, examiner)
                    if phase == FIN:
                        members += (supervisor,)
                    position = (day, slot)
                    if any(position not in model.teachers[member].avail for member in members):
                        continue
                    if any((member, day, slot) in fixed_state.teacher_occ for member in members):
                        continue
                    if any(
                        fixed_state.teacher_day.get((member, day), 0)
                        >= model.teachers[member].cap
                        for member in members
                    ):
                        continue
                    for room_id in rooms:
                        if phase == FIN:
                            room = model.rooms[room_id]
                            if position not in room.avail:
                                continue
                            if (room_id, day, slot) in fixed_state.room_occ:
                                continue
                            if fixed_state.room_day.get((room_id, day), 0) >= room.cap:
                                continue
                        session = {
                            "student_id": sid,
                            "phase": phase,
                            "day": day,
                            "slot": slot,
                            "room_id": room_id,
                            "president_id": president,
                            "examiner_id": examiner,
                        }
                        variable = solver.NewBoolVar(
                            f"x_{sid}_{phase}_{day}_{slot}_{room_id}_{president}_{examiner}"
                        )
                        entries.append((session, variable))
                        pair_placements[(sid, pair)].append(variable)
                        solver.Add(variable <= pair_var)
                        lookup = (sid, phase, day, slot, room_id, president, examiner)
                        variable_by_key[lookup] = variable
                        for member in members:
                            load_candidates[member].append(variable)
                            teacher_day_candidates[(member, day)].append((slot, variable))
                            teacher_conflicts[(member, day, slot)].append(variable)
                        if phase == PRE:
                            pre_sup_candidates[(supervisor, day, slot)].append(variable)
                        else:
                            final_sup_candidates[(day, room_id, slot, supervisor)].append(variable)
                            room_conflicts[(room_id, day, slot)].append(variable)
                placements.setdefault(key, []).extend(entries)

        for phase in model.phases_of(sid):
            key = (sid, phase)
            if not placements.get(key):
                return None
            solver.Add(sum(var for _session, var in placements[key]) == 1)

    for (sid, pair), variables in pair_placements.items():
        pair_var = dict(pair_choices[sid])[pair]
        solver.Add(pair_var <= sum(variables))
    for variables in teacher_conflicts.values():
        solver.Add(sum(variables) <= 1)
    for variables in room_conflicts.values():
        solver.Add(sum(variables) <= 1)

    presence_vars = []
    idle_terms = []
    teacher_days = set(fixed_teacher_slots) | set(teacher_day_candidates)
    for teacher, day in sorted(teacher_days):
        fixed_slots = fixed_teacher_slots.get((teacher, day), set())
        candidates = teacher_day_candidates.get((teacher, day), [])
        slot_indicators = {}
        for slot in range(model.slots_per_day):
            variables = [var for occupied, var in candidates if occupied == slot]
            indicator = _indicator(
                solver, variables, f"occ_{teacher}_{day}_{slot}", slot in fixed_slots
            )
            if indicator is not None:
                slot_indicators[slot] = indicator
        present = 1 if fixed_slots else _indicator(
            solver, slot_indicators.values(), f"present_{teacher}_{day}"
        )
        first = solver.NewIntVar(0, max(0, model.slots_per_day - 1), f"first_{teacher}_{day}")
        last = solver.NewIntVar(0, max(0, model.slots_per_day - 1), f"last_{teacher}_{day}")
        for slot, indicator in slot_indicators.items():
            if isinstance(indicator, int):
                solver.Add(first <= slot)
                solver.Add(last >= slot)
            else:
                solver.Add(first <= slot).OnlyEnforceIf(indicator)
                solver.Add(last >= slot).OnlyEnforceIf(indicator)
        if isinstance(present, int):
            if present == 0:
                solver.Add(first == 0)
                solver.Add(last == 0)
        else:
            solver.Add(first == 0).OnlyEnforceIf(present.Not())
            solver.Add(last == 0).OnlyEnforceIf(present.Not())
        idle_terms.append(last - first + present - sum(slot_indicators.values()))

    min_load = solver.NewIntVar(0, model.n_sessions, "min_load")
    max_load = solver.NewIntVar(0, model.n_sessions, "max_load")
    for teacher in model.teacher_ids:
        fixed_total = sum(
            count for (owner, _day), count in fixed_state.teacher_day.items()
            if owner == teacher
        )
        load = fixed_total + sum(load_candidates.get(teacher, []))
        solver.Add(min_load <= load)
        solver.Add(max_load >= load)

    supervisors = sorted(set(model.supervisor_of.values()))
    pre_indicators = {}
    for (supervisor, day, slot), variables in pre_sup_candidates.items():
        indicator = _indicator(
            solver, variables, f"pre_{supervisor}_{day}_{slot}",
            slot in fixed_pre_slots.get((supervisor, day), set()),
        )
        if indicator is not None:
            pre_indicators[(supervisor, day, slot)] = indicator
    for (supervisor, day), slots in fixed_pre_slots.items():
        for slot in slots:
            pre_indicators[(supervisor, day, slot)] = 1

    pre_starts = []
    pre_active = {}
    for supervisor in supervisors:
        entries = sorted(
            (day, slot, indicator)
            for (owner, day, slot), indicator in pre_indicators.items()
            if owner == supervisor
        )
        for day, slot, indicator in entries:
            previous = pre_indicators.get((supervisor, day, slot - 1), 0)
            pre_starts.append(
                _start(solver, indicator, previous, f"pre_start_{supervisor}_{day}_{slot}")
            )
        if any(fixed_pre_slots.get((supervisor, day)) for day in range(model.days)):
            pre_active[supervisor] = 1
        elif entries:
            pre_active[supervisor] = _indicator(
                solver, [indicator for _day, _slot, indicator in entries],
                f"pre_active_{supervisor}",
            )

    final_indicators = {}
    for (day, room_id, slot, supervisor), variables in final_sup_candidates.items():
        indicator = _indicator(
            solver, variables, f"final_{day}_{room_id}_{slot}_{supervisor}",
            (day, room_id, slot) in fixed_final_supervisors,
        )
        if indicator is not None:
            final_indicators[(day, room_id, slot, supervisor)] = indicator
    for (day, room_id, slot), supervisor in fixed_final_supervisors.items():
        final_indicators[(day, room_id, slot, supervisor)] = 1

    final_starts = []
    final_active = {}
    for (day, room_id, slot, supervisor), indicator in sorted(final_indicators.items()):
        previous = final_indicators.get((day, room_id, slot - 1, supervisor), 0)
        final_starts.append(
            _start(
                solver, indicator, previous,
                f"final_start_{supervisor}_{day}_{room_id}_{slot}",
            )
        )
    for supervisor in supervisors:
        entries = [
            indicator for (_day, _room, _slot, owner), indicator in final_indicators.items()
            if owner == supervisor
        ]
        fixed_here = any(owner == supervisor for owner in fixed_final_supervisors.values())
        if fixed_here:
            final_active[supervisor] = 1
        elif entries:
            final_active[supervisor] = _indicator(
                solver, entries, f"final_active_{supervisor}"
            )

    pair_variables = defaultdict(list)
    for choices in pair_choices.values():
        for pair, variable in choices:
            pair_variables[pair].append(variable)
    pair_expression = len(fixed_pairs)
    for pair, variables in pair_variables.items():
        if pair in fixed_pairs:
            continue
        pair_expression += _indicator(
            solver, variables, f"pair_used_{pair[0]}_{pair[1]}"
        )

    objective = []
    if coefficients[PRESENCE]:
        objective.append(
            coefficients[PRESENCE] * (len(fixed_teacher_slots) + sum(presence_vars))
        )
    if coefficients[IDLE]:
        objective.append(coefficients[IDLE] * sum(idle_terms))
    if coefficients[LOAD_RANGE]:
        objective.append(coefficients[LOAD_RANGE] * (max_load - min_load))
    if coefficients[BREAKS]:
        objective.append(
            coefficients[BREAKS] * (
                sum(pre_starts) + sum(final_starts)
                - sum(pre_active.values()) - sum(final_active.values())
            )
        )
    if coefficients[PAIRS]:
        objective.append(coefficients[PAIRS] * pair_expression)
    solver.Minimize(sum(objective))
    return solver, placements, variable_by_key, pair_choices


def repair_subproblem(
    model,
    fixed_state,
    destroyed,
    jury,
    current_sessions,
    config,
    time_limit_s,
    seed,
):
    if cp_model is None:
        raise RuntimeError("CP-SAT non disponible : installer ortools")
    built = build_variables(model, fixed_state, destroyed, jury, config)
    if built is None:
        return None
    solver, placements, variable_by_key, pair_choices = built

    hints = {}
    for session in current_sessions.values():
        pair = (session["president_id"], session["examiner_id"])
        lookup = (
            session["student_id"], session["phase"], session["day"],
            session["slot"], session["room_id"], pair[0], pair[1],
        )
        variable = variable_by_key.get(lookup)
        if variable is not None:
            hints[variable] = 1
    for variable, value in hints.items():
        solver.AddHint(variable, value)

    runtime = cp_model.CpSolver()
    runtime.parameters.max_time_in_seconds = float(time_limit_s)
    runtime.parameters.num_search_workers = 1
    runtime.parameters.random_seed = int(seed)
    runtime.parameters.log_search_progress = False

    status = runtime.Solve(solver)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    chosen = []
    for entries in placements.values():
        for session, variable in entries:
            if runtime.Value(variable) == 1:
                chosen.append(session)
    if len(chosen) != len(placements):
        return None
    chosen_jury = {}
    for sid, choices in pair_choices.items():
        for pair, variable in choices:
            if runtime.Value(variable) == 1:
                chosen_jury[sid] = pair

    phase_first = (config.get("greedy", {}) or {}).get("schedule_phase_first", PRE)
    phase_rank = {phase_first: 0, (FIN if phase_first == PRE else PRE): 1}
    chosen.sort(key=lambda s: (phase_rank.get(s["phase"], 2), s["day"], s["slot"]))
    return chosen, status == cp_model.OPTIMAL, runtime.BestObjectiveBound(), chosen_jury


def place_repaired_sessions(state, sessions):
    for session in sessions:
        place(state, session)
    return state
