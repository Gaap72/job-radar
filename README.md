# job-radar

[![CI](https://github.com/Gaap72/job-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/Gaap72/job-radar/actions/workflows/ci.yml)

Escanea cinco plataformas freelance (más cualquier feed RSS/Atom) y ordena las **micro-tareas de programación** con mejor relación entre pago, competencia y encaje técnico. Funciona con **Python 3.10+** usando solo la biblioteca estándar, con pruebas automatizadas y CI.

*(English documentation below in the [English](#english) section.)*

## Qué hace

| Fuente | Cómo se lee | Filtro de presupuesto |
|---|---|---|
| Freelancer.com | API pública (`/projects/active`) con 22 búsquedas de nicho | Sí (máximo del rango en USD) |
| Workana | JSON incrustado en el listado HTML | Sí (máximo del rango en USD) |
| PeoplePerHour | Tarjetas HTML (solo precio fijo) | Sí (precio convertido a USD) |
| Guru | Bloques HTML (solo precio fijo) | Sí (máximo del rango en USD) |
| Reddit (`r/forhire` y similares) | Feed Atom multi-subreddit en una sola petición | No (sin campo estructurado) |
| Cualquier RSS/Atom | `--rss URL` | No (sin campo estructurado) |

Cada oportunidad recibe una **puntuación**:

- **Señal técnica:** palabras clave ponderadas en inglés y español (*scraping*, *bug fix*, *automatizar*…). Sin señal suficiente, se descarta aunque tenga presupuesto. También se descartan los trabajos que no son de programación aunque usen esas palabras: guiones de video o película, voz y pronunciación, traducción, ventas a comisión o participantes de pruebas.
- **Presupuesto:** se acepta entre **USD 25 y 600** usando un criterio único (el máximo del rango convertido a USD aproximados); bonifica a partir de USD 50 y 100. Si una oferta no trae presupuesto estructurado (como Reddit y los feeds `--rss`) o llega en una moneda no reconocida, no se filtra por rango.
- **Competencia:** penaliza cada 25 propuestas y bonifica proyectos con 20 o menos (con mayor bonificación si tienen 10 o menos).
- **Fechas y exclusiones:** las fechas legibles se normalizan a ISO 8601 (UTC) para desempatar sin mezclar formatos; se descartan empleos de tiempo completo, proyectos largos, MVP/SaaS, etc.

Además detecta el idioma (`es`/`en`) para responder en el idioma del cliente.

## Tablero diario

![Tablero diario de job-radar (ejemplo con datos ficticios)](docs/captura.png)

El tablero diario se publica en **[https://gaap72.github.io/job-radar/](https://gaap72.github.io/job-radar/)** y se actualiza cada día de forma automática.

- **Qué muestra:** las mejores oportunidades del escaneo (posición, puntuación, título enlazado a la oferta original, fuente, presupuesto, número de propuestas, idioma detectado y fecha si existe), sin descripciones completas ni recursos externos. Incluye filtros por fuente e idioma, orden por puntuación/presupuesto/fecha, modo claro/oscuro automático (`prefers-color-scheme`), cambio de interfaz ES/EN y visibilidad completa de la lista sin JavaScript.
- **Cómo se publica:** el workflow programado `.github/workflows/scan.yml` corre a diario (`14:00 UTC`) y bajo demanda, genera `sitio/index.html` y un `sitio/leads.json` limpio solo con los campos públicos del tablero (sin descripciones ni autores), y los despliega a GitHub Pages con las acciones oficiales (`configure-pages`, `upload-pages-artifact` y `deploy-pages`) **sin hacer commits** al repositorio. Si ninguna fuente responde durante el escaneo, la CLI devuelve error, el despliegue no se ejecuta y permanece publicada la versión anterior. Si haces un fork, activa GitHub Pages en **Settings → Pages** con origen **GitHub Actions** y ejecuta el workflow **Scan** una vez.
- **Aviso:** las ofertas pertenecen a sus plataformas; aquí solo se enlazan.

## Instalación y uso

Requiere **Python 3.10 o superior**.

```bash
pip install -e .
```

Una vez instalado, puedes usar el comando `job-radar` (o ejecutarlo sin instalar con `python -m job_radar`):

```bash
job-radar                                                # todas las fuentes, top 15
job-radar --sources freelancer guru --top 5              # fuentes específicas
job-radar --rss https://ejemplo.com/ofertas.xml          # añadir uno o más feeds RSS/Atom
job-radar --seen seen.txt --update-seen --out leads.json --csv leads.csv --md leads.md --html sitio/index.html
```

### Opciones de uso

| Opción | Descripción |
|---|---|
| `--sources ...` | Fuentes a escanear (`reddit`, `freelancer`, `workana`, `peopleperhour`, `guru`; por defecto todas). |
| `--rss URL ...` | Feeds RSS/Atom adicionales. |
| `--seen RUTA` | Archivo con URLs ya revisadas (una por línea) para omitirlas. |
| `--update-seen` | Añade a `--seen` las URLs mostradas en el `--top` de esa ejecución. |
| `--top N` | Cantidad de oportunidades mostradas en consola, Markdown, HTML y JSON público (por defecto `15`). |
| `--out RUTA` | Guarda todos los resultados en JSON. |
| `--csv RUTA` | Guarda todos los resultados en CSV. |
| `--md RUTA` | Guarda el top en una tabla Markdown. |
| `--html RUTA` | Guarda el top en un tablero HTML autocontenido (crea carpetas padre si no existen). |
| `--public-json RUTA` | Guarda el top en JSON solo con los campos públicos del tablero (sin descripciones ni autores). |

### Deduplicación entre ejecuciones (`--seen`)

- `--seen seen.txt` lee el archivo (una URL por línea) y omite las oportunidades ya vistas, sin modificarlo.
- Al añadir `--update-seen`, `job-radar` crea o actualiza `seen.txt` agregando **solo las URLs mostradas** (el `--top` de esa ejecución), para que las siguientes corridas no repitan lo que ya revisaste.

### Ejemplo de salida

Ejemplo generado con datos ficticios y la puntuación real del proyecto:

```text
#1 [17] USD 80-150 | propuestas: 4 | freelancer
   Python script for web scraping product prices to CSV
   https://www.freelancer.com/projects/python/scrape-prices-example
#2 [12] Fixed Price $100-$250 | propuestas: 14 | guru
   Fix bug in Telegram notification bot
   https://www.guru.com/jobs/telegram-bot-fix-example
#3 [7] USD 50 - 100 | propuestas: 6 | workana
   Automatizar reporte semanal en Google Sheets
   https://www.workana.com/job/automatizar-reporte-example

3 oportunidades
```

Tabla equivalente generada con `--md leads.md`:

| # | Puntos | Fuente | Proyecto | Presupuesto | Propuestas |
|---|---|---|---|---|---|
| 1 | 17 | freelancer | [Python script for web scraping product prices to CSV](https://www.freelancer.com/projects/python/scrape-prices-example) | USD 80-150 | 4 |
| 2 | 12 | guru | [Fix bug in Telegram notification bot](https://www.guru.com/jobs/telegram-bot-fix-example) | Fixed Price $100-$250 | 14 |
| 3 | 7 | workana | [Automatizar reporte semanal en Google Sheets](https://www.workana.com/job/automatizar-reporte-example) | USD 50 - 100 | 6 |


### Escaneo automático en GitHub Actions

El workflow **Scan** (`.github/workflows/scan.yml`) se ejecuta de forma programada una vez al día (`14:00 UTC`) y también bajo demanda desde **Actions → Scan → Run workflow**. Deja `leads.md`, `leads.csv` y `leads.json` como artefacto descargable, publica la tabla en el resumen del job y despliega el tablero (`sitio/index.html` y un `sitio/leads.json` solo con los campos públicos, sin descripciones ni autores) en GitHub Pages sin crear commits.

## Diseño

```text
job_radar/
  http.py      # GET con User-Agent honesto, reintentos (red/timeout/429) y Retry-After
  scoring.py   # puntuación, filtros, desempate por fecha ISO y ranking (sin red)
  sources.py   # una fuente = fetch_* (descarga) + parse_* (análisis puro)
  dashboard.py # tablero HTML autocontenido (CSS/JS en línea, escapado estricto, sin red)
  cli.py       # CLI, escaneo tolerante a fallos, --seen/--update-seen y exportación JSON/CSV/MD/HTML
tests/         # pruebas con pytest y datos simulados (no toca la red)
```

- **Descarga y análisis separados:** cada `parse_*` recibe texto o JSON y devuelve oportunidades, así las pruebas no dependen de internet.
- **Tolerante a fallos:** distingue errores HTTP, de red o de cambio de formato (avisa por `stderr` y sigue con las demás fuentes) de los errores de programación.
- **Uso responsable:** `User-Agent` identificable (`job-radar/<versión>`), una petición por página, reintentos con espera exponencial y nada de evadir protecciones anti-bots.

## Desarrollo

```bash
pip install -e ".[dev]"
python -m ruff check .
pytest -q
```

## Licencia

MIT © Genaro Aurelio Antonio Pacheco

## Uso y atribución

Puedes usar este código bajo la licencia MIT, también en proyectos comerciales. La condición es conservar el aviso de copyright y el texto de la licencia. Si te sirve, se agradece una mención con enlace a [este repositorio](https://github.com/Gaap72/job-radar).

Los archivos llevan un encabezado de autoría y un identificador de origen (`gaap72-fp-a065eab246`) que solo sirve para reconocer copias: es texto fijo y no recopila ni envía datos. Más en [NOTICE](NOTICE) y [CITATION.cff](CITATION.cff).

---

## English

**job-radar** scans five freelance platforms (plus any custom RSS/Atom feed) and ranks small programming gigs by pay, competition, and technical fit. Built with **Python 3.10+** using only the standard library, with unit tests and CI.

### Supported sources & scoring

- **Sources:** Freelancer.com (public API with 22 niche queries), Workana (embedded JSON), PeoplePerHour (fixed-price HTML cards), Guru (fixed-price HTML blocks), Reddit (`r/forhire` and related subreddits in one multi-subreddit Atom request), and any extra RSS/Atom feed via `--rss`.
- **Technical signal:** Weighted English and Spanish keywords (*scraping*, *bug fix*, *automatizar*, etc.). Listings without enough technical signal are dropped even if they include a budget. Non-programming work that happens to use those words is dropped too: video or film scripts, voice and pronunciation checks, translation, commission sales, or trial participants.
- **Budget filtering:** Keeps projects between **USD 25 and 600** using a consistent rule across sources (the maximum value of the range converted to approximate USD), with score bonuses at USD 50+ and 100+. Listings without a structured budget (such as Reddit and custom `--rss` feeds) or in an unrecognized currency are not filtered by budget.
- **Competition & dates:** Rewards listings with 20 or fewer proposals (extra bonus for 10 or fewer), penalizes every 25 proposals, normalizes readable dates to ISO 8601 (UTC) for tie-breaking, and filters out full-time jobs or long-term/MVP projects.
- **Language detection:** Tags each lead as `es` or `en`.

### Daily dashboard

The public daily dashboard is published at **[https://gaap72.github.io/job-radar/](https://gaap72.github.io/job-radar/)**.

- **What it shows:** The top-ranked opportunities from the daily scan (rank, score, title linked to the original listing, source, budget, proposal count, detected language, and date when available), without full descriptions or external assets. It supports in-browser filtering by source and language, sorting by score/budget/date, automatic light/dark mode (`prefers-color-scheme`), an ES/EN UI toggle, and the full list stays visible without JavaScript.
- **How it is published:** The scheduled workflow `.github/workflows/scan.yml` runs daily (`14:00 UTC`) and on demand, builds `sitio/index.html` and a clean `sitio/leads.json` containing only the public fields shown on the dashboard (without descriptions or authors), and deploys them to GitHub Pages using the official Pages actions (`configure-pages`, `upload-pages-artifact`, and `deploy-pages`) **without making commits** to the repository. If every source fails during the scan, the CLI exits with a non-zero status, deployment is skipped, and the previous version remains live. If you fork this repository, enable GitHub Pages in **Settings → Pages** with **GitHub Actions** as the source and run the **Scan** workflow once.
- **Notice:** Listings belong to their respective platforms; this page only links to them.

### Requirements & usage

Requires **Python 3.10+**.

```bash
pip install -e .
```

Run using the installed `job-radar` command (or `python -m job_radar` without installing):

```bash
job-radar                                                # all sources, top 15
job-radar --sources freelancer guru --top 5              # selected sources
job-radar --rss https://example.com/jobs.xml             # add custom RSS/Atom feeds
job-radar --seen seen.txt --update-seen --out leads.json --csv leads.csv --md leads.md --html sitio/index.html
```

| Option | Description |
|---|---|
| `--sources ...` | Sources to scan (`reddit`, `freelancer`, `workana`, `peopleperhour`, `guru`; all by default). |
| `--rss URL ...` | Extra RSS/Atom feeds. |
| `--seen PATH` | File with already reviewed URLs (one per line) to skip. |
| `--update-seen` | Appends only the displayed (`--top`) URLs to `--seen`. |
| `--top N` | Number of leads shown in console, Markdown, HTML, and public JSON outputs (default `15`). |
| `--out PATH` | Save all results to JSON. |
| `--csv PATH` | Save all results to CSV. |
| `--md PATH` | Save top results as a Markdown table. |
| `--html PATH` | Save top results as a self-contained HTML dashboard (creates parent directories if needed). |
| `--public-json PATH` | Save top results to JSON with only the public dashboard fields (no descriptions or authors). |

- `--seen seen.txt` skips URLs already listed in the file (one per line) without modifying it.
- `--update-seen` appends only the displayed (`--top`) URLs to `seen.txt` so subsequent runs automatically skip leads you already reviewed.
- **Scheduled GitHub Actions workflow:** `.github/workflows/scan.yml` runs daily at `14:00 UTC` (and manually via **Actions → Scan → Run workflow**), uploading `leads.md`, `leads.csv`, and `leads.json` as downloadable artifacts, publishing the Markdown table in the job summary, and deploying `sitio/index.html` plus a sanitized `sitio/leads.json` (public fields only, no descriptions or authors) to GitHub Pages without committing to the repo.

### Architecture & development

- **Separated I/O and parsing:** `fetch_*` handles HTTP while `parse_*` is pure parsing, keeping tests fast and offline.
- **Resilient & respectful:** Identifies itself honestly (`job-radar/<version>`), retries network/timeout/5xx/429 errors with exponential backoff and `Retry-After`, distinguishes source/format errors from programming bugs, and never bypasses anti-bot protections.

```bash
pip install -e ".[dev]"
python -m ruff check .
pytest -q
```

### License

MIT © Genaro Aurelio Antonio Pacheco

### Use and attribution

You may use this code under the MIT License, including in commercial projects, as long as you keep the copyright notice and the license text. If you find it useful, a mention linking to [this repository](https://github.com/Gaap72/job-radar) is appreciated.

Files carry an authorship header and an origin identifier (`gaap72-fp-a065eab246`) whose only purpose is to recognize copies: it is fixed text and neither collects nor sends data. See [NOTICE](NOTICE) and [CITATION.cff](CITATION.cff).
