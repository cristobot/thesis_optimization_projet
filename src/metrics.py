"""P2 - Les cinq criteres de qualite.

Deux versions, coherentes entre elles et avec validator.compute_metrics :
  * compute_metrics(instance, sessions) : recalcul complet (reference, tests) ;
  * MetricsTracker : version incrementale (add / remove) utilisee pendant la
    recherche, sans jamais appeler le validateur.
"""
from __future__ import annotations

from bisect import insort
from collections import Counter, defaultdict

try:
    from .model import PRE, FIN
except ImportError:  # usage "plat" (src/ dans sys.path)
    from model import PRE, FIN

METRIC_NAMES = (
    "teacher_presence_days",
    "teacher_idle_slots",
    "teacher_load_range",
    "supervisor_group_breaks",
    "distinct_jury_pairs",
)


def participants(session: dict, supervisor_of) -> tuple:
    """Enseignants presents : president, examinateur (+ encadrant en finale)."""
    p, e = session["president_id"], session["examiner_id"]
    if session["phase"] == FIN:
        return (p, e, supervisor_of[session["student_id"]])
    return (p, e)


def _idle_of(slots) -> int:
    """Creneaux d'attente d'un (enseignant, jour) : dernier - premier + 1 - nb seances."""
    return max(slots) + 1 - min(slots) - len(slots)


def _runs(slot_set) -> int:
    """Nombre de suites maximales de creneaux consecutifs."""
    n, prev = 0, None
    for s in sorted(slot_set):
        if prev is None or s != prev + 1:
            n += 1
        prev = s
    return n


def _final_groups(entries, supervisor_of) -> Counter:
    """Groupes d'une file de finales (meme jour, meme salle), triee par (creneau, etudiant).

    Un groupe = suite de seances contigues d'etudiants du meme encadrant ;
    changement d'encadrant ou creneau vide => nouveau groupe.
    """
    groups, prev = Counter(), None
    for slot, sid in entries:
        sup = supervisor_of[sid]
        if prev is None or prev[0] != sup or prev[1] != slot:
            groups[sup] += 1
        prev = (sup, slot + 1)
    return groups


def compute_metrics(instance: dict, sessions) -> dict:
    """Recalcul complet. Meme dictionnaire que validator.compute_metrics."""
    sup = {s["id"]: s["supervisor_id"] for s in instance["students"]}
    loads = {t["id"]: 0 for t in instance["teachers"]}
    tday = defaultdict(list)          # (enseignant, jour) -> creneaux occupes
    online = defaultdict(set)         # (encadrant, jour) -> creneaux des pre-soutenances
    streams = defaultdict(list)       # (jour, salle) -> [(creneau, etudiant)] en finale
    pairs = set()
    for s in sessions:
        for t in participants(s, sup):
            loads[t] += 1
            tday[(t, s["day"])].append(s["slot"])
        if s["phase"] == PRE:
            pairs.add((s["president_id"], s["examiner_id"]))
            online[(sup[s["student_id"]], s["day"])].add(s["slot"])
        else:
            streams[(s["day"], s["room_id"])].append((s["slot"], s["student_id"]))
    groups = Counter()
    for (sp, _day), slot_set in online.items():
        groups[(sp, PRE)] += _runs(slot_set)
    for entries in streams.values():
        for sp, n in _final_groups(sorted(entries), sup).items():
            groups[(sp, FIN)] += n
    return {
        "teacher_presence_days": len(tday),
        "teacher_idle_slots": sum(_idle_of(v) for v in tday.values()),
        "teacher_load_range": max(loads.values()) - min(loads.values()),
        "supervisor_group_breaks": sum(n - 1 for n in groups.values()),
        "distinct_jury_pairs": len(pairs),
        "teacher_session_counts": dict(sorted(loads.items())),
    }


def metrics_vector(metrics: dict) -> tuple:
    """Vecteur des 5 criteres dans l'ordre du sujet (a minimiser)."""
    return tuple(metrics[k] for k in METRIC_NAMES)


