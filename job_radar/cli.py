"""job-radar: escanea varias plataformas y deja las micro-tareas mejor puntuadas.

Uso:
    python -m job_radar                       # todas las fuentes, top 15 en consola
    python -m job_radar --sources freelancer guru --top 5
    python -m job_radar --out leads.json --csv leads.csv --md leads.md
"""
import argparse
import csv
import json
import sys
import urllib.error
from pathlib import Path

from . import sources as src
from .scoring import rank

SOURCES = {
    "reddit": lambda: [(src.fetch_reddit, ())],
    "freelancer": lambda: [(src.fetch_freelancer, (q,)) for q in src.FREELANCER_QUERIES],
    "workana": lambda: [(src.fetch_workana, (p,)) for p in (1, 2)],
    "peopleperhour": lambda: [(src.fetch_peopleperhour, (p,)) for p in (1, 2, 3)],
    "guru": lambda: [(src.fetch_guru, (p,)) for p in (1, 2, 3)],
}
FIELDS = ["id", "score", "source", "title", "budget", "usd", "bids", "lang", "date", "url"]


def scan(names, rss=(), seen=frozenset()):
    jobs = [j for n in names for j in SOURCES[n]()] + [(src.fetch_rss, (u,)) for u in rss]
    found = []
    for fn, args in jobs:
        try:
            found += [l for l in fn(*args) if l["url"] not in seen]
        except urllib.error.HTTPError as e:
            print(f"[aviso] {fn.__name__}{args}: HTTP {e.code}", file=sys.stderr)
        except Exception as e:  # una fuente caída no detiene el escaneo
            print(f"[aviso] {fn.__name__}{args}: {e}", file=sys.stderr)
    return rank(found)


def to_markdown(leads):
    rows = ["| # | Puntos | Fuente | Proyecto | Presupuesto | Propuestas |", "|---|---|---|---|---|---|"]
    rows += [f"| {l['id']} | {l['score']} | {l['source']} | [{l['title'][:70].replace('|', '/')}]({l['url']}) "
             f"| {l['budget'] or '-'} | {l['bids'] if l['bids'] is not None else '-'} |" for l in leads]
    return "\n".join(rows) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="job_radar", description=__doc__.splitlines()[0])
    p.add_argument("--sources", nargs="+", choices=SOURCES, default=list(SOURCES))
    p.add_argument("--rss", nargs="*", default=[], help="feeds RSS/Atom extra")
    p.add_argument("--seen", type=Path, help="archivo con URLs ya revisadas (una por línea)")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--out", type=Path, help="guardar todos los resultados en JSON")
    p.add_argument("--csv", type=Path, help="guardar todos los resultados en CSV")
    p.add_argument("--md", type=Path, help="guardar el top en una tabla Markdown")
    a = p.parse_args(argv)

    seen = frozenset(a.seen.read_text("utf-8").split()) if a.seen and a.seen.exists() else frozenset()
    leads = scan(a.sources, a.rss, seen)
    if a.out:
        a.out.write_text(json.dumps(leads, ensure_ascii=False, indent=1), "utf-8")
    if a.csv:
        with a.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(leads)
    if a.md:
        a.md.write_text(to_markdown(leads[:a.top]), "utf-8")
    for l in leads[:a.top]:
        bids = l["bids"] if l["bids"] is not None else "-"
        print(f"#{l['id']} [{l['score']}] {l['budget'] or '-'} | propuestas: {bids} | {l['source']}\n"
              f"   {l['title']}\n   {l['url']}")
    print(f"\n{len(leads)} oportunidades")
    return 0
