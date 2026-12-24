# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Pruebas del CLI: Markdown, exportación JSON/CSV, tolerancia a fallos y --seen."""
import csv
import json
import urllib.error
from email.message import Message

import pytest

from job_radar import cli
from job_radar.scoring import lead
from job_radar.sources import SourceFormatError


def _sample_leads():
    return [
        lead("freelancer", "Python scraper | CSV export", "Need web scraping script",
             "alice", "2026-11-02T10:00+00:00", "https://ejemplo.test/1", "USD 80-150", 4, 150),
        lead("guru", "Fix bug in Telegram bot", "Quick bug fix for python bot",
             "bob", "2026-11-02", "https://ejemplo.test/2", "Fixed Price $100", 0, 100),
        lead("reddit", "[Hiring] Automate report", "Small python automation script",
             "carol", "2026-11-01T18:00+00:00", "https://ejemplo.test/3", None, None, None),
    ]


def test_to_markdown_escapes_pipe_and_formats_missing_fields():
    ranked = cli.rank(_sample_leads())
    md = cli.to_markdown(ranked)
    lines = md.strip().splitlines()
    assert lines[0] == "| # | Puntos | Fuente | Proyecto | Presupuesto | Propuestas |"
    assert "[Python scraper / CSV export](https://ejemplo.test/1)" in md
    assert "| Fixed Price $100 | 0 |" in md
    assert "| - | - |" in md


def test_scan_continues_on_network_http_and_format_errors(monkeypatch, capsys):
    ok_lead = _sample_leads()[0]

    def fail_http():
        raise urllib.error.HTTPError("https://ejemplo.test", 429, "Too Many", Message(), None)

    def fail_timeout():
        raise TimeoutError("timed out")

    def fail_format():
        raise SourceFormatError("Workana: el formato de la página cambió")

    def ok_source():
        return [ok_lead]

    monkeypatch.setattr(cli, "SOURCES", {
        "http_err": lambda: [(fail_http, ())],
        "net_err": lambda: [(fail_timeout, ())],
        "fmt_err": lambda: [(fail_format, ())],
        "good": lambda: [(ok_source, ())],
    })

    out = cli.scan(["http_err", "net_err", "fmt_err", "good"])
    err = capsys.readouterr().err
    assert [item["url"] for item in out] == ["https://ejemplo.test/1"]
    assert "HTTP 429" in err
    assert "error de red" in err
    assert "Workana: el formato de la página cambió" in err


def test_scan_propagates_programming_errors(monkeypatch):
    def broken():
        raise TypeError("error interno inesperado")

    monkeypatch.setattr(cli, "SOURCES", {"broken": lambda: [(broken, ())]})
    with pytest.raises(TypeError, match="error interno inesperado"):
        cli.scan(["broken"])


def test_main_exports_json_csv_and_markdown(monkeypatch, tmp_path):
    leads = cli.rank(_sample_leads())
    monkeypatch.setattr(cli, "scan", lambda names, rss=(), seen=frozenset(): [
        item for item in leads if item["url"] not in seen
    ])

    out_json = tmp_path / "leads.json"
    out_csv = tmp_path / "leads.csv"
    out_md = tmp_path / "leads.md"

    rc = cli.main(["--sources", "freelancer", "--top", "2",
                   "--out", str(out_json), "--csv", str(out_csv), "--md", str(out_md)])
    assert rc == 0

    data = json.loads(out_json.read_text("utf-8"))
    assert len(data) == 3
    assert [item["url"] for item in data] == [
        "https://ejemplo.test/2",
        "https://ejemplo.test/1",
        "https://ejemplo.test/3",
    ]

    with out_csv.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0].keys()) == cli.FIELDS
    assert len(rows) == 3
    assert rows[1]["title"] == "Python scraper | CSV export"

    md_text = out_md.read_text("utf-8")
    md_lines = md_text.strip().splitlines()
    # encabezado + separador + top 2 filas
    assert len(md_lines) == 4
    assert "Python scraper / CSV export" in md_text
    assert "https://ejemplo.test/3" not in md_text


