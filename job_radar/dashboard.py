# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Generador del tablero HTML público y autocontenido (sin recursos externos)."""
import html
import json
import urllib.parse
from datetime import datetime, timezone

from .scoring import iso_date_key
from .sources import to_usd

REPO_URL = "https://github.com/Gaap72/job-radar"
PUBLIC_FIELDS = ("id", "score", "source", "title", "budget", "usd", "bids", "lang", "date", "url")

_CSS = """\
:root {
  --bg: #f6f8fa;
  --surface: #ffffff;
  --surface-alt: #f0f3f6;
  --border: #d0d7de;
  --text: #1f2328;
  --muted: #57606a;
  --accent: #0969da;
  --accent-soft: #ddf4ff;
  --accent-text: #0550ae;
  --score-high-bg: #dafbe1;
  --score-high-text: #116329;
  --score-mid-bg: #fff8c5;
  --score-mid-text: #7d4e00;
  --score-low-bg: #eaeef2;
  --score-low-text: #424a53;
  --demo-bg: #fff8c5;
  --demo-border: #d4a72c;
  --demo-text: #633c01;
  --shadow: 0 1px 2px rgba(31, 35, 40, 0.06);
  --radius: 12px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0d1117;
    --surface: #161b22;
    --surface-alt: #21262d;
    --border: #30363d;
    --text: #e6edf3;
    --muted: #8b949e;
    --accent: #58a6ff;
    --accent-soft: rgba(56, 139, 253, 0.16);
    --accent-text: #79c0ff;
    --score-high-bg: rgba(46, 160, 67, 0.22);
    --score-high-text: #7ee787;
    --score-mid-bg: rgba(210, 153, 34, 0.22);
    --score-mid-text: #e3b341;
    --score-low-bg: #21262d;
    --score-low-text: #c9d1d9;
    --demo-bg: rgba(187, 128, 9, 0.16);
    --demo-border: #9e6a03;
    --demo-text: #f2cc60;
    --shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
    "Helvetica Neue", Arial, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible, button:focus-visible, select:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.wrap {
  max-width: 980px;
  margin: 0 auto;
  padding: 24px 16px 48px;
}
.header {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}
.header-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.brand h1 {
  margin: 0;
  font-size: 1.75rem;
  letter-spacing: -0.02em;
  line-height: 1.2;
}
.subtitle {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: 0.98rem;
  max-width: 62ch;
}
.header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
}
.btn:hover {
  border-color: var(--accent);
  text-decoration: none;
}
.demo-banner {
  margin-top: 16px;
  padding: 10px 14px;
  border-radius: 8px;
  border: 1px solid var(--demo-border);
  background: var(--demo-bg);
  color: var(--demo-text);
  font-size: 0.9rem;
  font-weight: 600;
}
.stats {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 24px;
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  font-size: 0.9rem;
}
.stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.stat-label {
  color: var(--muted);
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  font-weight: 600;
}
.stat-value {
  font-weight: 600;
}
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
.source-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 2px;
}
.chip {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  font-size: 0.8rem;
  font-weight: 600;
}
.controls {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px 16px;
  margin-bottom: 16px;
  box-shadow: var(--shadow);
}
.no-js .controls,
.no-js #lang-toggle {
  display: none;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 150px;
  flex: 1 1 160px;
}
.field label {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.field select {
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text);
  font: inherit;
  font-size: 0.9rem;
}
.results-count {
  margin: 0 0 12px 2px;
  color: var(--muted);
  font-size: 0.88rem;
  font-weight: 500;
}
.cards {
  display: grid;
  gap: 12px;
}
.card {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px 18px;
  box-shadow: var(--shadow);
  transition: border-color 0.15s ease;
}
.card:hover {
  border-color: var(--accent);
}
.card-rank {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding-top: 2px;
}
.pos {
  font-size: 0.82rem;
  color: var(--muted);
  font-weight: 600;
}
.score {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 48px;
  padding: 4px 10px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 1rem;
}
.score-high { background: var(--score-high-bg); color: var(--score-high-text); }
.score-mid { background: var(--score-mid-bg); color: var(--score-mid-text); }
.score-low { background: var(--score-low-bg); color: var(--score-low-text); }
.card-title {
  margin: 0 0 10px;
  font-size: 1.05rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.card-title a {
  color: var(--text);
}
.card-title a:hover {
  color: var(--accent);
}
.ext {
  font-size: 0.85em;
  color: var(--muted);
  margin-left: 4px;
}
.card-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
  margin: 0;
  font-size: 0.86rem;
}
.meta-item {
  display: flex;
  align-items: center;
  gap: 6px;
}
.meta-item dt {
  color: var(--muted);
  font-weight: 500;
}
.meta-item dt::after {
  content: ":";
}
.meta-item dd {
  margin: 0;
  font-weight: 600;
}
.badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
}
.badge-source {
  background: var(--accent-soft);
  color: var(--accent-text);
}
.badge-lang {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  text-transform: uppercase;
}
.empty-state {
  background: var(--surface);
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  padding: 36px 20px;
  text-align: center;
  color: var(--muted);
  font-size: 1rem;
}
.footer {
  margin-top: 32px;
  padding-top: 18px;
  border-top: 1px solid var(--border);
  color: var(--muted);
  font-size: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.footer p { margin: 0; }
@media (max-width: 600px) {
  .header { padding: 18px; }
  .card {
    grid-template-columns: 1fr;
    gap: 10px;
    padding: 14px;
  }
  .card-rank {
    flex-direction: row;
    justify-content: flex-start;
  }
}
"""

