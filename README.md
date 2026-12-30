# AI-Based Climate and Noise Pollution Analysis System — Sprint Backlog API

This starter backend implements the six supplied user stories:

- **DM-01:** Import historical CSV data and HTTPS public CSV datasets.
- **DM-02:** Clean data, parse timestamps/numbers, reject invalid rows, remove duplicates.
- **DM-03:** Persist records through SQLAlchemy. PostgreSQL is supported; SQLite is the quick-start default.
- **CM-01:** Query historical temperature and humidity by location and date range.
- **NA-01:** Query historical noise readings in date order.
- **NA-02:** Classify noise readings as Low, Moderate, High, or Very High.

## Important project notes

1. Noise thresholds in `app/classification.py` are **provisional demo thresholds** (Low <40 dB, Moderate 40–<60 dB, High 60–<80 dB, Very High >=80 dB). Confirm and cite the standard/thresholds approved for your FYP before final submission.
2. This is an API/backend starter, not a complete production system. Authentication and role-based admin authorization must be added before public deployment. The import endpoints are not protected in this starter.
3. The public CSV URL endpoint should only be used with trusted dataset URLs and should be protected against SSRF and abuse before production use.
4. Dataset columns supported: `location`, `recorded_at` (or date/timestamp/datetime), and any of `temperature`, `humidity`, `noise_db` (aliases are supported in `app/cleaning.py`).

## Run on Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs

## Import sample CSV

In Swagger UI, open `POST /api/admin/import/csv`, choose `sample_dataset.csv`, and execute.

## PostgreSQL setup

Create a database named `climate_noise`, then set an environment variable before starting the app:

```powershell
$env:DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/climate_noise"
uvicorn app.main:app --reload
```

Do not commit real passwords or `.env` files.

## API endpoints

- `POST /api/admin/import/csv` — upload CSV file
- `POST /api/admin/import/csv-url?url=https://...` — import public CSV URL
- `GET /api/records` — all records, optional location/start/end filters
- `GET /api/climate/history?location=Lahore` — climate history
- `GET /api/noise/history?location=Lahore` — noise history
- `GET /api/noise/classification?location=Lahore` — classified noise records

Date filters accept ISO-8601 values, e.g. `2026-01-01T00:00:00`.