class MetricsTracker:
    """Criteres maintenus de facon incrementale.

    Chaque add/remove ne recalcule que les cles touchees :
    (enseignant, jour), (encadrant, jour) en ligne, (jour, salle) en finale.
    """

    def __init__(self, teacher_ids, supervisor_of):
        self._sup = supervisor_of
        self.loads = {t: 0 for t in teacher_ids}
        self._tday = {}            # (t, jour) -> Counter(creneau -> n)
        self._idle = 0
        self._pairs = Counter()    # (president, examinateur) -> n pre-soutenances
        self._online = {}          # (encadrant, jour) -> Counter(creneau -> n)
        self._final = {}           # (jour, salle) -> liste triee de (creneau, etudiant)
        self._final_groups = {}    # (jour, salle) -> Counter(encadrant -> groupes)
        self._groups = Counter()   # (encadrant, phase) -> groupes
        self._total_groups = 0
        self._active = 0           # nb de (encadrant, phase) avec au moins un groupe

    # -- utilitaires internes ------------------------------------------------
    def _bump(self, key, delta):
        if delta == 0:
            return
        before = self._groups[key]
        after = before + delta
        self._groups[key] = after
        self._total_groups += delta
        if before == 0 and after > 0:
            self._active += 1
        elif before > 0 and after == 0:
            self._active -= 1
            del self._groups[key]

    @staticmethod
    def _idle_counter(c):
        return max(c) + 1 - min(c) - sum(c.values())

    # -- mises a jour --------------------------------------------------------
    def add(self, s: dict):
        sid, day, slot = s["student_id"], s["day"], s["slot"]
        for t in participants(s, self._sup):
            self.loads[t] += 1
            c = self._tday.get((t, day))
            if c is None:
                c = self._tday[(t, day)] = Counter()
            else:
                self._idle -= self._idle_counter(c)
            c[slot] += 1
            self._idle += self._idle_counter(c)
        if s["phase"] == PRE:
            self._pairs[(s["president_id"], s["examiner_id"])] += 1
            key = (self._sup[sid], day)
            c = self._online.get(key)
            old = 0 if c is None else _runs(c)
            if c is None:
                c = self._online[key] = Counter()
            c[slot] += 1
            self._bump((key[0], PRE), _runs(c) - old)
        else:
            key = (day, s["room_id"])
            lst = self._final.setdefault(key, [])
            old = self._final_groups.get(key, Counter())
            insort(lst, (slot, sid))
            new = _final_groups(lst, self._sup)
            for sp in set(old) | set(new):
                self._bump((sp, FIN), new[sp] - old[sp])
            self._final_groups[key] = new

    def remove(self, s: dict):
        sid, day, slot = s["student_id"], s["day"], s["slot"]
        for t in participants(s, self._sup):
            self.loads[t] -= 1
            c = self._tday[(t, day)]
            self._idle -= self._idle_counter(c)
            c[slot] -= 1
            if c[slot] == 0:
                del c[slot]
            if c:
                self._idle += self._idle_counter(c)
            else:
                del self._tday[(t, day)]
        if s["phase"] == PRE:
            pk = (s["president_id"], s["examiner_id"])
            self._pairs[pk] -= 1
            if self._pairs[pk] == 0:
                del self._pairs[pk]
            key = (self._sup[sid], day)
            c = self._online[key]
            old = _runs(c)
            c[slot] -= 1
            if c[slot] == 0:
                del c[slot]
            new = _runs(c) if c else 0
            if not c:
                del self._online[key]
            self._bump((key[0], PRE), new - old)
        else:
            key = (day, s["room_id"])
            lst = self._final[key]
            old = self._final_groups[key]
            lst.remove((slot, sid))
            new = _final_groups(lst, self._sup)
            for sp in set(old) | set(new):
                self._bump((sp, FIN), new[sp] - old[sp])
            if lst:
                self._final_groups[key] = new
            else:
                del self._final[key]
                del self._final_groups[key]

    # -- lecture -------------------------------------------------------------
    def metrics(self) -> dict:
        loads = self.loads
        return {
            "teacher_presence_days": len(self._tday),
            "teacher_idle_slots": self._idle,
            "teacher_load_range": max(loads.values()) - min(loads.values()),
            "supervisor_group_breaks": self._total_groups - self._active,
            "distinct_jury_pairs": len(self._pairs),
            "teacher_session_counts": dict(sorted(loads.items())),
        }

    def vector(self) -> tuple:
        return metrics_vector(self.metrics())

    def copy(self) -> "MetricsTracker":
        new = MetricsTracker.__new__(MetricsTracker)
        new._sup = self._sup
        new.loads = dict(self.loads)
        new._tday = {k: Counter(v) for k, v in self._tday.items()}
        new._idle = self._idle
        new._pairs = Counter(self._pairs)
        new._online = {k: Counter(v) for k, v in self._online.items()}
        new._final = {k: list(v) for k, v in self._final.items()}
        new._final_groups = {k: Counter(v) for k, v in self._final_groups.items()}
        new._groups = Counter(self._groups)
        new._total_groups = self._total_groups
        new._active = self._active
        return new