_JS = """\
(function () {
  var dataEl = document.getElementById("leads-data");
  if (!dataEl) return;
  var items = [];
  try {
    items = JSON.parse(dataEl.textContent || "[]");
  } catch (e) {
    return;
  }
  document.documentElement.classList.remove("no-js");

  var STRINGS = {
    es: {
      subtitle: "Micro-tareas de programación ordenadas por pago, competencia y encaje técnico.",
      repo: "Repositorio en GitHub",
      toggle: "English",
      demoBanner: "Ejemplo con datos ficticios: las ofertas mostradas abajo son inventadas para demostración.",
      statCount: "Oportunidades",
      statUpdated: "Última actualización (UTC)",
      statSources: "Fuentes escaneadas",
      filterSource: "Fuente",
      filterLang: "Idioma",
      sortBy: "Ordenar por",
      allSources: "Todas las fuentes",
      allLangs: "Todos los idiomas",
      sortScore: "Puntuación (mayor primero)",
      sortBudget: "Presupuesto (mayor primero)",
      sortDate: "Fecha (más reciente)",
      labelSource: "Fuente",
      labelBudget: "Presupuesto",
      labelBids: "Propuestas",
      labelLang: "Idioma",
      labelDate: "Fecha",
      scoreTitle: "Puntuación",
      emptyDay: "Hoy no hubo oportunidades que pasaran el filtro.",
      emptyFilter: "No hay oportunidades que coincidan con los filtros seleccionados.",
      showing: function (n, total) {
        return "Mostrando " + n + " de " + total + " oportunidades";
      }
    },
    en: {
      subtitle: "Programming micro-tasks ranked by pay, competition, and technical fit.",
      repo: "GitHub repository",
      toggle: "Español",
      demoBanner: "Example with fictitious data: the listings below are invented for demonstration.",
      statCount: "Opportunities",
      statUpdated: "Last updated (UTC)",
      statSources: "Scanned sources",
      filterSource: "Source",
      filterLang: "Language",
      sortBy: "Sort by",
      allSources: "All sources",
      allLangs: "All languages",
      sortScore: "Score (highest first)",
      sortBudget: "Budget (highest first)",
      sortDate: "Date (newest first)",
      labelSource: "Source",
      labelBudget: "Budget",
      labelBids: "Proposals",
      labelLang: "Language",
      labelDate: "Date",
      scoreTitle: "Score",
      emptyDay: "No opportunities passed the filter today.",
      emptyFilter: "No opportunities match the selected filters.",
      showing: function (n, total) {
        return "Showing " + n + " of " + total + " opportunities";
      }
    }
  };

  var uiLang = "es";
  var sourceSel = document.getElementById("filter-source");
  var langSel = document.getElementById("filter-lang");
  var sortSel = document.getElementById("sort-by");
  var listEl = document.getElementById("leads-list");
  var countEl = document.getElementById("results-count");
  var toggleBtn = document.getElementById("lang-toggle");

  function scoreClass(score) {
    if (score >= 12) return "score score-high mono";
    if (score >= 7) return "score score-mid mono";
    return "score score-low mono";
  }

  function isSafeHttpUrl(url) {
    return typeof url === "string" && /^https?:\\/\\//i.test(url);
  }

  function addMeta(dl, label, value, badgeClass, isTime, rawDate) {
    var box = document.createElement("div");
    box.className = "meta-item";
    var dt = document.createElement("dt");
    dt.textContent = label;
    var dd = document.createElement("dd");
    if (badgeClass) {
      var sp = document.createElement("span");
      sp.className = badgeClass;
      sp.textContent = value;
      dd.appendChild(sp);
    } else if (isTime) {
      var tm = document.createElement("time");
      tm.setAttribute("datetime", rawDate);
      tm.className = "mono";
      tm.textContent = value;
      dd.appendChild(tm);
    } else {
      dd.textContent = value;
    }
    box.appendChild(dt);
    box.appendChild(dd);
    dl.appendChild(box);
  }

  function renderCard(item, t) {
    var art = document.createElement("article");
    art.className = "card";

    var rankBox = document.createElement("div");
    rankBox.className = "card-rank";
    var pos = document.createElement("span");
    pos.className = "pos mono";
    pos.textContent = "#" + item.id;
    var sc = document.createElement("span");
    sc.className = scoreClass(item.score);
    sc.title = t.scoreTitle;
    sc.textContent = String(item.score);
    rankBox.appendChild(pos);
    rankBox.appendChild(sc);

    var body = document.createElement("div");
    body.className = "card-body";
    var h2 = document.createElement("h2");
    h2.className = "card-title";
    if (isSafeHttpUrl(item.url)) {
      var a = document.createElement("a");
      a.href = item.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = item.title;
      var ext = document.createElement("span");
      ext.className = "ext";
      ext.setAttribute("aria-hidden", "true");
      ext.textContent = "↗";
      a.appendChild(ext);
      h2.appendChild(a);
    } else {
      var span = document.createElement("span");
      span.textContent = item.title;
      h2.appendChild(span);
    }

    var dl = document.createElement("dl");
    dl.className = "card-meta";
    addMeta(dl, t.labelSource, item.source || "-", "badge badge-source");
    addMeta(dl, t.labelBudget, item.budget || "-");
    addMeta(dl, t.labelBids, item.bids === null || item.bids === undefined ? "-" : String(item.bids));
    addMeta(dl, t.labelLang, item.lang || "-", "badge badge-lang");
    if (item.date) {
      addMeta(dl, t.labelDate, item.dateDisplay || item.date, "", true, item.date);
    }

    body.appendChild(h2);
    body.appendChild(dl);
    art.appendChild(rankBox);
    art.appendChild(body);
    return art;
  }

  function applyTranslations() {
    var t = STRINGS[uiLang];
    document.documentElement.lang = uiLang;
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var key = el.getAttribute("data-i18n");
      if (t[key] && typeof t[key] === "string") {
        el.textContent = t[key];
      }
    });
    if (toggleBtn) {
      toggleBtn.textContent = t.toggle;
      toggleBtn.setAttribute("aria-pressed", uiLang === "en" ? "true" : "false");
    }
  }

  function render() {
    var t = STRINGS[uiLang];
    if (!listEl) return;
    if (!items.length) {
      listEl.textContent = "";
      var empty = document.createElement("div");
      empty.className = "empty-state";
      var p = document.createElement("p");
      p.textContent = t.emptyDay;
      empty.appendChild(p);
      listEl.appendChild(empty);
      if (countEl) countEl.textContent = "";
      return;
    }

    var srcVal = sourceSel ? sourceSel.value : "";
    var langVal = langSel ? langSel.value : "";
    var sortVal = sortSel ? sortSel.value : "score";

    var filtered = items.filter(function (it) {
      if (srcVal && it.source !== srcVal) return false;
      if (langVal && it.lang !== langVal) return false;
      return true;
    });

    filtered.sort(function (a, b) {
      if (sortVal === "budget") {
        var au = a.usd === null || a.usd === undefined ? -1 : a.usd;
        var bu = b.usd === null || b.usd === undefined ? -1 : b.usd;
        if (bu !== au) return bu - au;
      } else if (sortVal === "date") {
        var ad = a.dateKey || "";
        var bd = b.dateKey || "";
        if (bd !== ad) return bd.localeCompare(ad);
      }
      if (b.score !== a.score) return b.score - a.score;
      return (a.posNum || 0) - (b.posNum || 0);
    });

    if (countEl) {
      countEl.textContent = t.showing(filtered.length, items.length);
    }

    listEl.textContent = "";
    if (!filtered.length) {
      var noMatch = document.createElement("div");
      noMatch.className = "empty-state";
      var msg = document.createElement("p");
      msg.textContent = t.emptyFilter;
      noMatch.appendChild(msg);
      listEl.appendChild(noMatch);
      return;
    }

    var frag = document.createDocumentFragment();
    filtered.forEach(function (it) {
      frag.appendChild(renderCard(it, t));
    });
    listEl.appendChild(frag);
  }

  if (sourceSel) sourceSel.addEventListener("change", render);
  if (langSel) langSel.addEventListener("change", render);
  if (sortSel) sortSel.addEventListener("change", render);
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      uiLang = uiLang === "es" ? "en" : "es";
      applyTranslations();
      render();
    });
  }
})();
"""


