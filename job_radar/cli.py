# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""job-radar: escanea varias plataformas y deja las micro-tareas mejor puntuadas.

Uso:
    job-radar                                 # todas las fuentes, top 15 en consola
    python -m job_radar --sources freelancer guru --top 5
    job-radar --seen seen.txt --update-seen --out leads.json --csv leads.csv --md leads.md --html sitio/index.html
"""
import argparse
import csv
import json
import sys
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from . import sources as src
from .dashboard import public_leads, render_dashboard, source_label
from .http import NET_ERRORS
from .scoring import rank

SOURCES = {
    "reddit": lambda: [(src.fetch_reddit, ())],
    "freelancer": lambda: [(src.fetch_freelancer, (q,)) for q in src.FREELANCER_QUERIES],
    "workana": lambda: [(src.fetch_workana, (p,)) for p in (1, 2)],
    "peopleperhour": lambda: [(src.fetch_peopleperhour, (p,)) for p in (1, 2, 3)],
    "guru": lambda: [(src.fetch_guru, (p,)) for p in (1, 2, 3)],
}
FIELDS = ["id", "score", "source", "title", "budget", "usd", "bids", "lang", "date", "url"]
FORMAT_ERRORS = (src.SourceFormatError, json.JSONDecodeError, ET.ParseError)


class AllSourcesFailedError(RuntimeError):
    """Ninguna fuente respondió durante el escaneo."""


def scan(names, rss=(), seen=frozenset()):
    jobs = [j for n in names for j in SOURCES[n]()] + [(src.fetch_rss, (u,)) for u in rss]
    found = []
    succeeded = 0
    for fn, args in jobs:
        try:
            items = list(fn(*args))
        except urllib.error.HTTPError as e:
            print(f"[aviso] {fn.__name__}{args}: HTTP {e.code}", file=sys.stderr)
        except NET_ERRORS as e:
            print(f"[aviso] {fn.__name__}{args}: error de red ({e})", file=sys.stderr)
        except FORMAT_ERRORS as e:
            print(f"[aviso] {fn.__name__}{args}: {e}", file=sys.stderr)
        else:
            succeeded += 1
            found += [item for item in items if item["url"] not in seen]
    if jobs and succeeded == 0:
        raise AllSourcesFailedError("ninguna fuente respondió durante el escaneo")
    return rank(found)


def to_markdown(leads):
    rows = ["| # | Puntos | Fuente | Proyecto | Presupuesto | Propuestas |", "|---|---|---|---|---|---|"]
    rows += [f"| {item['id']} | {item['score']} | {item['source']} "
             f"| [{item['title'][:70].replace('|', '/')}]({item['url']}) "
             f"| {item['budget'] or '-'} | {item['bids'] if item['bids'] is not None else '-'} |" for item in leads]
    return "\n".join(rows) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="job-radar", description=__doc__.splitlines()[0])
    p.add_argument("--sources", nargs="+", choices=SOURCES, default=list(SOURCES))
    p.add_argument("--rss", nargs="*", default=[], help="feeds RSS/Atom extra")
    p.add_argument("--seen", type=Path, help="archivo con URLs ya revisadas (una por línea)")
    p.add_argument("--update-seen", action="store_true",
                   help="añadir a --seen las URLs mostradas en esta ejecución")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--out", type=Path, help="guardar todos los resultados en JSON")
    p.add_argument("--csv", type=Path, help="guardar todos los resultados en CSV")
    p.add_argument("--md", type=Path, help="guardar el top en una tabla Markdown")
    p.add_argument("--html", type=Path, help="guardar el top en un tablero HTML autocontenido")
    p.add_argument("--public-json", type=Path,
                   help="guardar el top en JSON solo con los campos públicos del tablero")
    a = p.parse_args(argv)
    if a.update_seen and not a.seen:
        p.error("--update-seen requiere indicar --seen")

    existing = (
        [u.strip() for u in a.seen.read_text("utf-8").splitlines() if u.strip()]
        if a.seen and a.seen.exists() else []
    )
    seen = frozenset(existing)
    try:
        leads = scan(a.sources, a.rss, seen)
    except AllSourcesFailedError as e:
        print(f"[error] {e}", file=sys.stderr)
        return 1
    shown = leads[:a.top]
    if a.out:
        a.out.write_text(json.dumps(leads, ensure_ascii=False, indent=1), "utf-8")
    if a.csv:
        with a.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(leads)
    if a.md:
        a.md.write_text(to_markdown(shown), "utf-8")
    if a.html:
        a.html.parent.mkdir(parents=True, exist_ok=True)
        scanned_sources = [*a.sources, *(source_label(u) for u in a.rss)]
        a.html.write_text(render_dashboard(shown, datetime.now(timezone.utc), scanned_sources), "utf-8")
    if a.public_json:
        a.public_json.parent.mkdir(parents=True, exist_ok=True)
        a.public_json.write_text(json.dumps(public_leads(shown), ensure_ascii=False, indent=1), "utf-8")
    if a.update_seen:
        new_urls = [item["url"] for item in shown if item["url"] not in seen]
        updated = existing + new_urls
        if updated or not a.seen.exists():
            a.seen.write_text(("\n".join(updated) + "\n") if updated else "", "utf-8")
    for item in shown:
        bids = item["bids"] if item["bids"] is not None else "-"
        print(f"#{item['id']} [{item['score']}] {item['budget'] or '-'} | propuestas: {bids} | {item['source']}\n"
              f"   {item['title']}\n   {item['url']}")
    print(f"\n{len(leads)} oportunidades")
    return 0
