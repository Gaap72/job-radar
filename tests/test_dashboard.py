# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Pruebas del tablero HTML autocontenido y de la opción --html en el CLI (sin red)."""
import json
import re
from datetime import datetime, timezone

from job_radar import cli
from job_radar.dashboard import PUBLIC_FIELDS, REPO_URL, public_leads, render_dashboard, source_label
from job_radar.scoring import lead, rank

JSON_SCRIPT_RE = re.compile(r'<script id="leads-data" type="application/json">(.*?)</script>', re.S)


def _sample_leads():
    return rank([
        lead(
            "freelancer",
            "Python script for web scraping product prices",
            "DESCRIPCION_SECRETA_UNO: detalles internos de la oferta que no deben aparecer.",
            "cliente_a",
            "2026-11-02T10:00+00:00",
            "https://www.freelancer.com/projects/python/scrape-prices-example",
            "USD 80-150",
            4,
            150,
        ),
        lead(
            "workana",
            "Automatizar reporte semanal en Google Sheets",
            "DESCRIPCION_SECRETA_DOS: necesito programador para una tarea urgente que automatice hojas.",
            "cliente_b",
            "2026-11-01",
            "https://www.workana.com/job/automatizar-reporte-example",
            "USD 50 - 100",
            6,
            100,
        ),
    ])


def test_escapes_malicious_title_and_budget():
    malicious_title = '<script>alert("xss")</script> & \'comillas\''
    malicious_budget = 'USD 50 & <img src=x onerror="alert(1)">'
    item = {
        "id": "1",
        "score": 15,
        "source": "freelancer",
        "title": malicious_title,
        "desc": "Descripcion larga que no debe salir",
        "budget": malicious_budget,
        "usd": 50,
        "bids": 3,
        "lang": "en",
        "date": "2026-11-02",
        "url": "https://ejemplo.test/oferta-1",
    }
    doc = render_dashboard([item], datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc), ["freelancer"])

    assert '<script>alert("xss")</script>' not in doc
    assert '<img src=x onerror="alert(1)">' not in doc
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt; &amp; &#x27;comillas&#x27;" in doc
    assert "USD 50 &amp; &lt;img src=x onerror=&quot;alert(1)&quot;&gt;" in doc


def test_only_http_and_https_urls_are_linked():
    items = [
        {
            "id": "1",
            "score": 14,
            "source": "freelancer",
            "title": "Oferta segura",
            "budget": "$100",
            "usd": 100,
            "bids": 2,
            "lang": "es",
            "date": "",
            "url": "https://ejemplo.test/segura",
        },
        {
            "id": "2",
            "score": 11,
            "source": "guru",
            "title": "Enlace javascript",
            "budget": "$80",
            "usd": 80,
            "bids": 5,
            "lang": "en",
            "date": "",
            "url": "javascript:alert(1)",
        },
        {
            "id": "3",
            "score": 9,
            "source": "workana",
            "title": "Enlace data",
            "budget": "$60",
            "usd": 60,
            "bids": 1,
            "lang": "es",
            "date": "",
            "url": "data:text/html,<script>alert(1)</script>",
        },
        {
            "id": "4",
            "score": 8,
            "source": "reddit",
            "title": "Sin enlace",
            "budget": "",
            "usd": None,
            "bids": None,
            "lang": "en",
            "date": "",
            "url": "",
        },
    ]
    doc = render_dashboard(items, "2026-11-02T14:00:00Z", ["freelancer", "guru"])

    assert 'href="https://ejemplo.test/segura" target="_blank" rel="noopener noreferrer"' in doc
    assert "javascript:alert(1)" not in doc
    assert "data:text/html" not in doc
    assert "<span>Enlace javascript</span>" in doc
    assert "<span>Enlace data</span>" in doc
    assert "<span>Sin enlace</span>" in doc


