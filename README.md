# AI-Climate-Noise-Pollution-System
AI-Based Climate and Noise Pollution Analysis System (FYP, BSSE).

**Status:** Sprints 1 to 3 are coded and pass 22 automated tests; team review pending. Sprint 4 is not built. `sample_data/` holds made-up demo data, not measurements. `sample_dataset.csv` uses other column names and cannot be imported as it is.
Plan and Jira entries: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)

## Run on Windows (PowerShell)
    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    $env:DJANGO_DEBUG="1"
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Open http://127.0.0.1:8000. On macOS/Linux use `source .venv/bin/activate` and `export DJANGO_DEBUG=1`.

## Test
    python manage.py test

## PostgreSQL
SQLite is used by default. For PostgreSQL, `pip install "psycopg[binary]"` and set
`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`.
Never commit passwords or keys.

## Upload
Use `git push origin main`. The website file uploader can drop folders.

Diagrams: docs/diagrams.md. SQL: database/schema.sql.
