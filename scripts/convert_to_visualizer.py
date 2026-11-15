#!/usr/bin/env python3
"""Conversion v4.0 -> v3.0 pour le visualiseur en ligne du chargé.

Le visualiseur (ratheil.info/outils/soutenances) ne lit que le schéma 3.0.
Nos fichiers officiels sont en 4.0 et diffèrent du 3.0 par exactement deux
points d'emballage (aucune donnée n'est modifiée) :

  1. ``schema_version`` : "4.0" -> "3.0" ;
  2. chaque salle gagne ``"capacity": 4`` (champ obligatoire en 3.0, absent
     du modèle v4 ; 4 = effectif minimal d'un jury final : président +
     examinateur + étudiant + encadrant, constant dans tout le modèle).

Le script applique aussi les mêmes contrôles structurels que le JavaScript
du visualiseur (jeux de clés exacts, entiers stricts, unicité des
identifiants, périodes disjointes et ordonnées, références connues) et
refuse d'écrire un fichier que la plateforme rejetterait.

Usage :
  python scripts/convert_to_visualizer.py --instance data/small_01.json \
      --solutions results/solutions/greedy/small_01.greedy.seed0.json \
                  results/solutions/lns/small_01.lns.seed0.json

Sortie : results/visualizer/<id>.instance.viz.json et
         results/visualizer/<stem>.solution.viz.json
Le pack ``data/`` n'est jamais modifié.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "results" / "visualizer"

INSTANCE_KEYS = [
    "schema_version", "instance_id", "size", "seed", "days", "slots_per_day",
    "predefence_days", "final_defence_days", "domains", "teachers", "rooms",
    "students",
]
TEACHER_KEYS = ["id", "domains", "eligible_roles", "max_sessions_per_day", "availability"]
ROOM_KEYS = ["id", "capacity", "max_sessions_per_day", "availability"]
STUDENT_KEYS = ["id", "domain", "supervisor_id", "eligible_final", "availability"]
SOLUTION_KEYS = ["schema_version", "instance_id", "sessions"]
SESSION_KEYS = [
    "student_id", "phase", "day", "slot", "room_id",
    "president_id", "examiner_id",
]
PHASES = ("predefence", "final")
ROLES = ("president", "examiner")


def load_json_strict(path: Path):
    """Charge un JSON et détecte clés dupliquées + nombres non entiers."""
    def no_dupes(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                raise SystemExit(f"ERREUR : clé dupliquée « {key} » dans {path}")
            seen.add(key)
        return dict(pairs)

    def scan_floats(obj, where="$"):
        if isinstance(obj, float):
            raise SystemExit(
                f"ERREUR : nombre décimal en {where} dans {path} — le "
                "visualiseur n'accepte que des entiers (3, pas 3.0).")
        if isinstance(obj, dict):
            for k, v in obj.items():
                scan_floats(v, f"{where}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                scan_floats(v, f"{where}[{i}]")

    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_dupes)
    scan_floats(data)
    return data


def check(cond: bool, message: str, errors: list[str]) -> None:
    if not cond:
        errors.append(message)


def check_keys(obj, keys, where, errors):
    check(isinstance(obj, dict), f"{where} : objet attendu", errors)
    if not isinstance(obj, dict):
        return
    for k in keys:
        check(k in obj, f"{where} : champ manquant « {k} »", errors)
    for k in obj:
        check(k in keys, f"{where} : champ inconnu « {k} »", errors)


def check_is_int(v, minimum, where, errors):
    check(isinstance(v, int) and not isinstance(v, bool),
          f"{where} : entier attendu", errors)
    if isinstance(v, int) and not isinstance(v, bool):
        check(v >= minimum, f"{where} : doit être >= {minimum}", errors)


def check_str(v, where, errors):
    check(isinstance(v, str) and v, f"{where} : chaîne non vide attendue", errors)


def check_availability(av, n_days, n_slots, where, errors):
    if not isinstance(av, list):
        errors.append(f"{where} : liste attendue")
        return
    days = []
    for i, block in enumerate(av):
        p = f"{where}[{i}]"
        if not isinstance(block, dict):
            errors.append(f"{p} : objet attendu")
            continue
        check_keys(block, ["day", "slots"], p, errors)
        if "day" in block:
            check_is_int(block["day"], 0, f"{p}.day", errors)
            check(isinstance(block["day"], int) and 0 <= block["day"] < n_days,
                  f"{p}.day : hors de l'horizon (0..{n_days - 1})", errors)
            days.append(block["day"])
        if "slots" in block:
            slots = block["slots"]
            check(isinstance(slots, list) and slots,
                  f"{p}.slots : liste non vide attendue", errors)
            if isinstance(slots, list):
                for s in slots:
                    check_is_int(s, 0, f"{p}.slots", errors)
                    check(isinstance(s, int) and 0 <= s < n_slots,
                          f"{p}.slots : créneau hors de l'horizon (0..{n_slots - 1})",
                          errors)
                check(len(set(slots)) == len(slots), f"{p}.slots : doublon", errors)
    check(len(set(days)) == len(days), f"{where} : journées en doublon", errors)


def validate_instance_v3(x, errors, source_version):
    """Contrôles structurels calqués sur structuralInstance() de l'outil."""
    check_keys(x, INSTANCE_KEYS, "instance", errors)
    if errors:
        return
    check(source_version in ("3.0", "4.0"),
          f"instance.schema_version : version inattendue « {source_version} »", errors)
    check_str(x["instance_id"], "instance.instance_id", errors)
    check(x["size"] in ("demo", "small", "medium", "large"),
          "instance.size : demo, small, medium ou large attendu", errors)
    check_is_int(x["seed"], 0, "instance.seed", errors)
    check_is_int(x["days"], 1, "instance.days", errors)
    check_is_int(x["slots_per_day"], 1, "instance.slots_per_day", errors)
    n_days, n_slots = x["days"], x["slots_per_day"]

    periods = {}
    for key in ("predefence_days", "final_defence_days"):
        p = f"instance.{key}"
        v = x[key]
        check(isinstance(v, list) and v, f"{p} : liste non vide attendue", errors)
        if isinstance(v, list) and v:
            check(len(set(v)) == len(v), f"{p} : doublon", errors)
            for i, d in enumerate(v):
                check_is_int(d, 0, f"{p}[{i}]", errors)
                check(isinstance(d, int) and 0 <= d < n_days,
                      f"{p}[{i}] : hors de l'horizon", errors)
            periods[key] = v
    if len(periods) == 2:
        pre, fin = periods["predefence_days"], periods["final_defence_days"]
        check(not (set(pre) & set(fin)),
              "instance.périodes : journées des deux phases non disjointes", errors)
        check(max(pre) < min(fin),
              "instance.périodes : toutes les présoutenances doivent précéder "
              "toutes les finales", errors)

    domains = x["domains"]
    check(isinstance(domains, list) and domains,
          "instance.domains : liste non vide attendue", errors)
    if isinstance(domains, list):
        for i, d in enumerate(domains):
            check_str(d, f"instance.domains[{i}]", errors)
        check(len(set(domains)) == len(domains), "instance.domains : doublon", errors)
    domain_set = set(domains) if isinstance(domains, list) else set()

    teachers = x["teachers"]
    check(isinstance(teachers, list) and teachers,
          "instance.teachers : liste non vide attendue", errors)
    teacher_ids = set()
    if isinstance(teachers, list):
        for i, t in enumerate(teachers):
            p = f"instance.teachers[{i}]"
            check_keys(t, TEACHER_KEYS, p, errors)
            if not isinstance(t, dict):
                continue
            check_str(t["id"], f"{p}.id", errors)
            check(t["id"] not in teacher_ids, f"{p}.id : identifiant en double", errors)
            teacher_ids.add(t["id"])
            td = t["domains"]
            check(isinstance(td, list) and td, f"{p}.domains : liste non vide", errors)
            if isinstance(td, list):
                check(len(set(td)) == len(td), f"{p}.domains : doublon", errors)
                for d in td:
                    check(d in domain_set, f"{p}.domains : domaine inconnu « {d} »", errors)
            er = t["eligible_roles"]
            check(isinstance(er, list), f"{p}.eligible_roles : liste attendue", errors)
            if isinstance(er, list):
                check(len(set(er)) == len(er), f"{p}.eligible_roles : doublon", errors)
                for r in er:
                    check(r in ROLES, f"{p}.eligible_roles : rôle inconnu « {r} »", errors)
            check_is_int(t["max_sessions_per_day"], 1, f"{p}.max_sessions_per_day", errors)
            check_availability(t["availability"], n_days, n_slots, f"{p}.availability", errors)

    rooms = x["rooms"]
    check(isinstance(rooms, list) and rooms,
          "instance.rooms : liste non vide attendue", errors)
    room_ids = set()
    if isinstance(rooms, list):
        for i, r in enumerate(rooms):
            p = f"instance.rooms[{i}]"
            check_keys(r, ROOM_KEYS, p, errors)
            if not isinstance(r, dict):
                continue
            check_str(r["id"], f"{p}.id", errors)
            check(r["id"] not in room_ids, f"{p}.id : identifiant en double", errors)
            room_ids.add(r["id"])
            if "capacity" in r:
                check_is_int(r["capacity"], 1, f"{p}.capacity", errors)
            check_is_int(r["max_sessions_per_day"], 1, f"{p}.max_sessions_per_day", errors)
            check_availability(r["availability"], n_days, n_slots, f"{p}.availability", errors)

    students = x["students"]
    check(isinstance(students, list) and students,
          "instance.students : liste non vide attendue", errors)
    student_ids = set()
    if isinstance(students, list):
        for i, s in enumerate(students):
            p = f"instance.students[{i}]"
            check_keys(s, STUDENT_KEYS, p, errors)
            if not isinstance(s, dict):
                continue
            check_str(s["id"], f"{p}.id", errors)
            check(s["id"] not in student_ids, f"{p}.id : identifiant en double", errors)
            student_ids.add(s["id"])
            check(s["domain"] in domain_set, f"{p}.domain : domaine inconnu", errors)
            check(s["supervisor_id"] in teacher_ids,
                  f"{p}.supervisor_id : enseignant inconnu", errors)
            check(isinstance(s["eligible_final"], bool),
                  f"{p}.eligible_final : booléen attendu", errors)
            check_availability(s["availability"], n_days, n_slots, f"{p}.availability", errors)


