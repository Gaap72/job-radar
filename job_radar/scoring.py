# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Puntuación de oportunidades: señal técnica, presupuesto, competencia e idioma."""
import re
from datetime import datetime, timezone

KEYWORDS = {
    "python script": 3, "web scraping": 3, "scraper": 3, "scrape": 3, "scraping": 3,
    "fix bug": 3, "bug fix": 3, "api integration": 3, "quick task": 3, "small task": 3,
    "automation": 2, "automate": 2, "bot": 2, "script": 2, "bug": 2, "python": 1, "api": 1,
    "quick": 1, "simple": 1,
    # español
    "automatizar": 2, "automatización": 2, "raspado": 3, "extraer datos": 3, "corregir error": 3,
    "arreglar": 2, "integración api": 3, "tarea rápida": 3, "urgente": 1,
}
ES_HINT = re.compile(r"\b(necesito|busco|programador|pago|tarea|urgente|que|para)\b", re.I)
# Empleos de largo plazo o proyectos grandes: fuera del alcance de una micro-tarea.
EXCLUDE = re.compile(
    r"\b(full[- ]?time|long[- ]?term|interview|video call|zoom|cofounder|co-founder|equity|"
    r"senior|salary|per year|annual|\d+\s*months?|mvp|saas|marketplace|mobile app|from scratch|"
    r"ongoing|team lead|hourly contract|per month|a month|/month|/mo|weekly pay|work from anywhere|"
    r"tiempo completo|largo plazo|entrevista|videollamada|proyecto grande|por mes|mensual|socio|"
    r"aplicaci[oó]n m[oó]vil|app m[oó]vil|project lead)\b",
    re.I)
# El puesto en sí no es de programación (aunque el producto sea técnico): siempre se descarta.
NON_DEV_ROLE = re.compile(
    r"\b(listeners?|pronunciation|pronunciaci[oó]n|voice actors?|locutor\w*|participants?|"
    r"participantes|field trial|focus group|beta testers?|testers? needed|"
    r"commission[- ]based|commission only|on commission|a comisi[oó]n|por comisi[oó]n|"
    r"vendedor\w*|sales reps?|cold call\w*|calling job|telemarket\w*|call cent(?:er|re)|"
    r"appointment sett\w*)\b",
    re.I)
# Trabajos de contenido que usan palabras como "script" (guion): se descartan salvo que haya
# una señal inequívoca de programación (STRONG_TECH).
NON_TECH = re.compile(
    r"\b(transcri\w*|voice[- ]?overs?|narrat\w*|translat\w*|traduc\w*|proofread\w*|"
    r"copywrit\w*|ghostwrit\w*|scriptwrit\w*|screenwrit\w*|guionista|guion(?:es)?|"
    r"(?:video|film|movie|youtube|tiktok|comedy|story|sales|call|ad|podcast)\s+scripts?|"
    r"video\s+(?:edit\w*|creator)|editor de video|reels|ugc|stor(?:y|ies)|novel|ebook|"
    r"blog posts?|logo|graphic design|illustrat\w*|animator|survey|encuesta|data entry|"
    r"virtual assistant|asistente virtual)\b",
    re.I)
STRONG_TECH = re.compile(
    r"\b(python|javascript|typescript|node\.?js|php|sql|html|css|react|vue|django|flask|"
    r"fastapi|selenium|playwright|puppeteer|scrap(?:e|er|ers|ing)|api|apis|json|github|"
    r"coding|programm\w*|programador\w*|developer|desarrollador\w*|backend|frontend|"
    r"full[- ]?stack|vba|apps script|bash|powershell|docker|n8n|zapier|webhooks?|"
    r"wordpress|pipeline|crm|integrat\w*|integraci[oó]n|database|base de datos)\b",
    re.I)
BUDGET = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*\s?(?:usd|eur|mxn|dollars)", re.I)
MIN_BUDGET_USD = 25
MAX_BUDGET_USD = 600  # por encima suele ser complejidad media-alta


def is_dev_work(text):
    """False si la oferta es de voz, ventas, participantes, guiones, traducción... y no de código.

    Un puesto no técnico en el título (la primera línea) descarta siempre; en la descripción, o
    un trabajo de contenido, solo descarta si no hay una señal inequívoca de programación.
    """
    title = text.split("\n", 1)[0]
    if NON_DEV_ROLE.search(title):
        return False
    return STRONG_TECH.search(text) is not None or not (
        NON_DEV_ROLE.search(text) or NON_TECH.search(text))


def score(text):
    t = text.lower()
    if not is_dev_work(t):
        return 0
    s = sum(w for k, w in KEYWORDS.items() if re.search(rf"\b{re.escape(k)}\b", t))
    if s < 2:  # sin señal técnica suficiente: descartar aunque tenga presupuesto
        return 0
    return s + (2 if BUDGET.search(text) else 0) - (1 if len(text) > 2500 else 0)


def in_budget(usd):
    return usd is None or MIN_BUDGET_USD <= usd <= MAX_BUDGET_USD


def lead(source, title, desc, author, ts, url, budget=None, bids=None, usd=None):
    """Normaliza una oportunidad y calcula su puntuación (0 = descartar)."""
    text = f"{title}\n{desc}"
    b = budget or (m.group(0) if (m := BUDGET.search(text)) else None)
    s = score(text + (f" {budget}" if budget else ""))
    if s and bids:
        s = max(1, s - bids // 25)  # mucha competencia = menor probabilidad de cierre
    if s and bids is not None:  # nicho: pocos competidores
        s += 3 if bids <= 10 else 1 if bids <= 20 else 0
    if s and usd:  # paga decente
        s += 2 if usd >= 100 else 1 if usd >= 50 else 0
    return {"id": "", "source": source, "title": title.strip(), "desc": desc.strip()[:600],
            "author": author, "date": ts, "url": url, "budget": b, "bids": bids, "usd": usd,
            "score": s, "lang": "es" if len(ES_HINT.findall(text)) >= 3 else "en"}


def iso_date_key(value):
    """Clave cronológica para fechas ISO 8601; ignora cualquier otro formato."""
    if not isinstance(value, str) or not re.match(r"^\d{4}-\d{2}-\d{2}", value):
        return ""
    try:
        s = value[:-1] + "+00:00" if value.endswith("Z") else value
        dt = datetime.fromisoformat(s)
    except ValueError:
        return ""
    if len(value) == 10:
        return value
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=None).isoformat(timespec="minutes")


def rank(leads):
    """Deduplica por URL, quita excluidos y ordena por puntuación y fecha ISO."""
    out = [item for item in {item["url"]: item for item in leads}.values()
           if item["score"] > 0 and not EXCLUDE.search(f"{item['title']} {item['desc']}")]
    out.sort(key=lambda item: (item["score"], iso_date_key(item["date"])), reverse=True)
    for i, item in enumerate(out, 1):
        item["id"] = str(i)
    return out
