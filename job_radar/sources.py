"""Fuentes de oportunidades. Cada fuente separa la descarga (fetch_*) del análisis (parse_*),
para poder probar el análisis con HTML/JSON de ejemplo sin tocar la red."""
import html
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from .http import get, get_json
from .scoring import in_budget, lead

SUBREDDITS = ["forhire", "freelance_forhire", "DoneDirtCheap", "hiring", "jobbit"]
HIRING_TAG = re.compile(r"\[(hiring|task|busco|contrato)\]", re.I)
FREELANCER_QUERIES = ["python script", "web scraping", "automation script", "bug fix", "api integration", "bot",
                      # nichos: menos competencia, mismo tipo de trabajo
                      "google apps script", "n8n", "zapier", "airtable", "excel vba macro", "chrome extension",
                      "pdf data extraction", "ocr", "selenium", "playwright", "webhook", "telegram bot",
                      "data extraction", "google sheets", "flask", "fastapi"]
# La búsqueda de Freelancer es laxa: se exige al menos una categoría de desarrollo.
DEV_JOBS = re.compile(r"python|scrap|automation|api|javascript|node|php|excel|vba|google sheets|apps script|"
                      r"selenium|bot|zapier|n8n|airtable|chrome|data (processing|extraction|entry)|json|sql|"
                      r"software|web development|programming|script", re.I)
RATES = {"$": 1, "£": 1.3, "€": 1.1}  # aproximado, solo para filtrar por rango


def _text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", h))).strip(" |")


def to_usd(budget):
    m = re.search(r"([$£€])\s?([\d,]+)", budget or "")
    return round(float(m.group(2).replace(",", "")) * RATES[m.group(1)]) if m else None


# --- Freelancer.com (API pública) ---

def parse_freelancer(data):
    for p in data["result"]["projects"]:
        cur, bud = p["currency"], p["budget"]
        if not any(DEV_JOBS.search(j["name"]) for j in p.get("jobs") or []):
            continue
        top = bud.get("maximum") or bud["minimum"]
        usd = round(top * cur["exchange_rate"])
        if not in_budget(usd):
            continue
        ts = datetime.fromtimestamp(p["time_submitted"], timezone.utc).isoformat(timespec="minutes")
        yield lead("freelancer", p["title"], p.get("description") or p["preview_description"], "", ts,
                   f"https://www.freelancer.com/projects/{p['seo_url']}",
                   f"{cur['code']} {bud['minimum']:.0f}-{top:.0f}", p["bid_stats"]["bid_count"], usd)


def fetch_freelancer(query, limit=30):
    q = urllib.parse.urlencode({"query": query, "limit": limit, "project_types[]": "fixed",
                                "full_description": "true", "job_details": "true"})
    return parse_freelancer(get_json(f"https://www.freelancer.com/api/projects/0.1/projects/active/?{q}"))


# --- Workana (JSON incrustado en el HTML del listado) ---

def parse_workana(h):
    m = re.search(r":results-initials='([^']+)'", h) or re.search(r':results-initials="([^"]+)"', h)
    for r in json.loads(html.unescape(m.group(1)))["results"]:
        title = re.search(r'title="([^"]+)"', r["title"])
        desc = re.sub(r"<[^>]+>", " ", r["description"])
        if "Proyecto grande" in desc or "Proyecto mediano" in desc:
            continue
        yield lead("workana", title.group(1) if title else r["slug"], desc, r["authorName"], r["postedDate"],
                   f"https://www.workana.com/job/{r['slug']}", r["budget"],
                   int(re.sub(r"\D", "", r["totalBids"]) or 0))


def fetch_workana(page=1):
    return parse_workana(get(f"https://www.workana.com/jobs?category=it-programming&language=es&page={page}"))


# --- PeoplePerHour (tarjetas HTML) ---

