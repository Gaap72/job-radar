# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Pruebas del análisis de cada fuente con HTML/JSON de ejemplo (sin red)."""
import html
import json
from datetime import datetime, timezone

import pytest

from job_radar import sources as src


def test_to_usd():
    assert src.to_usd("$1,200") == 1200
    assert src.to_usd("£100") == 130
    assert src.to_usd("€100 - €200") == 220
    assert src.to_usd("USD 50 - 100") == 100
    assert src.to_usd("USD 5000") == 5000
    assert src.to_usd("USD 1.000 - 3.000") == 3000
    assert src.to_usd("Fixed Price $250-$500") == 500
    assert src.to_usd("Fixed Price") is None


def test_normalize_date():
    now = datetime(2026, 11, 2, 15, 30, tzinfo=timezone.utc)
    assert src.normalize_date("2026-11-02T10:00:00Z", now) == "2026-11-02T10:00+00:00"
    assert src.normalize_date("2026-11-02T12:00:00+02:00", now) == "2026-11-02T10:00+00:00"
    assert src.normalize_date("Mon, 02 Nov 2026 10:00:00 GMT", now) == "2026-11-02T10:00+00:00"
    assert src.normalize_date("Nov 2, 2026", now) == "2026-11-02"
    assert src.normalize_date("2 de noviembre de 2026", now) == "2026-11-02"
    assert src.normalize_date("Hoy", now) == "2026-11-02"
    assert src.normalize_date("Ayer", now) == "2026-11-01"
    assert src.normalize_date("Hace 2 horas", now) == "2026-11-02T13:30+00:00"
    assert src.normalize_date("Hace 3 días", now) == "2026-10-30"
    assert src.normalize_date("sin fecha", now) == ""


def test_parse_freelancer_filters_category_and_budget():
    def project(pid, title, jobs, maximum):
        return {"title": title, "description": "Need a python script to scrape data", "seo_url": f"p/{pid}",
                "jobs": [{"name": j} for j in jobs], "currency": {"code": "USD", "exchange_rate": 1},
                "budget": {"minimum": 30, "maximum": maximum}, "time_submitted": 1767225600,
                "bid_stats": {"bid_count": 7}}
    data = {"result": {"projects": [
        project(1, "Python scraper", ["Python", "Web Scraping"], 150),
        project(2, "Python scraper (too big)", ["Python"], 5000),
        project(3, "Python scraper (wrong category)", ["Logo Design"], 150),
    ]}}
    out = list(src.parse_freelancer(data))
    assert [item["url"] for item in out] == ["https://www.freelancer.com/projects/p/1"]
    assert out[0]["usd"] == 150 and out[0]["bids"] == 7 and out[0]["budget"] == "USD 30-150"


def test_parse_freelancer_raises_on_format_change():
    with pytest.raises(src.SourceFormatError, match="Freelancer"):
        list(src.parse_freelancer({"unexpected": []}))


def test_parse_freelancer_raises_on_missing_item_field():
    incomplete = {"result": {"projects": [
        {"title": "Python scraper", "jobs": [{"name": "Python"}], "currency": {"code": "USD", "exchange_rate": 1},
         "budget": {"minimum": 50, "maximum": 100}, "time_submitted": 1767225600, "seo_url": "p/1",
         "description": "Need a python script"},  # falta bid_stats
    ]}}
    with pytest.raises(src.SourceFormatError, match="Freelancer"):
        list(src.parse_freelancer(incomplete))


def test_parse_workana_filters_budget_and_skips_big_projects():
    results = {"results": [
        {"title": '<span title="Automatizar reporte en Python">x</span>', "slug": "auto-reporte",
         "description": "Necesito automatizar un reporte", "authorName": "Ana", "postedDate": "Hoy",
         "budget": "USD 50 - 100", "totalBids": "5 propuestas"},
        {"title": '<span title="Script caro">x</span>', "slug": "muy-caro",
         "description": "Necesito automatizar una tarea", "authorName": "Carlos", "postedDate": "Hoy",
         "budget": "USD 5000", "totalBids": "3 propuestas"},
        {"title": '<span title="Script muy barato">x</span>', "slug": "muy-barato",
         "description": "Necesito automatizar una tarea", "authorName": "Eva", "postedDate": "Hoy",
         "budget": "USD 10", "totalBids": "2 propuestas"},
        {"title": '<span title="Sistema completo">x</span>', "slug": "grande",
         "description": "Proyecto grande de automatización", "authorName": "Luis", "postedDate": "Hoy",
         "budget": "USD 1000+", "totalBids": "40"},
    ]}
    page = f"<div :results-initials='{html.escape(json.dumps(results), quote=True)}'></div>"
    out = list(src.parse_workana(page))
    assert len(out) == 1
    assert out[0]["title"] == "Automatizar reporte en Python"
    assert out[0]["bids"] == 5 and out[0]["usd"] == 100
    assert len(out[0]["date"]) == 10 and out[0]["date"].count("-") == 2