def test_seen_read_only_and_update_seen(monkeypatch, tmp_path):
    all_leads = cli.rank(_sample_leads())

    def fake_scan(names, rss=(), seen=frozenset()):
        return cli.rank([dict(item) for item in all_leads if item["url"] not in seen])

    monkeypatch.setattr(cli, "scan", fake_scan)
    seen_file = tmp_path / "seen.txt"

    # Crea el archivo si no existe y guarda solo las URLs mostradas (--top 1 -> la #1 del ranking: /2)
    cli.main(["--sources", "freelancer", "--seen", str(seen_file), "--update-seen", "--top", "1"])
    assert seen_file.read_text("utf-8").splitlines() == ["https://ejemplo.test/2"]

    # Sin --update-seen filtra vistas pero no modifica el archivo
    cli.main(["--sources", "freelancer", "--seen", str(seen_file), "--top", "1"])
    assert seen_file.read_text("utf-8").splitlines() == ["https://ejemplo.test/2"]

    # Con --update-seen añade la siguiente URL mostrada (/1), sin marcar la que no se mostró (/3)
    cli.main(["--sources", "freelancer", "--seen", str(seen_file), "--update-seen", "--top", "1"])
    assert seen_file.read_text("utf-8").splitlines() == [
        "https://ejemplo.test/2",
        "https://ejemplo.test/1",
    ]

    # En la siguiente ejecución ya solo queda /3 y también se registra
    cli.main(["--sources", "freelancer", "--seen", str(seen_file), "--update-seen", "--top", "5"])
    assert seen_file.read_text("utf-8").splitlines() == [
        "https://ejemplo.test/2",
        "https://ejemplo.test/1",
        "https://ejemplo.test/3",
    ]


def test_update_seen_requires_seen_flag():
    with pytest.raises(SystemExit):
        cli.main(["--update-seen"])


def test_main_returns_nonzero_when_all_sources_fail(monkeypatch, tmp_path, capsys):
    def fail_net():
        raise TimeoutError("timed out")

    def fail_http():
        raise urllib.error.HTTPError("https://ejemplo.test", 503, "Service Unavailable", Message(), None)

    monkeypatch.setattr(cli, "SOURCES", {
        "freelancer": lambda: [(fail_net, ())],
        "guru": lambda: [(fail_http, ())],
    })

    out_json = tmp_path / "leads.json"
    out_html = tmp_path / "sitio" / "index.html"
    out_pub = tmp_path / "sitio" / "leads.json"

    with pytest.raises(cli.AllSourcesFailedError):
        cli.scan(["freelancer", "guru"])

    rc = cli.main([
        "--sources", "freelancer", "guru",
        "--out", str(out_json),
        "--html", str(out_html),
        "--public-json", str(out_pub),
    ])
    err = capsys.readouterr().err
    assert rc != 0
    assert "ninguna fuente respondió" in err
    assert not out_json.exists()
    assert not out_html.exists()
    assert not out_pub.exists()


def test_main_succeeds_with_empty_dashboard_when_sources_respond_with_zero_leads(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "SOURCES", {
        "freelancer": lambda: [(lambda: [], ())],
        "guru": lambda: [(lambda: [], ())],
    })

    out_json = tmp_path / "leads.json"
    out_html = tmp_path / "sitio" / "index.html"
    out_pub = tmp_path / "sitio" / "leads.json"

    rc = cli.main([
        "--sources", "freelancer", "guru",
        "--out", str(out_json),
        "--html", str(out_html),
        "--public-json", str(out_pub),
    ])
    assert rc == 0
    assert json.loads(out_json.read_text("utf-8")) == []
    assert json.loads(out_pub.read_text("utf-8")) == []
    assert "Hoy no hubo oportunidades que pasaran el filtro" in out_html.read_text("utf-8")
