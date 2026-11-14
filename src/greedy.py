"""Méthode de référence : glouton déterministe et explicable (P3).

Principe (aucune règle liée à un identifiant ou une instance précise) :
1. précalcul, par étudiant, des couples de jury (président, examinateur)
   admissibles SÈCHEMENT (habilitations, domaine, distincts, ≠ encadrant
   en finale) — la continuité pré/finale est garantie PAR CONSTRUCTION
   puisque le couple est choisi une seule fois ;
2. ordre de traitement « plus contraint d'abord » : (nb de couples possibles,
   rareté du domaine via nb pairs domaines, taille des disponibilités,
   identifiant) — ordre figé et documenté, indépendant du chargement ;
3. choix du couple : on essaie d'abord les couples dont les deux enseignants
   sont les moins chargés relativement à leur capacité finale
   (Σ charge_jour / (plafond × nb_jours_finaux), départage lexicographique).
   Cela évite de saturer les enseignants déjà très sollicités et laisse les
   couples coûteux en dernier recours ; l'ordre est indépendant des métiers ;
4. placement au plus tôt compatible : jours dans l'ordre de la période,
   créneaux croissants, salles du moins chargée au plus chargée (finale) ;
   les couples sont essayés du plus disponible au moins disponible, afin de
   préserver les enseignants rares pour les étudiants contraints ;
   la phase placée en premier est pilotée par configs (schedule_phase_first) ;
5. repli limité : on essaie au plus max_backtracks_per_student couples
   différents pour un étudiant (avec un plancher de robustesse
   MIN_REPAIR_ATTEMPTS) ; au-delà, échec explicite (RuntimeError)
   — jamais de sortie invalide. Si la passe déterministe échoue, des passes
   de secours mélangent l'ordre des étudiants et des couples (graines fixées,
   donc reproductibles) ; la première solution validée par l'oracle est
   retournée.

Sortie : dict conforme au schéma v4 (instance_id + sessions, 7 champs),
séances triées par (jour, créneau, étudiant) pour une lecture stable.

Helpers publics (place_student, precompute_jury_options, repair_order)
sont RÉUTILISÉS par la LNS de P4 (réparation gloutonne) : pas de copie.
"""
from __future__ import annotations

import random

from src.feasibility import SCHEMA_VERSION, State, can_place, place, unplace
from src.model import build_model
from validator import validate_solution


def precompute_jury_options(model) -> dict[str, list[tuple[str, str]]]:
    """Couples (président, examinateur) admissibles par étudiant, ordre figé.

    La liste est tirée de model.jury_candidates (précalcul immuable de P2) :
    habilitations, domaine de l'examinateur, distinctivité et exclusion de
    l'encadrant en finale y sont déjà appliqués. L'ordre interne est
    lexicographique (déterministe) ; les méthodes peuvent ensuite le
    réordonner (glouton : flexibilité).
    """
    options: dict[str, list[tuple[str, str]]] = {}
    for sid in model.student_ids:
        options[sid] = list(model.jury_candidates(sid))
    return options


MIN_REPAIR_ATTEMPTS = 50


def _pair_order(state: State, model, pairs: list[tuple[str, str]],
                kind: str = "most_available_first") -> list[tuple[str, str]]:
    """Ordre d'essai des couples pour un étudiant : charge finale croissante.

    Score = Σ sur (président, examinateur) de
    « séances finales déjà placées / (plafond journalier × nb jours finaux) ».
    Les couples les moins chargés passent en premier, ce qui répartit la
    pression sur les enseignants et évite de saturer les plus sollicités.
    Départage lexicographique, donc entièrement déterministe.

    ``kind`` accepte ``most_available_first`` (défaut), ``most_loaded_first``
    et ``lexicographic``. Toute autre valeur retombe sur le comportement par
    défaut : aucun réglage ne peut rendre le glouton non déterministe.
    """
    final_days = sorted(model.final_days)
    days_count = max(1, len(final_days))

    def score(pair: tuple[str, str]) -> tuple[float, tuple[str, str]]:
        ratio = 0.0
        for tid in pair:
            load = sum(state.teacher_day.get((tid, day), 0) for day in final_days)
            capacity = max(1, model.teachers[tid].cap * days_count)
            ratio += load / capacity
        return (ratio, pair)

    if kind == "most_loaded_first":
        return sorted(pairs, key=score, reverse=True)
    if kind == "lexicographic":
        return sorted(pairs)
    return sorted(pairs, key=score)


def repair_order(model, sids: list[str] | None = None) -> list[str]:
    """Ordre « plus contraint d'abord » (glouton et réparation LNS)."""
    options = precompute_jury_options(model)
    ids = list(sids) if sids is not None else list(model.student_ids)
    domain_peers: dict[str, int] = {}
    for sid in ids:
        dom = model.students[sid].domain
        domain_peers[sid] = sum(
            1 for other in model.student_ids if model.students[other].domain == dom
        )
    return sorted(
        ids,
        key=lambda sid: (
            len(options[sid]),
            domain_peers[sid],
            len(model.students[sid].avail),
            sid,
        ),
    )