def test_parse_workana_raises_clear_error_on_changed_html():
    with pytest.raises(src.SourceFormatError, match="Workana: el formato de la página cambió"):
        list(src.parse_workana("<html><body>cambio de diseño</body></html>"))


def test_parse_workana_raises_on_missing_or_invalid_item_field():
    missing_field = {"results": [
        {"title": '<span title="Script en Python">x</span>', "slug": "script-py",
         "description": "Automatizar tarea", "budget": "USD 80", "totalBids": "3 propuestas"},  # falta authorName
    ]}
    page_missing = f"<div :results-initials='{html.escape(json.dumps(missing_field), quote=True)}'></div>"
    with pytest.raises(src.SourceFormatError, match="Workana: el formato de la página cambió"):
        list(src.parse_workana(page_missing))

    wrong_type = {"results": [
        {"title": '<span title="Script en Python">x</span>', "slug": "script-py",
         "description": "Automatizar tarea", "authorName": "Ana", "postedDate": "Hoy",
         "budget": "USD 80", "totalBids": 3},  # totalBids como entero en vez de texto
    ]}
    page_wrong_type = f"<div :results-initials='{html.escape(json.dumps(wrong_type), quote=True)}'></div>"
    with pytest.raises(src.SourceFormatError, match="Workana: el formato de la página cambió"):
        list(src.parse_workana(page_wrong_type))


def test_parse_peopleperhour_keeps_fixed_price_only():
    base = "https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/"
    page = (f'<a href="{base}python-scraper-1234567"><h6>Python scraper for prices</h6>'
            "<p>Scrape a site to CSV</p><span>12</span> <span>proposals</span> by <b>Sam</b> <b>$120</b></a>"
            f'<a href="{base}hourly-bot-7654321"><h6>Telegram bot</h6><p>Build a bot</p>'
            "<span>3</span> proposals <b>$15</b> <b>/hr</b></a>")
    out = list(src.parse_peopleperhour(page))
    assert [item["title"] for item in out] == ["Python scraper for prices"]
    assert out[0]["usd"] == 120 and out[0]["bids"] == 12


def test_parse_guru_reads_budget_max_date_and_quotes():
    block = ('<div class="record jobRecord"><div class="jobRecord__meta">Posted <strong>on Nov 2, 2026</strong>'
             ' &middot; <strong>9</strong> Quotes Received</div>'
             '<h2 class="jobRecord__title"><a href="/jobs/python-bot/123&SearchUrl=x">Python bot fix</a></h2>'
             '<div class="jobRecord__budget"><strong>Fixed Price</strong> | <strong>$250-$500</strong></div>'
             '<p class="jobRecord__desc">Fix a bug in my Telegram bot script</p></div>')
    hourly = block.replace("Fixed Price", "Hourly").replace("python-bot/123", "other/456")
    too_big = block.replace("$250-$500", "$500-$1,000").replace("python-bot/123", "big/789")
    out = list(src.parse_guru(block + hourly + too_big))
    assert len(out) == 1
    item = out[0]
    assert item["url"] == "https://www.guru.com/jobs/python-bot/123"
    assert item["budget"] == "Fixed Price $250-$500"
    assert item["usd"] == 500 and item["bids"] == 9 and item["date"] == "2026-11-02"


def test_parse_feed_rss_and_atom():
    rss = ("<rss><channel><item><title>[Hiring] Python script</title><link>https://a/1</link>"
           "<description>Need a quick python script, $40</description>"
           "<pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item></channel></rss>")
    atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>[Hiring] Scraper</title>'
            '<link href="https://b/2"/><updated>2026-11-02T10:00:00Z</updated>'
            "<author><name>/u/bob</name></author><content>web scraping task</content></entry></feed>")
    r = list(src.parse_feed(rss, "rss"))
    a = list(src.parse_feed(atom, "atom"))
    assert r[0]["url"] == "https://a/1" and r[0]["date"] == "2026-11-02T10:00+00:00"
    assert a[0]["url"] == "https://b/2" and a[0]["author"] == "/u/bob"
    assert a[0]["date"] == "2026-11-02T10:00+00:00"


def test_parse_feed_raises_on_invalid_xml():
    with pytest.raises(src.SourceFormatError, match="XML inválido"):
        list(src.parse_feed("<html>no es xml", "ejemplo"))