def parse_peopleperhour(h):
    links = list(re.finditer(r'href="(https://www\.peopleperhour\.com/freelance-jobs/[^"]+-\d{6,})"', h))
    for i, m in enumerate(links):
        if i + 1 < len(links) and links[i + 1].group(1) == m.group(1):
            continue  # la tarjeta enlaza dos veces (imagen y título)
        end = links[i + 1].start() if i + 1 < len(links) else m.end() + 4000
        t = _text(h[h.find(">", m.end()) + 1:end])
        parts = [p.strip() for p in t.split("|") if p.strip()]
        price = re.search(r"([$£€][\d,]+)\s*\|?\s*(/hr)?", t)
        if not parts or not price or price.group(2):
            continue  # solo precio fijo
        usd = to_usd(price.group(1))
        if not usd or not in_budget(usd):
            continue
        bids = re.search(r"(\d+)[\s|]*proposals", t)
        author = re.search(r"\bby \| ([^|]+)", t)
        yield lead("peopleperhour", parts[0], parts[1] if len(parts) > 1 else "",
                   author.group(1).strip() if author else "", "", m.group(1), price.group(1),
                   int(bids.group(1)) if bids else None, usd)


def fetch_peopleperhour(page=1):
    return parse_peopleperhour(get("https://www.peopleperhour.com/freelance-jobs/technology-programming"
                                   + (f"?page={page}" if page > 1 else "")))


# --- Guru (bloques HTML) ---

def parse_guru(h):
    for blk in h.split('<div class="record jobRecord"')[1:]:
        title = re.search(r'jobRecord__title[^>]*>\s*<a[^>]*href="([^"&]+)[^"]*">([^<]+)', blk)
        raw_budget = re.search(r'jobRecord__budget">(.*?)</div>', blk, re.S)
        if not title or not raw_budget:
            continue
        budget = " ".join([x.strip() for x in _text(raw_budget.group(1)).split("|") if x.strip()][:2])
        if not budget.startswith("Fixed"):
            continue
        usd = to_usd(budget)
        if usd and not in_budget(usd):
            continue
        desc = re.search(r'jobRecord__desc[^>]*>(.*?)</p>', blk, re.S)
        bids = re.search(r"(\d+)(?:</strong>)?\s*Quotes? Received", blk)
        date = re.search(r"Posted <strong>(?:on )?([^<]+)", blk)
        yield lead("guru", html.unescape(title.group(2)), _text(desc.group(1)) if desc else "", "",
                   date.group(1) if date else "", "https://www.guru.com" + title.group(1), budget,
                   int(bids.group(1)) if bids else None, usd)


def fetch_guru(page=1):
    return parse_guru(get("https://www.guru.com/d/jobs/c/programming-development/"
                          + (f"pg/{page}/" if page > 1 else "")))


# --- RSS / Atom (Reddit y cualquier feed extra) ---

def parse_feed(xml_text, source):
    root = ET.fromstring(xml_text)
    atom = "{http://www.w3.org/2005/Atom}"
    for it in root.iter("item"):
        desc = re.sub(r"<[^>]+>", " ", html.unescape(it.findtext("description", "")))
        raw = it.findtext("pubDate")
        ts = parsedate_to_datetime(raw).isoformat(timespec="minutes") if raw else ""
        author = it.findtext("author") or it.findtext("{http://purl.org/dc/elements/1.1/}creator") or ""
        yield lead(source, it.findtext("title", ""), desc, author, ts, it.findtext("link", ""))
    for e in root.iter(f"{atom}entry"):
        link = e.find(f"{atom}link")
        desc = re.sub(r"<[^>]+>", " ", html.unescape(e.findtext(f"{atom}content", "") or ""))
        yield lead(source, e.findtext(f"{atom}title", ""), desc, e.findtext(f"{atom}author/{atom}name", ""),
                   e.findtext(f"{atom}updated", ""), link.get("href", "") if link is not None else "")


def fetch_rss(url):
    return parse_feed(get(url), url)


def fetch_reddit(subs=SUBREDDITS, limit=100):
    # Una sola petición multi-subreddit al feed Atom (el .json pide OAuth y varias seguidas dan 429).
    for l in fetch_rss(f"https://www.reddit.com/r/{'+'.join(subs)}/new/.rss?limit={limit}"):
        if HIRING_TAG.search(l["title"]):
            sub = re.search(r"/r/(\w+)/", l["url"])
            l.update(source=f"r/{sub.group(1) if sub else 'reddit'}", author=l["author"].removeprefix("/u/"))
            yield l