def _esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def _safe_url(url):
    """Acepta solo URLs http/https con host válido; cualquier otra devuelve ''."""
    if not isinstance(url, str):
        return ""
    cleaned = url.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return ""
    parsed = urllib.parse.urlsplit(cleaned)
    if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
        return cleaned
    return ""


def _safe_json(data):
    """Serializa JSON seguro para incrustar en <script type='application/json'>."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _format_timestamp(generated_at):
    """Convierte fecha/hora a UTC en formato ISO legible y atributo datetime ISO."""
    if isinstance(generated_at, datetime):
        dt = (
            generated_at.astimezone(timezone.utc)
            if generated_at.tzinfo is not None
            else generated_at.replace(tzinfo=timezone.utc)
        )
        return dt.strftime("%Y-%m-%d %H:%M UTC"), dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    text = str(generated_at or "").strip()
    if not text:
        return "", ""
    try:
        iso = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(iso)
        dt = dt.astimezone(timezone.utc) if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M UTC"), dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return text, text


def _format_lead_date(raw):
    """Da formato legible a fechas ISO de una oportunidad; conserva otros textos."""
    text = str(raw or "").strip()
    if not text:
        return ""
    if len(text) == 10 and text[4:5] == "-" and text[7:8] == "-":
        return text
    try:
        iso = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return text


def _score_class(score):
    if score >= 12:
        return "score score-high mono"
    if score >= 7:
        return "score score-mid mono"
    return "score score-low mono"


def source_label(source):
    """Muestra solo el dominio si la fuente es una URL (evita exponer rutas o tokens)."""
    text = str(source or "").strip()
    if not text:
        return ""
    parsed = urllib.parse.urlsplit(text)
    if parsed.scheme.lower() in ("http", "https") and parsed.hostname:
        return parsed.hostname
    return text


def public_leads(leads):
    """Devuelve solo los campos públicos del tablero (sin desc ni author)."""
    out = []
    for idx, item in enumerate(leads or (), 1):
        budget = str(item.get("budget") or "").strip()
        usd = item.get("usd")
        if usd is None and budget:
            usd = to_usd(budget)
        bids = item.get("bids")
        if isinstance(bids, bool) or not isinstance(bids, int):
            bids = None
        raw_score = item.get("score", 0)
        score = raw_score if isinstance(raw_score, (int, float)) and not isinstance(raw_score, bool) else 0
        out.append({
            "id": str(item.get("id") or idx),
            "score": score,
            "source": source_label(item.get("source")),
            "title": str(item.get("title") or "").strip(),
            "budget": budget,
            "usd": usd if isinstance(usd, (int, float)) and not isinstance(usd, bool) else None,
            "bids": bids,
            "lang": str(item.get("lang") or "").strip().lower(),
            "date": str(item.get("date") or "").strip(),
            "url": _safe_url(item.get("url")),
        })
    return out


def _normalize_lead(idx, item):
    """Añade campos auxiliares de presentación a una oportunidad ya saneada."""
    return {
        **item,
        "posNum": idx,
        "dateDisplay": _format_lead_date(item["date"]),
        "dateKey": iso_date_key(item["date"]),
    }


def _render_card(item):
    title_html = (
        f'<a href="{_esc(item["url"])}" target="_blank" rel="noopener noreferrer">'
        f'{_esc(item["title"])}<span class="ext" aria-hidden="true">↗</span></a>'
        if item["url"]
        else f'<span>{_esc(item["title"])}</span>'
    )
    bids_text = "-" if item["bids"] is None else str(item["bids"])
    meta_parts = [
        f'<div class="meta-item"><dt data-i18n="labelSource">Fuente</dt>'
        f'<dd><span class="badge badge-source">{_esc(item["source"] or "-")}</span></dd></div>',
        f'<div class="meta-item"><dt data-i18n="labelBudget">Presupuesto</dt>'
        f'<dd>{_esc(item["budget"] or "-")}</dd></div>',
        f'<div class="meta-item"><dt data-i18n="labelBids">Propuestas</dt>'
        f'<dd>{_esc(bids_text)}</dd></div>',
        f'<div class="meta-item"><dt data-i18n="labelLang">Idioma</dt>'
        f'<dd><span class="badge badge-lang">{_esc(item["lang"] or "-")}</span></dd></div>',
    ]
    if item["date"]:
        meta_parts.append(
            f'<div class="meta-item"><dt data-i18n="labelDate">Fecha</dt>'
            f'<dd><time class="mono" datetime="{_esc(item["date"])}">'
            f'{_esc(item["dateDisplay"])}</time></dd></div>'
        )
    return (
        '<article class="card">'
        '<div class="card-rank">'
        f'<span class="pos mono">#{_esc(item["id"])}</span>'
        f'<span class="{_score_class(item["score"])}" title="Puntuación">{_esc(item["score"])}</span>'
        "</div>"
        '<div class="card-body">'
        f'<h2 class="card-title">{title_html}</h2>'
        f'<dl class="card-meta">{"".join(meta_parts)}</dl>'
        "</div>"
        "</article>"
    )


def render_dashboard(leads, generated_at, sources, *, demo=False):
    """Genera un HTML completo y autocontenido con las oportunidades del escaneo."""
    items = [_normalize_lead(i, raw) for i, raw in enumerate(public_leads(leads), 1)]
    scanned = list(dict.fromkeys(label for s in (sources or ()) if (label := source_label(s))))
    updated_text, updated_iso = _format_timestamp(generated_at)

    unique_sources = sorted({it["source"] for it in items if it["source"]})
    unique_langs = sorted({it["lang"] for it in items if it["lang"]})

    sources_chips = (
        "".join(f'<span class="chip">{_esc(s)}</span>' for s in scanned)
        if scanned
        else '<span class="chip">-</span>'
    )
    updated_html = (
        f'<time class="mono" datetime="{_esc(updated_iso)}">{_esc(updated_text)}</time>'
        if updated_text
        else "-"
    )
    demo_html = (
        '<div class="demo-banner" role="note" data-i18n="demoBanner">'
        "Ejemplo con datos ficticios: las ofertas mostradas abajo son inventadas para demostración."
        "</div>"
        if demo
        else ""
    )

    if items:
        source_opts = "".join(f'<option value="{_esc(s)}">{_esc(s)}</option>' for s in unique_sources)
        lang_opts = "".join(
            f'<option value="{_esc(lg)}">{_esc(lg.upper())}</option>' for lg in unique_langs
        )
        controls_html = (
            '<section class="controls" aria-label="Filtros y orden">'
            '<div class="field">'
            '<label for="filter-source" data-i18n="filterSource">Fuente</label>'
            '<select id="filter-source">'
            '<option value="" data-i18n="allSources">Todas las fuentes</option>'
            f"{source_opts}"
            "</select></div>"
            '<div class="field">'
            '<label for="filter-lang" data-i18n="filterLang">Idioma</label>'
            '<select id="filter-lang">'
            '<option value="" data-i18n="allLangs">Todos los idiomas</option>'
            f"{lang_opts}"
            "</select></div>"
            '<div class="field">'
            '<label for="sort-by" data-i18n="sortBy">Ordenar por</label>'
            '<select id="sort-by">'
            '<option value="score" data-i18n="sortScore">Puntuación (mayor primero)</option>'
            '<option value="budget" data-i18n="sortBudget">Presupuesto (mayor primero)</option>'
            '<option value="date" data-i18n="sortDate">Fecha (más reciente)</option>'
            "</select></div>"
            "</section>"
            f'<p id="results-count" class="results-count" aria-live="polite">'
            f"Mostrando {len(items)} de {len(items)} oportunidades</p>"
        )
        cards_html = "\n".join(_render_card(it) for it in items)
    else:
        controls_html = ""
        cards_html = (
            '<div class="empty-state">'
            '<p data-i18n="emptyDay">Hoy no hubo oportunidades que pasaran el filtro.</p>'
            "</div>"
        )

    title_suffix = " (ejemplo)" if demo else ""
    return (
        "<!doctype html>\n"
        '<html lang="es" class="no-js">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="author" content="Genaro Aurelio Antonio Pacheco (Gaap72)">\n'
        '<meta name="huella" content="gaap72-fp-a065eab246">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="noindex">\n'
        f"<title>job-radar{title_suffix}</title>\n"
        f"<style>\n{_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        '<div class="wrap">\n'
        '<header class="header">\n'
        '<div class="header-top">\n'
        '<div class="brand">\n'
        "<h1>job-radar</h1>\n"
        '<p class="subtitle" data-i18n="subtitle">'
        "Micro-tareas de programación ordenadas por pago, competencia y encaje técnico.</p>\n"
        "</div>\n"
        '<div class="header-actions">\n'
        f'<a class="btn" href="{REPO_URL}" target="_blank" rel="noopener noreferrer" data-i18n="repo">'
        "Repositorio en GitHub</a>\n"
        '<button type="button" id="lang-toggle" class="btn" aria-pressed="false">English</button>\n'
        "</div>\n"
        "</div>\n"
        f"{demo_html}\n"
        '<div class="stats">\n'
        '<div class="stat">'
        '<span class="stat-label" data-i18n="statCount">Oportunidades</span>'
        f'<span class="stat-value mono">{len(items)}</span></div>\n'
        '<div class="stat">'
        '<span class="stat-label" data-i18n="statUpdated">Última actualización (UTC)</span>'
        f'<span class="stat-value">{updated_html}</span></div>\n'
        '<div class="stat">'
        '<span class="stat-label" data-i18n="statSources">Fuentes escaneadas</span>'
        f'<div class="source-list">{sources_chips}</div></div>\n'
        "</div>\n"
        "</header>\n"
        "<main>\n"
        f"{controls_html}\n"
        f'<section id="leads-list" class="cards" aria-label="Oportunidades">\n{cards_html}\n</section>\n'
        "</main>\n"
        '<footer class="footer">\n'
        "<p>Las ofertas pertenecen a sus plataformas; aquí solo se enlazan.</p>\n"
        '<p lang="en">Listings belong to their respective platforms; this page only links to them.</p>\n'
        '<p class="credito-autor"><a href="https://github.com/Gaap72/job-radar">job-radar</a>'
        ' · © 2026 <a href="https://github.com/Gaap72">Gaap72</a></p>\n'
        "</footer>\n"
        "</div>\n"
        f'<script id="leads-data" type="application/json">{_safe_json(items)}</script>\n'
        f"<script>\n{_JS}</script>\n"
        "<script>console.info('job-radar · © 2026 Gaap72 · "
        "https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246');</script>\n"
        "</body>\n"
        "</html>\n"
    )