def validate_solution_v3(s, inst, errors, warnings):
    """Contrôles structurels calqués sur structuralSolution() de l'outil."""
    check_keys(s, SOLUTION_KEYS, "solution", errors)
    if not isinstance(s, dict) or errors:
        return
    check(s["instance_id"] == inst["instance_id"],
          f"solution.instance_id : « {s['instance_id']} » ne correspond pas à "
          f"« {inst['instance_id']} »", errors)
    sessions = s["sessions"]
    check(isinstance(sessions, list), "solution.sessions : liste attendue", errors)
    if not isinstance(sessions, list):
        return
    room_ids = {r["id"] for r in inst["rooms"]}
    student_ids = {st["id"] for st in inst["students"]}
    teacher_roles = {t["id"]: set(t["eligible_roles"]) for t in inst["teachers"]}
    for i, sess in enumerate(sessions):
        p = f"solution.sessions[{i}]"
        check_keys(sess, SESSION_KEYS, p, errors)
        if not isinstance(sess, dict):
            continue
        for k in ("student_id", "president_id", "examiner_id"):
            check_str(sess[k], f"{p}.{k}", errors)
        check(sess["phase"] in PHASES, f"{p}.phase : predefence ou final attendu", errors)
        if sess["phase"] == "predefence":
            check(sess["room_id"] is None,
                  f"{p}.room_id : null obligatoire pour une présoutenance en ligne", errors)
        else:
            check(isinstance(sess["room_id"], str) and sess["room_id"],
                  f"{p}.room_id : identifiant de salle requis pour une finale", errors)
            if isinstance(sess["room_id"], str):
                check(sess["room_id"] in room_ids,
                      f"{p}.room_id : salle inconnue « {sess['room_id']} »", errors)
        check(sess["student_id"] in student_ids,
              f"{p}.student_id : étudiant inconnu « {sess['student_id']} »", errors)
        for k in ("day", "slot"):
            check_is_int(sess[k], 0, f"{p}.{k}", errors)
        if isinstance(sess["day"], int) and not isinstance(sess["day"], bool):
            check(0 <= sess["day"] < inst["days"], f"{p}.day : hors de l'horizon", errors)
            period = inst["predefence_days"] if sess["phase"] == "predefence" \
                else inst["final_defence_days"]
            if sess["day"] not in period:
                warnings.append(
                    f"{p}.day : jour {sess['day']} hors de la période « "
                    f"{sess['phase']} » (l'outil l'affichera comme conflit)")
        if isinstance(sess["slot"], int) and not isinstance(sess["slot"], bool):
            check(0 <= sess["slot"] < inst["slots_per_day"],
                  f"{p}.slot : hors de l'horizon", errors)
        for k in ("president_id", "examiner_id"):
            if sess[k] in teacher_roles:
                role = "president" if k == "president_id" else "examiner"
                if role not in teacher_roles[sess[k]]:
                    warnings.append(
                        f"{p}.{k} : « {sess[k]} » n'est pas habilité « {role} » "
                        "(l'outil l'affichera comme conflit)")