def place_student(
    state: State,
    model,
    student_id: str,
    pair_list: list[tuple[str, str]],
    phase_first: str = "predefence",
    max_backtracks: int = MIN_REPAIR_ATTEMPTS,
) -> list[dict] | None:
    """Placer UN étudiant (pré + finale si éligible) ; état intact si échec.

    pair_list : couples dans l'ordre d'essai (déterministe ou mélangé par la LNS).
    Retourne la liste des séances posées, ou None si aucun couple ne convient
    dans le nombre d'essais autorisé (rollback complet).
    """
    if not pair_list:
        return None
    needs_final = model.students[student_id].eligible_final
    if needs_final:
        phase_order = [phase_first, "final" if phase_first == "predefence" else "predefence"]
    else:
        phase_order = ["predefence"]  # aucune finale autorisée

    attempts = 0
    for pres, exam in pair_list:
        if attempts >= max_backtracks:
            break
        placed: list[dict] = []
        ok = True
        for phase in phase_order:
            session = _earliest_session(state, model, student_id, phase, pres, exam)
            if session is None:
                ok = False
                break
            place(state, session)
            placed.append(session)
        if ok:
            return placed
        for session in placed:
            unplace(state, session)
        attempts += 1
    return None


def _earliest_session(state: State, model, student_id: str, phase: str,
                      pres: str, exam: str) -> dict | None:
    """Première position (jour, créneau[, salle]) faisable, ou None.

    Salles (finale) : du jour le moins chargé au plus chargé, puis par
    identifiant — répartit la pression des salles de façon déterministe.
    """
    for day in sorted(model.period(phase)):
        for slot in range(model.slots_per_day):
            if phase == "final":
                rooms = sorted(
                    model.room_ids,
                    key=lambda r: (state.room_day.get((r, day), 0), r),
                )
                for room in rooms:
                    session = {
                        "student_id": student_id, "phase": phase,
                        "day": day, "slot": slot, "room_id": room,
                        "president_id": pres, "examiner_id": exam,
                    }
                    if can_place(state, session):
                        return session
            else:
                session = {
                    "student_id": student_id, "phase": phase,
                    "day": day, "slot": slot, "room_id": None,
                    "president_id": pres, "examiner_id": exam,
                }
                if can_place(state, session):
                    return session
    return None


def _attempt_greedy(
    model,
    order: list[str],
    options: dict[str, list[tuple[str, str]]],
    phase_first: str,
    max_backtracks: int,
    pair_order_kind: str,
    pair_rng: random.Random | None,
) -> list[dict] | None:
    """Une passe gloutonne complète ; ``None`` dès qu'un étudiant échoue.

    ``pair_rng`` non nul => passe de secours : l'ordre des couples est mélangé
    (après tirage), ce qui reste reproductible puisque la graine est fixée.
    """
    state = State(model)
    for sid in order:
        pairs = list(options[sid])
        if pair_rng is None:
            pairs = _pair_order(state, model, pairs, kind=pair_order_kind)
        else:
            pair_rng.shuffle(pairs)
        placed = place_student(
            state, model, sid, pairs,
            phase_first=phase_first,
            max_backtracks=max_backtracks,
        )
        if placed is None:
            return None

    return sorted(
        (dict(session) for session in state.sessions.values()),
        key=lambda s: (s["day"], s["slot"], s["student_id"]),
    )


def solve_greedy(instance: dict, config: dict) -> dict:
    """Construire un planning valide par procédure gloutonne déterministe."""
    config = config or {}
    model = build_model(instance)
    options = precompute_jury_options(model)
    gcfg = config.get("greedy", {}) or {}

    phase_first = gcfg.get("schedule_phase_first", "predefence")
    configured = int(gcfg.get("max_backtracks_per_student", MIN_REPAIR_ATTEMPTS))
    max_backtracks = max(MIN_REPAIR_ATTEMPTS, configured)
    pair_order_kind = gcfg.get("pair_order", "most_available_first")
    fallback_restarts = max(0, int(gcfg.get("fallback_restarts", 8)))
    fallback_seed = int(gcfg.get("fallback_seed", 0))

    base_order = repair_order(model)
    attempts: list[tuple[list[str], random.Random | None]] = [(base_order, None)]
    for restart in range(fallback_restarts):
        rng = random.Random(fallback_seed + restart)
        order = list(base_order)
        rng.shuffle(order)
        attempts.append((order, rng))

    last_errors: list[str] = []
    for order, pair_rng in attempts:
        sessions = _attempt_greedy(
            model,
            order,
            options,
            phase_first,
            max_backtracks,
            pair_order_kind,
            pair_rng,
        )
        if sessions is None:
            last_errors = ["aucune passe gloutonne n'a pu placer tous les étudiants"]
            continue
        solution = {
            "schema_version": SCHEMA_VERSION,
            "instance_id": model.instance_id,
            "sessions": sessions,
        }
        report = validate_solution(instance, solution)
        if report["valid"]:
            return solution
        last_errors = list(report["errors"])

    raise RuntimeError(
        "glouton : aucune solution valide trouvée après "
        f"{len(attempts)} passe(s) ; dernières erreurs : "
        + ("; ".join(last_errors[:5]) if last_errors else "inconnues")
    )
