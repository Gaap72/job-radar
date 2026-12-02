"""Pruebas del análisis de cada fuente con HTML/JSON de ejemplo (sin red)."""
import html
import json

from job_radar import sources as src


def test_to_usd():
    assert src.to_usd("$1,200") == 1200
    assert src.to_usd("£100") == 130
    assert src.to_usd("Fixed Price") is None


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
    assert [l["url"] for l in out] == ["https://www.freelancer.com/projects/p/1"]
    assert out[0]["usd"] == 150 and out[0]["bids"] == 7 and out[0]["budget"] == "USD 30-150"


def test_parse_workana_skips_big_projects():
    results = {"results": [
        {"title": '<span title="Automatizar reporte en Python">x</span>', "slug": "auto-reporte",
         "description": "Necesito automatizar un reporte", "authorName": "Ana", "postedDate": "Hoy",
         "budget": "USD 50 - 100", "totalBids": "5 propuestas"},
        {"title": '<span title="Sistema completo">x</span>', "slug": "grande",
         "description": "Proyecto grande de automatización", "authorName": "Luis", "postedDate": "Hoy",
         "budget": "USD 1000+", "totalBids": "40"},
    ]}
    page = f"<div :results-initials='{html.escape(json.dumps(results), quote=True)}'></div>"
    out = list(src.parse_workana(page))
    assert len(out) == 1
    assert out[0]["title"] == "Automatizar reporte en Python" and out[0]["bids"] == 5


def test_parse_peopleperhour_keeps_fixed_price_only():
    base = "https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/"
    page = (f'<a href="{base}python-scraper-1234567"><h6>Python scraper for prices</h6>'
            "<p>Scrape a site to CSV</p><span>12</span> <span>proposals</span> by <b>Sam</b> <b>$120</b></a>"
            f'<a href="{base}hourly-bot-7654321"><h6>Telegram bot</h6><p>Build a bot</p>'
            "<span>3</span> proposals <b>$15</b> <b>/hr</b></a>")
    out = list(src.parse_peopleperhour(page))
    assert [l["title"] for l in out] == ["Python scraper for prices"]
    assert out[0]["usd"] == 120 and out[0]["bids"] == 12


def test_parse_guru_reads_budget_and_quotes():
    block = ('<div class="record jobRecord"><div class="jobRecord__meta">Posted <strong>on Nov 2, 2026</strong>'
             ' &middot; <strong>9</strong> Quotes Received</div>'
             '<h2 class="jobRecord__title"><a href="/jobs/python-bot/123&SearchUrl=x">Python bot fix</a></h2>'
             '<div class="jobRecord__budget"><strong>Fixed Price</strong> | <strong>$250-$500</strong></div>'
             '<p class="jobRecord__desc">Fix a bug in my Telegram bot script</p></div>')
    hourly = block.replace("Fixed Price", "Hourly").replace("python-bot/123", "other/456")
    out = list(src.parse_guru(block + hourly))
    assert len(out) == 1
    l = out[0]
    assert l["url"] == "https://www.guru.com/jobs/python-bot/123"
    assert l["budget"] == "Fixed Price $250-$500" and l["usd"] == 250 and l["bids"] == 9


def test_parse_feed_rss_and_atom():
    rss = ("<rss><channel><item><title>[Hiring] Python script</title><link>https://a/1</link>"
           "<description>Need a quick python script, $40</description>"
           "<pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item></channel></rss>")
    atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>[Hiring] Scraper</title>'
            '<link href="https://b/2"/><updated>2026-11-02T10:00:00Z</updated>'
            "<author><name>/u/bob</name></author><content>web scraping task</content></entry></feed>")
    r = list(src.parse_feed(rss, "rss"))
    a = list(src.parse_feed(atom, "atom"))
    assert r[0]["url"] == "https://a/1" and r[0]["date"].startswith("2026-11-02")
    assert a[0]["url"] == "https://b/2" and a[0]["author"] == "/u/bob"
