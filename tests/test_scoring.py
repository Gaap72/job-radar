from job_radar.scoring import EXCLUDE, in_budget, lead, rank, score


def test_score_needs_technical_signal():
    assert score("Need a logo for my bakery, $50") == 0
    assert score("Need a python script to scrape prices") > 0


def test_budget_mention_adds_points():
    assert score("web scraping job, budget $80") == score("web scraping job") + 2


def test_low_competition_and_good_pay_rank_higher():
    crowded = lead("x", "Python scraper", "scrape a site", "", "", "u1", bids=120, usd=60)
    niche = lead("x", "Python scraper", "scrape a site", "", "", "u2", bids=4, usd=150)
    assert niche["score"] > crowded["score"]


def test_language_detection():
    es = lead("x", "Necesito programador", "busco alguien para una tarea urgente que automatice", "", "", "u")
    assert es["lang"] == "es"
    assert lead("x", "Fix my bot", "small task", "", "", "u")["lang"] == "en"


def test_exclude_long_term_jobs():
    assert EXCLUDE.search("Senior full-time developer")
    assert EXCLUDE.search("Empleo de tiempo completo")
    assert not EXCLUDE.search("Quick python script")


def test_budget_range():
    assert in_budget(None) and in_budget(100)
    assert not in_budget(10) and not in_budget(5000)


def test_rank_dedupes_filters_and_numbers():
    a = lead("x", "Python script fix", "bug fix", "", "2026-01-02", "same")
    b = lead("x", "Python script fix", "bug fix", "", "2026-01-02", "same")
    c = lead("x", "Full-time python developer", "long-term", "", "", "other")
    d = lead("x", "Logo design", "", "", "", "nope")
    out = rank([a, b, c, d])
    assert [item["url"] for item in out] == ["same"]
    assert out[0]["id"] == "1"


def test_rank_sorts_iso_dates_and_ignores_unparsed_formats():
    old_iso = lead("x", "Python script", "web scraping", "", "2026-11-01T10:00+00:00", "u-old")
    new_iso = lead("x", "Python script", "web scraping", "", "2026-11-02T10:00:00Z", "u-new")
    tz_earlier = lead("x", "Python script", "web scraping", "", "2026-11-02T10:30:00+02:00", "u-tz")
    raw_hoy = lead("x", "Python script", "web scraping", "", "Hoy", "u-hoy")
    raw_nov = lead("x", "Python script", "web scraping", "", "Nov 2, 2026", "u-nov")

    out = rank([raw_nov, old_iso, raw_hoy, tz_earlier, new_iso])
    # new_iso = 10:00 UTC > tz_earlier = 08:30 UTC > old_iso; sin formato ISO quedan al final en su orden relativo
    assert [item["url"] for item in out] == ["u-new", "u-tz", "u-old", "u-nov", "u-hoy"]
