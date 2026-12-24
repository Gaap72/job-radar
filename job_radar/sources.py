# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Fuentes de oportunidades. Cada fuente separa la descarga (fetch_*) del análisis (parse_*),
para poder probar el análisis con HTML/JSON de ejemplo sin tocar la red."""
import html
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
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
RATES = {"$": 1, "US$": 1, "USD": 1, "£": 1.3, "GBP": 1.3, "€": 1.1, "EUR": 1.1}  # aproximado, para filtrar
MONTHS = {
    "jan": 1, "january": 1, "ene": 1, "enero": 1,
    "feb": 2, "february": 2, "febrero": 2,
    "mar": 3, "march": 3, "marzo": 3,
    "apr": 4, "april": 4, "abr": 4, "abril": 4,
    "may": 5, "mayo": 5,
    "jun": 6, "june": 6, "junio": 6,
    "jul": 7, "july": 7, "julio": 7,
    "aug": 8, "august": 8, "ago": 8, "agosto": 8,
    "sep": 9, "sept": 9, "september": 9, "septiembre": 9,
    "oct": 10, "october": 10, "octubre": 10,
    "nov": 11, "november": 11, "noviembre": 11,
    "dec": 12, "december": 12, "dic": 12, "diciembre": 12,
}


class SourceFormatError(ValueError):
    """El HTML, JSON o XML de una fuente no tiene el formato esperado."""


def _text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", h))).strip(" |")


def _parse_amount(num):
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", num):
        return float(num.replace(".", ""))
    if re.fullmatch(r"\d+,\d{1,2}", num):
        return float(num.replace(",", "."))
    return float(num.replace(",", ""))


def to_usd(budget):
    """Convierte un presupuesto a USD aproximados usando el máximo del rango."""
    if not budget:
        return None
    cur = re.search(r"US\$|[$£€]|\b(?:USD|GBP|EUR)\b", budget, re.I)
    if not cur:
        return None
    nums = re.findall(r"\d+(?:[.,]\d+)*", budget)
    if not nums:
        return None
    return round(max(_parse_amount(n) for n in nums) * RATES[cur.group(0).upper()])


def normalize_date(raw, now=None):
    """Normaliza fechas heterogéneas a ISO 8601 (UTC) o devuelve '' si no se pueden leer."""
    text = (raw or "").strip()
    if not text:
        return ""
    ref = now or datetime.now(timezone.utc)
    if re.match(r"^\d{4}-\d{2}-\d{2}", text):
        try:
            s = text[:-1] + "+00:00" if text.endswith("Z") else text
            dt = datetime.fromisoformat(s)
            if len(text) == 10:
                return text
            dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            return dt.isoformat(timespec="minutes")
        except ValueError:
            return ""
    low = text.lower()
    if low in ("hoy", "today"):
        return ref.date().isoformat()
    if low in ("ayer", "yesterday"):
        return (ref - timedelta(days=1)).date().isoformat()
    if m := re.fullmatch(r"hace\s+(\d+)\s+(minuto|minutos|hora|horas|d[ií]a|d[ií]as|semana|semanas)", low):
        n, unit = int(m.group(1)), m.group(2)
        if unit.startswith("min"):
            return (ref - timedelta(minutes=n)).isoformat(timespec="minutes")
        if unit.startswith("hora"):
            return (ref - timedelta(hours=n)).isoformat(timespec="minutes")
        days = n * 7 if unit.startswith("semana") else n
        return (ref - timedelta(days=days)).date().isoformat()
    if m := re.fullmatch(r"(\d+)\s+(minute|minutes|hour|hours|day|days|week|weeks)\s+ago", low):
        n, unit = int(m.group(1)), m.group(2)
        if unit.startswith("min"):
            return (ref - timedelta(minutes=n)).isoformat(timespec="minutes")
        if unit.startswith("hour"):
            return (ref - timedelta(hours=n)).isoformat(timespec="minutes")
        days = n * 7 if unit.startswith("week") else n
        return (ref - timedelta(days=days)).date().isoformat()
    if m := re.fullmatch(r"([a-záéíóú]+)\.?\s+(\d{1,2}),?\s+(\d{4})", low):
        month = MONTHS.get(m.group(1))
        if month:
            try:
                return datetime(int(m.group(3)), month, int(m.group(2))).date().isoformat()
            except ValueError:
                return ""
    if m := re.fullmatch(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\.?\s+(?:de\s+)?(\d{4})", low):
        month = MONTHS.get(m.group(2))
        if month:
            try:
                return datetime(int(m.group(3)), month, int(m.group(1))).date().isoformat()
            except ValueError:
                return ""
    try:
        dt = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return ""
    dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return dt.isoformat(timespec="minutes")


# --- Freelancer.com (API pública) ---

def parse_freelancer(data):
    try:
        projects = data["result"]["projects"]
        if not isinstance(projects, list):
            raise TypeError("projects no es una lista")
    except (KeyError, TypeError) as e:
        raise SourceFormatError("Freelancer: el formato de la respuesta cambió") from e
    for p in projects:
        try:
            cur, bud = p["currency"], p["budget"]
            if not any(DEV_JOBS.search(j["name"]) for j in p.get("jobs") or []):
                continue
            top = bud.get("maximum") or bud["minimum"]
            usd = round(top * cur["exchange_rate"])
            if not in_budget(usd):
                continue
            ts = datetime.fromtimestamp(p["time_submitted"], timezone.utc).isoformat(timespec="minutes")
            item = lead("freelancer", p["title"], p.get("description") or p["preview_description"], "", ts,
                        f"https://www.freelancer.com/projects/{p['seo_url']}",
                        f"{cur['code']} {bud['minimum']:.0f}-{top:.0f}", p["bid_stats"]["bid_count"], usd)
        except (KeyError, TypeError, AttributeError) as e:
            raise SourceFormatError("Freelancer: el formato de la respuesta cambió") from e
        yield item


def fetch_freelancer(query, limit=30):
    q = urllib.parse.urlencode({"query": query, "limit": limit, "project_types[]": "fixed",
                                "full_description": "true", "job_details": "true"})
    try:
        data = get_json(f"https://www.freelancer.com/api/projects/0.1/projects/active/?{q}")
    except json.JSONDecodeError as e:
        raise SourceFormatError("Freelancer: la respuesta no es JSON válido") from e
    return parse_freelancer(data)


# --- Workana (JSON incrustado en el HTML del listado) ---

def parse_workana(h):
    m = re.search(r":results-initials='([^']+)'", h) or re.search(r':results-initials="([^"]+)"', h)
    if not m:
        raise SourceFormatError("Workana: el formato de la página cambió")
    try:
        results = json.loads(html.unescape(m.group(1)))["results"]
        if not isinstance(results, list):
            raise TypeError("results no es una lista")
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise SourceFormatError("Workana: el formato de la página cambió") from e
    for r in results:
        try:
            title = re.search(r'title="([^"]+)"', r["title"])
            desc = re.sub(r"<[^>]+>", " ", r["description"])
            if "Proyecto grande" in desc or "Proyecto mediano" in desc:
                continue
            usd = to_usd(r.get("budget"))
            if not in_budget(usd):
                continue
            item = lead("workana", title.group(1) if title else r["slug"], desc, r["authorName"],
                        normalize_date(r.get("postedDate")),
                        f"https://www.workana.com/job/{r['slug']}", r.get("budget"),
                        int(re.sub(r"\D", "", r["totalBids"]) or 0), usd)
        except (KeyError, TypeError, AttributeError) as e:
            raise SourceFormatError("Workana: el formato de la página cambió") from e
        yield item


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
        if not in_budget(usd):
            continue
        desc = re.search(r'jobRecord__desc[^>]*>(.*?)</p>', blk, re.S)
        bids = re.search(r"(\d+)(?:</strong>)?\s*Quotes? Received", blk)
        date = re.search(r"Posted <strong>(?:on )?([^<]+)", blk)
        yield lead("guru", html.unescape(title.group(2)), _text(desc.group(1)) if desc else "", "",
                   normalize_date(date.group(1)) if date else "", "https://www.guru.com" + title.group(1), budget,
                   int(bids.group(1)) if bids else None, usd)


def fetch_guru(page=1):
    return parse_guru(get("https://www.guru.com/d/jobs/c/programming-development/"
                          + (f"pg/{page}/" if page > 1 else "")))


# --- RSS / Atom (Reddit y cualquier feed extra) ---

def parse_feed(xml_text, source):
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise SourceFormatError(f"{source}: feed XML inválido") from e
    atom = "{http://www.w3.org/2005/Atom}"
    for it in root.iter("item"):
        desc = re.sub(r"<[^>]+>", " ", html.unescape(it.findtext("description", "")))
        ts = normalize_date(it.findtext("pubDate"))
        author = it.findtext("author") or it.findtext("{http://purl.org/dc/elements/1.1/}creator") or ""
        yield lead(source, it.findtext("title", ""), desc, author, ts, it.findtext("link", ""))
    for e in root.iter(f"{atom}entry"):
        link = e.find(f"{atom}link")
        desc = re.sub(r"<[^>]+>", " ", html.unescape(e.findtext(f"{atom}content", "") or ""))
        ts = normalize_date(e.findtext(f"{atom}updated", "") or e.findtext(f"{atom}published", ""))
        yield lead(source, e.findtext(f"{atom}title", ""), desc, e.findtext(f"{atom}author/{atom}name", ""),
                   ts, link.get("href", "") if link is not None else "")


def fetch_rss(url):
    return parse_feed(get(url), url)


def fetch_reddit(subs=SUBREDDITS, limit=100):
    # Una sola petición multi-subreddit al feed Atom (el .json pide OAuth y varias seguidas dan 429).
    for item in fetch_rss(f"https://www.reddit.com/r/{'+'.join(subs)}/new/.rss?limit={limit}"):
        if HIRING_TAG.search(item["title"]):
            sub = re.search(r"/r/(\w+)/", item["url"])
            item.update(source=f"r/{sub.group(1) if sub else 'reddit'}", author=item["author"].removeprefix("/u/"))
            yield item
