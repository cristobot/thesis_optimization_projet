"""Méthode de référence : glouton déterministe et explicable (P3).

Principe (aucune règle liée à un identifiant ou une instance précise) :
1. précalcul, par étudiant, des couples de jury (président, examinateur)
   admissibles SÈCHEMENT (habilitations, domaine, distincts, ≠ encadrant
   en finale) — la continuité pré/finale est garantie PAR CONSTRUCTION
   puisque le couple est choisi une seule fois ;
2. ordre de traitement « plus contraint d'abord » : (nb de couples possibles,
   rareté du domaine via nb pairs domaines, taille des disponibilités,
   identifiant) — ordre figé et documenté, indépendant du chargement ;
3. placement au plus tôt compatible : jours dans l'ordre de la période,
   créneaux croissants, salles du moins chargée au plus chargée (finale) ;
   la phase placée en premier est pilotée par configs (schedule_phase_first) ;
4. repli limité : on essaie au plus max_backtracks_per_student couples
   différents pour un étudiant ; au-delà, échec explicite (RuntimeError)
   — jamais de sortie invalide.

Sortie : dict conforme au schéma v4 (instance_id + sessions, 7 champs)s,
séances triées par (jour, créneau, étudiant) pour une lecture stable.

Helpers publics (place_student, precompute_jury_options, repair_order)
sont RÉUTILISÉS par la LNS de P4 (réparation gloutonne) : pas de copie.
"""
from __future__ import annotations

from src.feasibility import State, can_place, place, unplace
from src.model import build_model


def precompute_jury_options(model) -> dict[str, list[tuple[str, str]]]:
    """Couples (président, examinateur) admissibles par étudiant, ordre figé.

    L'ordre interne de chaque liste est lexicographique (déterministe) ;
    les méthodes peuvent ensuite le réordonner (glouton : flexibilité).
    """
    options: dict[str, list[tuple[str, str]]] = {}
    final_set = set(model.final_students)
    for sid in model.student_ids:
        domain = model.domain_of(sid)
        supervisor = model.supervisor_of(sid)
        eligible_final = sid in final_set
        pairs: list[tuple[str, str]] = []
        for pres in model.eligible_presidents:
            for exam in model.examiners_of_domain[domain]:
                if pres == exam:
                    continue
                if eligible_final and (pres == supervisor or exam == supervisor):
                    continue
                pairs.append((pres, exam))
        options[sid] = sorted(pairs)
    return options


def _pair_order(model, sid: str, pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Ordre d'essai des couples pour un étudiant : du plus rare au plus flexible.

    Score = somme des disponibilités (président + examinateur) ; les couples
    rares d'abord laissent les enseignants très disponibles pour la suite —
    heuristique d'équilibre classique, déterministe.
    """
    def score(pair):
        pres, exam = pair
        return (len(model.teacher_available[pres]) + len(model.teacher_available[exam]), pair)

    return sorted(pairs, key=score)


def repair_order(model, sids: list[str] | None = None) -> list[str]:
    """Ordre « plus contraint d'abord » (glouton et réparation LNS)."""
    options = precompute_jury_options(model)
    ids = list(sids) if sids is not None else list(model.student_ids)
    domain_peers: dict[str, int] = {}
    for sid in ids:
        dom = model.domain_of(sid)
        domain_peers[sid] = sum(
            1 for other in model.student_ids if model.domain_of(other) == dom
        )
    return sorted(
        ids,
        key=lambda sid: (
            len(options[sid]),
            domain_peers[sid],
            len(model.student_available[sid]),
            sid,
        ),
    )


def place_student(
    state: State,
    model,
    student_id: str,
    pair_list: list[tuple[str, str]],
    phase_first: str = "predefence",
    max_backtracks: int = 3,
) -> list[dict] | None:
    """Placer UN étudiant (pré + finale si éligible) ; état intact si échec.

    pair_list : couples dans l'ordre d'essai (déterministe ou mélangé par la LNS).
    Retourne la liste des séances posées, ou None si aucun couple ne convient
    dans le nombre d'essais autorisé (rollback complet).
    """
    if not pair_list:
        return None
    needs_final = student_id in set(model.final_students)
    if needs_final:
        phase_order = [phase_first, "final" if phase_first == "predefence" else "predefence"]
    else:
        phase_order = ["predefence"]  # aucune finale autorisée

    attempts = 0
    for pres, exam in pair_list:
        if attempts and attempts > max_backtracks:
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
    for day in model.phase_days[phase]:
        for slot in range(model.slots_per_day):
            if phase == "final":
                rooms = sorted(
                    model.room_ids,
                    key=lambda r: (state.resource_day_count("room", r, day), r),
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


def solve_greedy(instance: dict, config: dict) -> dict:
    """Construire un planning valide par procédure gloutonne déterministe."""
    model = build_model(instance)
    state = State(model)
    options = precompute_jury_options(model)
    gcfg = (config or {}).get("greedy", {})
    phase_first = gcfg.get("schedule_phase_first", "predefence")
    max_backtracks = int(gcfg.get("max_backtracks_per_student", 3))

    for sid in repair_order(model):
        ordered_pairs = _pair_order(model, sid, options[sid])
        placed = place_student(state, model, sid, ordered_pairs,
                               phase_first=phase_first,
                               max_backtracks=max_backtracks)
        if placed is None:
            raise RuntimeError(
                f"glouton : impossible de placer l'étudiant {sid!r} "
                f"({len(options[sid])} couples admissibles, replis épuisés)"
            )

    sessions = sorted(
        state.sessions,
        key=lambda s: (s["day"], s["slot"], s["student_id"]),
    )
    return {
        "schema_version": model.schema_version,
        "instance_id": model.instance_id,
        "sessions": sessions,
    }
