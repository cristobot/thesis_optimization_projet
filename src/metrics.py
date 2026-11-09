"""Les 5 métriques calculées pendant la recherche (P2).

Référence : validator.compute_metrics (ligne 182). Ces métriques sont
réimplémentées pour être rapides et réutilisables par les méthodes, mais un
test d'égalité obligatoire (tests/test_metrics.py) garantit la concordance
avec le validateur.

Règles reprises EXACTEMENT du validateur (fourni, non modifiable) :
1. participants d'une séance = {président, examinateur} + l'ENCADRANT si finale ;
   chaque participant charge `loads` une fois par séance ;
2. teacher_presence_days = nombre de couples (enseignant, jour) avec ≥ 1 séance ;
3. teacher_idle_slots = Σ sur (enseignant, jour) de
   max(fin) − min(début) − Σ durées (durées = 1 par séance) ;
4. teacher_load_range = max − min des charges, ENSEIGNANTS INUTILISÉS INCLUS
   (chargés à 0) ;
5. supervisor_group_breaks (Σ n−1 des groupes par (enseignant, phase)) :
   - pré (en ligne) : par (encadrant, jour), les créneaux triés forment des
     groupes de créneaux CONSECUTIFS ; une rupture (slot ≠ précédent + 1)
     démarre un nouveau groupe ;
   - finale : par (jour, salle), flux trié par (créneau, student_id) ; un
     nouveau groupe démarre si l'encadrant change OU si le créneau n'est pas
     le suivant direct (précédent + 1) ;
6. distinct_jury_pairs = couples ORDONNÉS (président, examinateur) distincts
   observés à partir de la pré-soutenance (les paires de finales y ajoutent
   les mêmes valeurs redondantes).

Le dict renvoyé est IDENTIQUE au validateur, `teacher_session_counts` inclus
(trié par identifiant d'enseignant).
"""
from __future__ import annotations

from collections import Counter, defaultdict

METRIC_ORDER = (
    "teacher_presence_days",
    "teacher_idle_slots",
    "teacher_load_range",
    "supervisor_group_breaks",
    "distinct_jury_pairs",
)


def _participants(session: dict, students: dict) -> list[str]:
    """Reprenant validator.participants (ligne 175), sans modification."""
    result = [session["president_id"], session["examiner_id"]]
    if session["phase"] == "final":
        result.append(students[session["student_id"]]["supervisor_id"])
    return result


def compute_metrics(instance: dict, sessions: list[dict]) -> dict:
    """Reproduire exactement validator.compute_metrics(instance, sessions)."""
    students = {s["id"]: s for s in instance["students"]}
    loads = {t["id"]: 0 for t in instance["teachers"]}
    teacher_days: dict[tuple[str, int], list[tuple[int, int]]] = defaultdict(list)
    online_slots: dict[tuple[str, int], set[int]] = defaultdict(set)
    streams: dict[tuple[str, int, str], list[dict]] = defaultdict(list)
    pairs: set[tuple[str, str]] = set()

    for s in sessions:
        duration = 1  # fixé par le validateur : 1 créneau par séance
        for tid in _participants(s, students):
            loads[tid] += 1
            teacher_days[(tid, s["day"])].append((s["slot"], s["slot"] + duration))
        if s["phase"] == "predefence":
            pairs.add((s["president_id"], s["examiner_id"]))
            supervisor = students[s["student_id"]]["supervisor_id"]
            online_slots[(supervisor, s["day"])].add(s["slot"])
        else:
            streams[(s["phase"], s["day"], s["room_id"])].append(s)

    idle = sum(
        max(end for _, end in intervals)
        - min(begin for begin, _ in intervals)
        - sum(end - begin for begin, end in intervals)
        for intervals in teacher_days.values()
    )

    groups: Counter = Counter()
    # Phase pré-soutenance (en ligne) : groupes de créneaux contigus de
    # l'encadrant, par (encadrant, jour).
    for (_supervisor, _day), slots in online_slots.items():
        previous = None
        for slot in sorted(slots):
            if previous is None or slot != previous + 1:
                groups[(_supervisor, "predefence")] += 1
            previous = slot
    # Phase finale (en salle) : contiguïté par (jour, salle, créneau).
    for (phase, _day, _room), stream in streams.items():
        previous = None
        for s in sorted(stream, key=lambda x: (x["slot"], x["student_id"])):
            supervisor = students[s["student_id"]]["supervisor_id"]
            if previous is None or previous[0] != supervisor or previous[1] != s["slot"]:
                groups[(supervisor, phase)] += 1
            previous = (supervisor, s["slot"] + 1)

    return {
        "teacher_presence_days": len(teacher_days),
        "teacher_idle_slots": idle,
        "teacher_load_range": max(loads.values()) - min(loads.values()),
        "supervisor_group_breaks": sum(n - 1 for n in groups.values()),
        "distinct_jury_pairs": len(pairs),
        "teacher_session_counts": dict(sorted(loads.items())),
    }


def metrics_vector(metrics: dict) -> tuple:
    """Les 5 critères dans l'ordre imposé — pour affichage et départage."""
    return tuple(metrics[name] for name in METRIC_ORDER)
