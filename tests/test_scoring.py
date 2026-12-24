# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
from job_radar.scoring import EXCLUDE, in_budget, is_dev_work, lead, rank, score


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


def test_script_as_film_or_video_script_is_not_programming():
    assert score("Add Conflict to Comedy Script\nRewrite the second act of my script") == 0
    assert score("Edit Crime Story for Suspense\nPolish the script and the story arc") == 0
    assert score("AI Video Creator & Editor\nWrite the script and edit reels for TikTok") == 0
    assert score("Guionista para video\nNecesito guiones para automatizar mi canal") == 0


def test_non_dev_role_in_title_is_always_discarded():
    assert not is_dev_work("Native-level Tagalog listener\nRead the script, quick task")
    assert not is_dev_work("Field Trial Participants - desktop app\nInstall the Windows app, API")
    assert not is_dev_work("Vendedores a comisión para chatbot\nUsa la API oficial de Meta")
    assert not is_dev_work("AI Voice Calling Job\nCall leads with a python script")


def test_non_dev_words_in_description_are_rescued_by_clear_tech_signal():
    # La descripción menciona ventas y llamadas, pero el trabajo es una integración.
    crm = "Connect Telnyx to Zoho CRM\nSo our sales reps can log cold-calling activity"
    assert is_dev_work(crm) and score(crm + " automation") > 0
    blog = "Automate WordPress and Social Scheduling\nPublish blog posts with an automation"
    assert is_dev_work(blog) and score(blog) > 0
    assert is_dev_work("Python script to transcribe audio files with an API")
    assert not is_dev_work("Transcribe 2 hours of audio\nquick task")


def test_real_programming_tasks_still_pass():
    assert score("Fix a PHP contact form validation bug\nquick fix") > 0
    assert score("TikTok Hashtag Data Scraper\nscrape hashtags to CSV") > 0
    assert score("Python script\nbug fix for my scraper") > 0


def test_big_mobile_app_in_spanish_is_excluded():
    assert EXCLUDE.search("Desarrollo de aplicación móvil para iOS y Android")
