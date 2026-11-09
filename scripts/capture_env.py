#!/usr/bin/env python3
"""Consigner les caractéristiques d'une machine (P1) — reproductibilité.

Produit results/environment/<hostname>.json avec :
  hostname, os, cpu, cores (logiques/physiques si trouvés), ram_gb,
  python, packages (numpy/scipy/pandas/matplotlib/ortools si installés),
  thread_env (OMP/MKL/OPENBLAS/NUMEXPR/PYTHONHASHSEED), git_commit,
  captured_at.

Usage :
    python scripts/capture_env.py                # décrit la machine courante
    python scripts/capture_env.py --tag campagne # results/environment/campagne.json
Aucune dépendance externe requise ; dégradation silencieuse si une donnée est
indisponible (champ null) plutôt que de faire planter la capture.
"""
from __future__ import annotations

import ctypes
import json
import os
import platform
import socket
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("numpy", "scipy", "pandas", "matplotlib", "ortools")
THREAD_VARS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
               "NUMEXPR_NUM_THREADS", "PYTHONHASHSEED")


def _logical_cores() -> int | None:
    return os.cpu_count()


def _physical_cores_windows() -> int | None:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).NumberOfCores"],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        return int(out) if out.isdigit() else None
    except Exception:
        return None


def _processor_name() -> str | None:
    # Sous Windows, PROCESSOR_IDENTIFIER est stable et fiable.
    ident = os.environ.get("PROCESSOR_IDENTIFIER")
    if ident:
        return ident
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).Name"],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        return out or None
    except Exception:
        return None


def _ram_gb() -> float | None:
    try:
        # API Windows n°1 : RAM physiquement installée, retournée en KILO-OCTETS
        # (MSDN). Ex. : 16 Go => 16 777 216 ; diviser par 1024**2 pour obtenir
        # des Go. Erreur historique (bug #1 du projet) : diviser par 1024**3
        # comme si la valeur était en octets, d'où ram_gb = 0.0.
        kilo = ctypes.c_ulonglong(0)
        ok = ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(
            ctypes.byref(kilo)
        )
        if ok and kilo.value:
            gb = kilo.value / 1024 / 1024  # Ko -> Go
            if 0.5 <= gb <= 4096:  # garde-fou : une config PC plausible
                return round(gb, 1)
    except Exception:
        pass
    try:  # Fallback : GlobalMemoryStatusEx, ullTotalPhys en OCTETS (RAM utilisable)
        class _StatusEx(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = _StatusEx()
        status.dwLength = ctypes.sizeof(_StatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            gb = status.ullTotalPhys / 1024 / 1024 / 1024  # octets -> Go
            if 0.5 <= gb <= 4096:
                return round(gb, 1)
    except Exception:
        pass
    return None  # donnée indisponible -> null dans le JSON (jamais 0)


def _git_commit(repo: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=15,
        )
        # Avant le premier commit, rev-parse affiche "HEAD" avec une erreur.
        if proc.returncode == 0 and proc.stdout.strip() and proc.stdout.strip() != "HEAD":
            return proc.stdout.strip()
        return None
    except Exception:
        return None


def _packages() -> dict:
    result = {}
    for name in PACKAGES:
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = None
    return result


def capture() -> dict:
    return {
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu": _processor_name(),
        "logical_cores": _logical_cores(),
        "physical_cores": _physical_cores_windows() if os.name == "nt" else None,
        "ram_gb": _ram_gb(),
        "python": platform.python_version(),
        "packages": _packages(),
        "thread_env": {key: os.environ.get(key) for key in THREAD_VARS},
        "git_commit": _git_commit(REPO_ROOT),
        "repo_root": str(REPO_ROOT),
        "captured_by": "scripts/capture_env.py",
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main(argv=None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", default=None,
                        help="suffixe du nom de fichier (défaut : hostname)")
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "results" / "environment"))
    args = parser.parse_args(argv)

    payload = capture()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.tag or payload["hostname"] or "machine"
    out_path = out_dir / f"{stem}.json"
    with open(out_path, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"[capture_env] fiches machine écrites : {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
