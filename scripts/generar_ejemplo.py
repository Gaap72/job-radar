# SPDX-FileCopyrightText: 2026 Genaro Aurelio Antonio Pacheco (Gaap72)
# SPDX-License-Identifier: MIT
# https://github.com/Gaap72/job-radar · gaap72-fp-a065eab246
"""Genera docs/ejemplo.html con datos ficticios para demostración y capturas."""
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from job_radar.dashboard import render_dashboard  # noqa: E402
from job_radar.scoring import lead, rank  # noqa: E402

SAMPLE_DATE = datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc)
SAMPLE_SOURCES = ["freelancer", "guru", "workana", "peopleperhour", "reddit"]


def build_sample_leads():
    """Construye una lista de oportunidades ficticias puntuadas con el motor real."""
    raw = [
        lead(
            "freelancer",
            "Python script for web scraping product prices to CSV",
            "Need a quick python script for web scraping a catalog and exporting CSV.",
            "cliente_1",
            "2026-11-02T12:15+00:00",
            "https://www.freelancer.com/projects/python/scrape-prices-example",
            "USD 80-150",
            4,
            150,
        ),
        lead(
            "guru",
            "Fix bug in Telegram notification bot",
            "Small task: bug fix in an existing Python Telegram bot with webhook alerts.",
            "cliente_2",
            "2026-11-02",
            "https://www.guru.com/jobs/telegram-bot-fix-example",
            "Fixed Price $100-$250",
            14,
            250,
        ),
        lead(
            "peopleperhour",
            "Automate PDF invoice data extraction to Excel",
            "Need a simple automation script in Python to extract tables from PDF invoices.",
            "cliente_3",
            "2026-11-02T09:30+00:00",
            "https://www.peopleperhour.com/freelance-jobs/pdf-extraction-example",
            "$120",
            8,
            120,
        ),
        lead(
            "workana",
            "Automatizar reporte semanal en Google Sheets",
            "Necesito programador para una tarea rápida y urgente que automatice un reporte con Python.",
            "cliente_4",
            "2026-11-01",
            "https://www.workana.com/job/automatizar-reporte-example",
            "USD 50 - 100",
            6,
            100,
        ),
        lead(
            "freelancer",
            "API integration between Airtable and Stripe webhooks",
            "Quick task: api integration script to sync payment events into Airtable.",
            "cliente_5",
            "2026-11-01T19:45+00:00",
            "https://www.freelancer.com/projects/api/airtable-stripe-example",
            "USD 90-180",
            11,
            180,
        ),
        lead(
            "r/forhire",
            "[Hiring] Corregir error en script de raspado web",
            "Busco programador para corregir error urgente en un script que extrae datos de tablas HTML, pago $60.",
            "cliente_6",
            "2026-11-01T16:20+00:00",
            "https://www.reddit.com/r/forhire/comments/scrape-fix-example",
            "$60",
            None,
            60,
        ),
    ]
    return rank(raw)


def main():
    out_path = ROOT / "docs" / "ejemplo.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_doc = render_dashboard(build_sample_leads(), SAMPLE_DATE, SAMPLE_SOURCES, demo=True)
    out_path.write_text(html_doc, "utf-8")
    print(f"Generado: {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