def convert_instance(inst: dict) -> dict:
    out = dict(inst)
    out["schema_version"] = "3.0"
    rooms = []
    for r in out["rooms"]:
        rr = dict(r)
        rr.setdefault("capacity", 4)
        rooms.append(rr)
    out["rooms"] = rooms
    return out


def convert_solution(sol: dict) -> dict:
    out = dict(sol)
    out["schema_version"] = "3.0"
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Convertit une instance/solution v4.0 en fichiers "
                    "schéma 3.0 pour le visualiseur en ligne du chargé.")
    ap.add_argument("--instance", required=True,
                    help="fichier d'instance v4.0 (ex. data/small_01.json)")
    ap.add_argument("--solutions", nargs="*", default=[],
                    help="fichiers de solution v4.0 associés (facultatif)")
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help=f"dossier de sortie (défaut : {DEFAULT_OUT})")
    args = ap.parse_args()

    inst_path = Path(args.instance)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    inst = load_json_strict(inst_path)
    src_version = inst.get("schema_version")

    inst_out = convert_instance(inst)
    errors: list[str] = []
    warnings: list[str] = []
    validate_instance_v3(inst_out, errors, src_version)
    if errors:
        for e in errors:
            print(f"  ERREUR instance : {e}")
        raise SystemExit("Conversion annulée : instance non conforme au schéma 3.0.")
    inst_name = f"{inst['instance_id']}.instance.viz.json"
    inst_file = out_dir / inst_name
    inst_file.write_text(
        json.dumps(inst_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] instance  -> {inst_file.relative_to(ROOT)}")

    if src_version != "4.0":
        print(f"  (note) instance déjà en schéma « {src_version} », copie conforme écrite.")

    for sol_path in (Path(p) for p in args.solutions):
        sol = load_json_strict(sol_path)
        errors, warnings = [], []
        validate_solution_v3(sol, inst, errors, warnings)
        if errors:
            print(f"[REJET] {sol_path.name} — le visualiseur refuserait ce fichier :")
            for e in errors:
                print(f"  ERREUR : {e}")
            continue
        sol_out = convert_solution(sol)
        sol_file = out_dir / f"{sol_path.stem}.solution.viz.json"
        sol_file.write_text(
            json.dumps(sol_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] solution -> {sol_file.relative_to(ROOT)}")
        for w in warnings:
            print(f"  (attention) {w}")

    print(f"\nChargement sur la plateforme, dans cet ordre : "
          f"1) {inst_name}  2) la solution souhaitée (facultatif).")


if __name__ == "__main__":
    main()
