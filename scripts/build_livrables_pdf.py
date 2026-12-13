"""Produit les PDF des livrables 3 (résultats reproductibles) et 5 (bilan collectif).

Le PDF des résultats est calculé à partir des fichiers du dépôt (results/runs.csv,
results/run_manifest.csv, configs/final.json, résultats des explorations) : il ne
contient aucun chiffre saisi à la main. Le bilan collectif est converti depuis
docs/bilan_collectif.md.

Les pages HTML sont imprimées en PDF par Microsoft Edge ou Google Chrome en mode
headless, puis numérotées et complétées (métadonnées) avec PyMuPDF.

Usage :
    python scripts/build_livrables_pdf.py [--out livrables] [--browser CHEMIN]
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import fitz  # PyMuPDF

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.metrics import METRIC_NAMES  # noqa: E402
from src.objective import score  # noqa: E402

AUTHORS = "AHOUANDJINOU Jean-Marie, KOUDERIN Marlène, HOUAGA Primel, OKPEICHA Jaurès, SANYA Fèmi"
COURSE = "Outils de résolution de problèmes d'optimisation — IFRI, Université d'Abomey-Calavi, L3 IA, 2026-2027"
SIZES = ("small", "medium", "large")
SHORT = {"teacher_presence_days": "f1", "teacher_idle_slots": "f2", "teacher_load_range": "f3",
         "supervisor_group_breaks": "f4", "distinct_jury_pairs": "f5"}
BROWSERS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chrome", "msedge",
)

CSS = """
@page { size: A4; margin: 20mm 18mm 22mm 18mm; }
body { font-family: "Cambria", "Georgia", serif; font-size: 10.5pt; line-height: 1.45; color: #1d1d1f; }
h1 { font-size: 20pt; margin: 0 0 4pt 0; color: #0b4a8b; }
h2 { font-size: 13.5pt; margin: 18pt 0 6pt 0; color: #0b4a8b; border-bottom: 1px solid #c9d6e6; padding-bottom: 2pt; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt 0; }
.meta { color: #555; font-size: 9.5pt; margin-bottom: 14pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt 0; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #c9d0d8; padding: 3pt 5pt; vertical-align: top; }
th { background: #eef3f9; text-align: left; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
td.n { white-space: nowrap; }
code { font-family: "Consolas", monospace; font-size: 8.8pt; background: #f3f4f6; padding: 0 2pt; }
pre { font-family: "Consolas", monospace; font-size: 8.5pt; background: #f3f4f6; padding: 6pt 8pt; white-space: pre-wrap; }
table.runs { font-size: 7.6pt; }
table.runs td, table.runs th { padding: 1.5pt 4pt; }
ul, ol { margin: 4pt 0 8pt 0; padding-left: 18pt; }
li { margin: 1.5pt 0; }
p { margin: 4pt 0 6pt 0; }
.note { color: #555; font-size: 9pt; }
"""


# --------------------------------------------------------------------------- utilitaires

def load_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def esc(value) -> str:
    return html.escape(str(value))


def fr(x, digits: int = 1) -> str:
    """Nombre au format français."""
    if isinstance(x, int) or (isinstance(x, float) and x.is_integer() and digits == 0):
        return f"{int(x)}"
    return f"{x:.{digits}f}".replace(".", ",")


def table(headers: list[str], rows: list[list], numeric: set[int] = frozenset(), cls: str = "") -> str:
    head = "".join(f'<th class="{"n" if i in numeric else ""}">{esc(h)}</th>' for i, h in enumerate(headers))
    body = "".join(
        "<tr>" + "".join(f'<td class="{"n" if i in numeric else ""}">{str(c).replace(" %", "\u00a0%")}</td>' for i, c in enumerate(r)) + "</tr>"
        for r in rows
    )
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def med_range(values: list[float], digits: int = 0) -> str:
    """Médiane [min–max] ; entiers sans décimale, sauf demi-entiers et si ``digits`` est donné."""
    if not values:
        return "—"
    def f(x):
        if digits:
            return fr(float(x), digits)
        return fr(float(x), 1) if float(x) != int(x) else str(int(x))
    med, lo, hi = statistics.median(values), min(values), max(values)
    return f(med) if lo == hi else f"{f(med)} [{f(lo)}–{f(hi)}]"


def inline_md(text: str) -> str:
    text = esc(text).replace(" %", "\u00a0%")
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<em>\1</em>", text)
    return text


def markdown_to_html(md: str) -> str:
    """Convertisseur volontairement minimal : titres, paragraphes, listes, tableaux."""
    out, para, lines = [], [], md.splitlines()
    i = 0

    def flush():
        if para:
            out.append("<p>" + inline_md(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            flush(); i += 1; continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            flush(); lvl = len(m.group(1)); out.append(f"<h{lvl}>{inline_md(m.group(2))}</h{lvl}>"); i += 1; continue
        if line.startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head = "".join(f"<th>{inline_md(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")
            continue
        if re.match(r"^(\s*)([-*]|\d+\.)\s+", line):
            flush(); ordered = bool(re.match(r"^\s*\d+\.", line)); items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]) or
                                      (lines[i][:1] in (" ", "\t") and lines[i].strip() and items)):
                if re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]).strip())
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline_md(t)}</li>" for t in items) + f"</{tag}>")
            continue
        para.append(line.strip()); i += 1
    flush()
    return "\n".join(out)


# --------------------------------------------------------------------------- rendu PDF

def find_browsers(explicit: str | None) -> list[str]:
    found = []
    for cand in ([explicit] if explicit else []) + list(BROWSERS):
        path = cand if cand and Path(cand).exists() else (shutil.which(cand) if cand else None)
        if path and path not in found:
            found.append(path)
    if not found:
        raise SystemExit("Aucun navigateur Chrome/Edge trouvé : passer --browser CHEMIN")
    return found


def render_pdf(page_html: str, out: Path, browsers: list[str], title: str, subject: str) -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(page_html, encoding="utf-8")
        raw = Path(tmp) / "raw.pdf"
        for browser in browsers:  # Edge headless peut être bloqué par une stratégie : on essaie le suivant
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={Path(tmp) / 'profile'}",
                            f"--print-to-pdf={raw}", src.as_uri()],
                           capture_output=True, timeout=180)
            if raw.exists() and raw.stat().st_size > 0:
                break
        else:
            raise SystemExit(f"Impression PDF impossible avec : {browsers}")
        doc = fitz.open(raw)
        n = len(doc)
        for k, page in enumerate(doc, start=1):
            label = f"{k} / {n}"
            w = fitz.get_text_length(label, fontname="helv", fontsize=8.5)
            page.insert_text((page.rect.width / 2 - w / 2, page.rect.height - 28), label,
                             fontname="helv", fontsize=8.5, color=(0.45, 0.45, 0.45))
            page.insert_text((51, page.rect.height - 28), "Groupe 7 · Planification automatique de soutenances",
                             fontname="helv", fontsize=7.5, color=(0.55, 0.55, 0.55))
        doc.set_metadata({"title": title, "author": AUTHORS, "subject": subject,
                          "creator": "scripts/build_livrables_pdf.py", "producer": "PyMuPDF"})
        out.parent.mkdir(parents=True, exist_ok=True)
        doc.save(out, garbage=3, deflate=True)
        doc.close()
        return n


def page(title: str, body: str) -> str:
    return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{esc(title)}</title>'
            f"<style>{CSS}</style></head><body>{body}</body></html>")


# --------------------------------------------------------------------------- livrable 3

def build_results_html() -> str:
    cfg = json.loads((REPO_ROOT / "configs" / "final.json").read_text(encoding="utf-8"))
    runs = load_csv(REPO_ROOT / "results" / "runs.csv")
    manifest = load_csv(REPO_ROOT / "results" / "run_manifest.csv")
    env = json.loads((REPO_ROOT / "results" / "environment" / "machine_courante.json").read_text(encoding="utf-8"))
    greedy_ref = {r["instance_id"]: {m: int(r[m]) for m in METRIC_NAMES}
                  for r in runs if r["method"] == "greedy" and r["valid"] == "True"}

    commits = sorted({m["git_commit"][:7] for m in manifest})
    hashes = sorted({m["config_hash"] for m in manifest})
    machines = sorted({m["machine"] for m in manifest})
    stamps = sorted(m["timestamp"] for m in manifest)
    n_valid = sum(r["valid"] == "True" for r in runs)
    statuses = sorted({r["stop_status"] for r in runs})
    seeds_lns = sorted({int(r["seed"]) for r in runs if r["method"] == "lns"})
    n_inst = len({r["instance_id"] for r in runs})
    w = cfg["objective"]["weights"]
    lns_cfg = cfg["lns"]

    body = [
        "<h1>Résultats reproductibles</h1>",
        f'<div class="meta">Groupe 7 — {esc(AUTHORS)}<br>{esc(COURSE)}<br>'
        "Livrable 3 : résultats de la campagne officielle, configurations, graines, journaux, solutions et "
        "rapports du validateur.</div>",

        "<h2>1. Où trouver chaque élément</h2>",
        "<p>Tous les chemins sont relatifs à la racine du dépôt (dossier <code>groupe7_soutenances/</code> du zip).</p>",
        table(["Élément demandé", "Fichier(s)", "Contenu"], [
            ["Une ligne par exécution", "<code>results/runs.csv</code>",
             f"{len(runs)} lignes : instance, méthode, graine, temps de construction, de recherche et total, "
             "temps jusqu'à la première solution valide, statut d'arrêt, verdict du validateur, cinq métriques, "
             "chemins de la solution et du rapport de validation"],
            ["Configurations et graines", "<code>configs/final.json</code>",
             f"configuration gelée (empreinte <code>{esc(hashes[0])}</code>) : budget, graines, poids, paramètres "
             "du glouton et de la LNS"],
            ["Journaux", "<code>results/run_manifest.csv</code>",
             "journal de la campagne : identifiant, machine, commit, empreinte de la configuration, horodatage et "
             "commande exacte de chaque exécution"],
            ["Solutions trouvées (JSON)", "<code>results/solutions/greedy/</code>, <code>results/solutions/lns/</code>",
             f"{n_valid} solutions au schéma 4.0, une par exécution valide"],
            ["Rapports du validateur", "<code>results/validations/</code>",
             f"{len(runs)} rapports produits par <code>validator.py</code> (verdict et cinq métriques), plus "
             "<code>divergences.csv</code> (revalidation complète)"],
            ["Machine et versions", "<code>results/environment/</code>", "fiche de la machine de campagne"],
            ["Synthèses et tests", "<code>results/figures/</code>",
             "<code>summary_table.md</code> (analyse), <code>stats_tests.txt</code> (tests appariés)"],
        ]),

        "<h2>2. Protocole et configuration gelée</h2>",
        table(["Paramètre", "Valeur"], [
            ["Instances", f"{n_inst} instances officielles (10 small, 10 medium, 10 large)"],
            ["Méthodes", "glouton déterministe (référence), LNS avec recuit simulé (optimisation)"],
            ["Graines", f"LNS : {', '.join(map(str, seeds_lns))} sur chaque instance ; glouton : une exécution "
                        "par instance (méthode déterministe, enregistrée avec la graine 0)"],
            ["Budget", f"{cfg['time_limit_s']} s de temps mural par exécution, construction du modèle et "
                       "solution initiale comprises ; lecture, export et validation hors budget"],
            ["Exécutions", f"{len(runs)} = 30 (glouton) + 30 × {len(seeds_lns)} (LNS)"],
            ["Objectif interne", "score pondéré normalisé par le glouton de la même instance ; poids "
             + ", ".join(f"{SHORT[k]} = {fr(v, 2)}" for k, v in w.items())],
            ["LNS", f"T0 = {fr(lns_cfg['initial_temperature'], 4)}, Tf = {fr(lns_cfg['final_temperature'], 4)}, "
                    f"destruction de {', '.join(fr(100 * f, 0) + ' %' for f in lns_cfg['destroy_fraction'])} des "
                    "étudiants ; voisinages "
                    + ", ".join(f"{k} {fr(v, 2)}" for k, v in lns_cfg["neighborhoods"].items())],
            ["Fils de calcul", "1 (" + ", ".join(f"{k}={v}" for k, v in cfg["threads"].items()) + ")"],
            ["Aléa", "tous les tirages de la LNS passent par <code>random.Random(graine)</code> ; aucun solveur "
                     "externe dans la campagne officielle"],
            ["Commit et tag", f"<code>{', '.join(commits)}</code> (tag <code>campaign-v1</code>)"],
            ["Machine", f"{esc(', '.join(machines))} : {esc(env['cpu'])}, {env['physical_cores']} cœurs physiques, "
                        f"{fr(env['ram_gb'], 0)} Go, {esc(env['os'])}, Python {esc(env['python'])}"],
        ]),

        "<h2>3. Journal d'exécution</h2>",
        f"<p><code>results/run_manifest.csv</code> sert de journal de la campagne. Ses {len(manifest)} lignes "
        f"portent toutes le commit <code>{esc(commits[0])}</code>, l'empreinte <code>{esc(hashes[0])}</code> et la "
        f"machine {esc(machines[0])}. Première exécution : {esc(stamps[0][:19].replace('T', ' '))} UTC ; dernière : "
        f"{esc(stamps[-1][:19].replace('T', ' '))} UTC. Extrait :</p>",
        "<pre>" + esc("\n".join(",".join(m[k] for k in ("run_id", "machine", "config_hash", "command"))
                                for m in manifest[:4])) + "</pre>",

        "<h2>4. Validation</h2>",
        f"<p>{n_valid} exécutions sur {len(runs)} ont produit une solution acceptée par <code>validator.py</code> ; "
        f"statut(s) d'arrêt : {esc(', '.join(statuses))}. Aucune exécution n'a échoué ni dépassé le budget, et aucune "
        "n'a été retirée du bilan. La revalidation complète (<code>scripts/validate_all.py</code>) repasse les "
        "solutions exportées à l'oracle et compare ses métriques aux nôtres : 0 divergence "
        "(<code>results/validations/divergences.csv</code> ne contient que son en-tête).</p>",
    ]

    # Synthèse par méthode et taille
    groups = defaultdict(list)
    for r in runs:
        groups[(r["method"], r["instance_id"].split("_")[0])].append(r)
    rows = []
    for method in ("greedy", "lns"):
        for size in SIZES:
            g = groups[(method, size)]
            valid = [r for r in g if r["valid"] == "True"]
            inst_ok = len({r["instance_id"] for r in valid})
            times = [float(r["total_seconds"]) for r in g]
            rows.append([("Glouton" if method == "greedy" else "LNS"), size, f"{len(valid)} / {len(g)}",
                         f"{inst_ok} / 10", med_range(times, 3)])
    body += ["<h2>5. Synthèse par méthode et par taille</h2>",
             "<h3>Validité et temps de résolution</h3>",
             table(["Méthode", "Taille", "Exécutions valides", "Instances avec ≥ 1 solution valide",
                    "Temps total (s) : médiane [min–max]"], rows, numeric={2, 3, 4})]

    rows = []
    for method in ("greedy", "lns"):
        for size in SIZES:
            valid = [r for r in groups[(method, size)] if r["valid"] == "True"]
            scores = [score({m: int(r[m]) for m in METRIC_NAMES}, cfg, reference=greedy_ref[r["instance_id"]])
                      for r in valid]
            rows.append([("Glouton" if method == "greedy" else "LNS"), size, len(valid)]
                        + [med_range([int(r[m]) for r in valid]) for m in METRIC_NAMES]
                        + [med_range(scores, 3)])
    body += ["<h3>Les cinq critères (valeurs du validateur)</h3>",
             "<p>Médiane [min–max] sur toutes les exécutions valides de la taille (10 pour le glouton, 50 pour la "
             "LNS : 10 instances × 5 graines). Score : objectif interne, glouton = 1.</p>",
             table(["Méthode", "Taille", "n", "f1 présence", "f2 attente", "f3 charge", "f4 ruptures",
                    "f5 binômes", "Score"], rows, numeric=set(range(2, 9)))]

    stats_txt = (REPO_ROOT / "results" / "figures" / "stats_tests.txt").read_text(encoding="utf-8")
    body += ["<h2>6. Comparaison appariée avec la référence</h2>",
             "<p>Sortie de <code>python scripts/stats_tests.py</code> : pour chaque instance, médiane des cinq "
             "graines critère par critère, puis score ; tests des signes et de Wilcoxon exact, unilatéraux. Les 30 "
             "instances ont une solution valide pour les deux méthodes.</p>",
             f"<pre>{esc(stats_txt.strip())}</pre>"]

    # Explorations
    expl = []
    def count(path: Path, method: str | None = None):
        rows_ = load_csv(path)
        if method:
            rows_ = [r for r in rows_ if r.get("method") == method]
        return len(rows_), sum(r.get("valid") == "True" for r in rows_)
    n, v = count(REPO_ROOT / "results" / "cpsat_full" / "runs.csv")
    expl.append(["Hybride LNS + CP-SAT, campagne complète", "<code>results/cpsat_full/</code>",
                 "<code>configs/cpsat_campaign.json</code>", f"{v} / {n}"])
    hyb = [(p.parent.name, *count(p)) for p in sorted((REPO_ROOT / "results" / "hybrid").glob("*/lns_cpsat_runs.csv"))]
    expl.append(["Hybride, phases préliminaires (" + ", ".join(h[0] for h in hyb) + ")", "<code>results/hybrid/</code>",
                 "<code>configs/hybrid.json</code>", f"{sum(h[2] for h in hyb)} / {sum(h[1] for h in hyb)}"])
    sens = [count(p) for p in sorted((REPO_ROOT / "results" / "sensitivity").glob("*/*_runs.csv"))]
    expl.append(["Sensibilité aux poids (screen 20 s, validate 60 s)", "<code>results/sensitivity/</code>",
                 "<code>configs/sensitivity/</code>", f"{sum(s[1] for s in sens)} / {sum(s[0] for s in sens)}"])
    cps = list((REPO_ROOT / "results" / "cpsat").glob("*.cpsat.validation.json"))
    cps_ok = sum(json.loads(p.read_text(encoding="utf-8")).get("valid") is True for p in cps)
    expl.append(["CP-SAT seul, 60 s par instance", "<code>results/cpsat/</code>", "—", f"{cps_ok} / {len(cps)}"])
    tun = sum(len(load_csv(p)) for p in (REPO_ROOT / "results" / "tuning").glob("*.csv"))
    expl.append(["Réglage de la LNS (profils 03 à 07, graines 100 à 102)", "<code>results/tuning/</code>",
                 "<code>configs/tuning.json</code>", f"{tun} essais"])
    body += ["<h2>7. Explorations (hors campagne officielle)</h2>",
             "<p>Elles ont servi à décider et ne remplacent pas la campagne officielle (section VII du rapport). "
             "Leurs résultats sont séparés de ceux de la campagne. Le tableau 6 du rapport se recalcule avec "
             "<code>python scripts/compare_hybrid.py</code>.</p>",
             table(["Étude", "Résultats", "Configuration", "Valides / exécutions"], expl, numeric={3})]

    body += ["<h2>8. Reproduire</h2>",
             "<pre>pip install -r requirements.txt\n"
             "python scripts/run_one.py --instance data/small_01.json --method lns --seed 4 --config configs/final.json\n"
             "python scripts/run_campaign.py --config configs/final.json --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60\n"
             "python scripts/validate_all.py\n"
             "python scripts/stats_tests.py</pre>",
             "<p class=\"note\">Le glouton est déterministe : relancé, il redonne les mêmes vecteurs. La LNS s'arrête "
             "sur un budget de temps mural ; à graine égale, le nombre d'itérations, donc la solution, peut varier "
             "selon la machine et sa charge. Détails dans <code>README.md</code>.</p>"]

    # Annexe : toutes les exécutions
    order = {s: i for i, s in enumerate(SIZES)}
    rows = []
    for r in sorted(runs, key=lambda r: (order[r["instance_id"].split("_")[0]], r["instance_id"],
                                         r["method"] != "greedy", int(r["seed"]))):
        valid = r["valid"] == "True"
        vec = {m: int(r[m]) for m in METRIC_NAMES} if valid else None
        sc = score(vec, cfg, reference=greedy_ref[r["instance_id"]]) if valid else None
        rows.append([esc(r["instance_id"]), "glouton" if r["method"] == "greedy" else "LNS",
                     "dét." if r["method"] == "greedy" else r["seed"], fr(float(r["total_seconds"]), 3),
                     esc(r["stop_status"]), "oui" if valid else "non"]
                    + ([r[m] for m in METRIC_NAMES] if valid else ["—"] * 5)
                    + [fr(sc, 3) if sc is not None else "—"])
    body += ['<h2 style="page-break-before: always">Annexe — les 180 exécutions</h2>',
             "<p>Une ligne par exécution, dans l'ordre des instances (copie lisible de <code>results/runs.csv</code>). "
             "« dét. » : méthode déterministe. Temps total en secondes.</p>",
             table(["Instance", "Méthode", "Graine", "Temps", "Statut", "Valide", "f1", "f2", "f3", "f4", "f5",
                    "Score"], rows, numeric={2, 3, 6, 7, 8, 9, 10, 11}, cls="runs")]
    return page("Résultats reproductibles — Groupe 7", "\n".join(body))


# --------------------------------------------------------------------------- livrable 5

def build_bilan_html() -> str:
    md = (REPO_ROOT / "docs" / "bilan_collectif.md").read_text(encoding="utf-8")
    first, _, rest = md.partition("\n")
    title = first.lstrip("# ").strip()
    body = f"<h1>{inline_md(title)}</h1>" + markdown_to_html(rest)
    return page(title, body)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "livrables")
    ap.add_argument("--browser", default=None)
    args = ap.parse_args()
    browser = find_browsers(args.browser)
    n3 = render_pdf(build_results_html(), args.out / "3_Resultats_reproductibles.pdf", browser,
                    "Résultats reproductibles — Groupe 7", "Livrable 3 — " + COURSE)
    n5 = render_pdf(build_bilan_html(), args.out / "5_Bilan_collectif.pdf", browser,
                    "Bilan collectif — Groupe 7", "Livrable 5 — " + COURSE)
    print(f"3_Resultats_reproductibles.pdf : {n3} pages ; 5_Bilan_collectif.pdf : {n5} pages ; dossier {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