def test_embedded_json_escapes_script_closing_and_special_chars():
    tricky = '</script><script>alert("pwn")</script> & > <'
    item = {
        "id": "1",
        "score": 12,
        "source": "freelancer",
        "title": tricky,
        "desc": "No debe aparecer en el JSON",
        "budget": "$90 & <100>",
        "usd": 90,
        "bids": 4,
        "lang": "en",
        "date": "2026-11-02",
        "url": "javascript:void(0)",
    }
    doc = render_dashboard([item], datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc), ["freelancer"])

    match = JSON_SCRIPT_RE.search(doc)
    assert match is not None
    raw_json = match.group(1)
    assert "</script>" not in raw_json.lower()
    assert "<" not in raw_json
    assert ">" not in raw_json
    assert "&" not in raw_json
    assert "\\u003c/script\\u003e" in raw_json
    assert "\\u0026" in raw_json

    parsed = json.loads(raw_json)
    assert len(parsed) == 1
    assert parsed[0]["title"] == tricky
    assert parsed[0]["budget"] == "$90 & <100>"
    assert parsed[0]["url"] == ""
    assert "desc" not in parsed[0]


def test_empty_leads_shows_clear_message_and_zero_count():
    doc = render_dashboard([], datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc), ["freelancer", "guru"])

    assert "Hoy no hubo oportunidades que pasaran el filtro" in doc
    assert '<span class="stat-value mono">0</span>' in doc
    assert "2026-11-02 14:00 UTC" in doc
    assert "freelancer" in doc and "guru" in doc


def test_header_footer_robots_and_no_descriptions():
    leads = _sample_leads()
    doc = render_dashboard(
        leads,
        datetime(2026, 11, 2, 14, 30, tzinfo=timezone.utc),
        ["freelancer", "workana"],
    )

    assert '<html lang="es" class="no-js">' in doc
    assert '<meta name="robots" content="noindex">' in doc
    assert REPO_URL in doc
    assert "2026-11-02 14:30 UTC" in doc
    assert 'datetime="2026-11-02T14:30:00Z"' in doc
    assert f'<span class="stat-value mono">{len(leads)}</span>' in doc
    assert "Las ofertas pertenecen a sus plataformas; aquí solo se enlazan." in doc
    assert "Listings belong to their respective platforms; this page only links to them." in doc
    assert "DESCRIPCION_SECRETA_UNO" not in doc
    assert "DESCRIPCION_SECRETA_DOS" not in doc
    assert "cliente_a" not in doc
    assert "cliente_b" not in doc
    assert '<div class="demo-banner"' not in doc


def test_no_js_hides_controls_and_script_removes_class():
    doc = render_dashboard(
        _sample_leads(),
        datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc),
        ["freelancer"],
    )
    assert '<html lang="es" class="no-js">' in doc
    assert ".no-js .controls" in doc
    assert 'document.documentElement.classList.remove("no-js")' in doc
    assert '<article class="card">' in doc


def test_public_leads_strips_private_fields_and_sanitizes_urls_and_rss_source():
    raw = [
        {
            "id": "1",
            "score": 15,
            "source": "https://user:pass@feeds.example.com:8443/private/feed.xml?token=secreto123",
            "title": "Python scraping script",
            "desc": "DESCRIPCION_PRIVADA",
            "author": "usuario_privado",
            "extra_field": "no_debe_salir",
            "budget": "$120",
            "usd": 120,
            "bids": 3,
            "lang": "EN",
            "date": "2026-11-02",
            "url": "https://ejemplo.test/oferta-1",
        },
        {
            "id": "2",
            "score": 10,
            "source": "r/forhire",
            "title": "Enlace peligroso",
            "desc": "Otra descripcion",
            "author": "otro_usuario",
            "budget": "",
            "usd": None,
            "bids": None,
            "lang": "es",
            "date": "",
            "url": "javascript:alert(1)",
        },
    ]

    cleaned = public_leads(raw)
    assert len(cleaned) == 2
    for item in cleaned:
        assert tuple(item.keys()) == PUBLIC_FIELDS
        assert "desc" not in item
        assert "author" not in item
        assert "extra_field" not in item

    assert cleaned[0]["source"] == "feeds.example.com"
    assert cleaned[0]["lang"] == "en"
    assert cleaned[0]["url"] == "https://ejemplo.test/oferta-1"
    assert cleaned[1]["source"] == "r/forhire"
    assert cleaned[1]["url"] == ""
    assert source_label("https://feeds.example.com/rss?key=abc") == "feeds.example.com"
    assert source_label("freelancer") == "freelancer"


def test_cli_public_json_and_rss_only_expose_domain_and_public_fields(monkeypatch, tmp_path):
    rss_url = "https://user:pass@feeds.example.com/jobs.xml?token=secreto999"
    rss_lead = lead(
        rss_url,
        "Python script for web scraping",
        "DESCRIPCION_CONFIDENCIAL",
        "autor_confidencial",
        "2026-11-02",
        "https://feeds.example.com/job/1",
        "$100",
        2,
        100,
    )
    leads = rank([rss_lead, *_sample_leads()])
    monkeypatch.setattr(cli, "scan", lambda names, rss=(), seen=frozenset(): list(leads))

    html_path = tmp_path / "sitio" / "index.html"
    pub_json_path = tmp_path / "sitio" / "leads.json"
    full_json_path = tmp_path / "leads.json"

    rc = cli.main([
        "--sources", "freelancer",
        "--rss", rss_url,
        "--top", "2",
        "--out", str(full_json_path),
        "--html", str(html_path),
        "--public-json", str(pub_json_path),
    ])
    assert rc == 0
    assert html_path.is_file()
    assert pub_json_path.is_file()

    html_content = html_path.read_text("utf-8")
    assert "feeds.example.com" in html_content
    assert "secreto999" not in html_content
    assert "user:pass" not in html_content
    assert "/jobs.xml" not in html_content
    assert "DESCRIPCION_CONFIDENCIAL" not in html_content
    assert "autor_confidencial" not in html_content

    pub_data = json.loads(pub_json_path.read_text("utf-8"))
    assert len(pub_data) == 2
    for item in pub_data:
        assert tuple(item.keys()) == PUBLIC_FIELDS
        assert "desc" not in item
        assert "author" not in item
    raw_pub_text = pub_json_path.read_text("utf-8")
    assert "secreto999" not in raw_pub_text
    assert "DESCRIPCION_CONFIDENCIAL" not in raw_pub_text
    assert "autor_confidencial" not in raw_pub_text

    # --out mantiene todos los resultados originales sin alterar su comportamiento
    assert len(json.loads(full_json_path.read_text("utf-8"))) == 3


def test_demo_banner_only_when_demo_true():
    doc = render_dashboard(
        _sample_leads(),
        datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc),
        ["freelancer"],
        demo=True,
    )
    assert '<div class="demo-banner"' in doc
    assert "Ejemplo con datos ficticios" in doc


def test_cli_html_option_creates_parent_dir_and_writes_top_leads(monkeypatch, tmp_path):
    leads = _sample_leads()
    monkeypatch.setattr(cli, "scan", lambda names, rss=(), seen=frozenset(): list(leads))

    html_path = tmp_path / "subdir" / "sitio" / "index.html"
    json_path = tmp_path / "leads.json"
    rc = cli.main([
        "--sources", "freelancer", "workana",
        "--top", "1",
        "--out", str(json_path),
        "--html", str(html_path),
    ])
    assert rc == 0
    assert html_path.is_file()
    assert json_path.is_file()

    content = html_path.read_text("utf-8")
    assert content.startswith("<!doctype html>")
    assert leads[0]["title"] in content
    assert leads[1]["title"] not in content
    assert "DESCRIPCION_SECRETA_UNO" not in content
    assert len(json.loads(json_path.read_text("utf-8"))) == 2
