# Repository Guidelines

## Project Structure & Module Organization
- `app.py`: Streamlit UI; reads analytics from BigQuery and can trigger a GCS sync.
- `database/bigquery.py`: `BigQueryManager` (dataset/table creation + query helpers).
- `automation/`: GCS helpers (`storage_sync.py`) and importer (`gcs_import_worker.py`).
- `import_data.py`: streams local `data/<LOCATION_ID>/<YYYYMMDD>/` CSV/XLSX into BigQuery.
- `upload_to_gcs.py`: uploads raw files to `gs://<bucket>/raw/<LOCATION_ID>/<YYYYMMDD>/`.
- `docs/`: architecture and setup notes (`docs/ARCHITECTURE.md`, `GCS_SETUP.md`).

## Build, Test, and Development Commands
- `python -m pip install -r requirements.txt` — install runtime dependencies.
- `streamlit run app.py` — run the dashboard locally at `http://localhost:8501`.
- `python setup_check.py` — sanity-check Python version, deps, and credentials.
- `python test_gcs_setup.py` — verify GCS access (bucket listing/metadata).
- `python upload_to_gcs.py --location 90984 --all-dates` — upload local `data/` to GCS.
- `python import_data.py` — stream local `data/` into BigQuery (requires `GCS_PROJECT_ID`).
- `python -m automation.gcs_import_worker` — continuous “poll GCS → import to BigQuery” worker.

## Coding Style & Naming Conventions
- Python: 4-space indentation, PEP 8 naming (`snake_case`, `PascalCase`, `UPPER_SNAKE_CASE`).
- Keep UI in `app.py`; add data access to `database/bigquery.py` and reuse across pages.
- BigQuery SQL: use parameterized queries (`@location_id`, etc.) via `bigquery.ScalarQueryParameter`.

## Testing Guidelines
- No dedicated unit-test suite yet; use the smoke checks above plus `python -m compileall .`.
- When changing queries/schema, validate against a real dataset and keep changes backwards-compatible.

## Commit & Pull Request Guidelines
- Commits are short and imperative, often scoped by file/component (e.g., `app.py ...`, `bigquery ...`, `refactor ...`, `Week N: ...`).
- PRs: include a brief summary, run instructions, and screenshots for UI changes; call out any BigQuery/GCS config or schema changes.

## Security & Configuration
- Do not commit `data/`, `.env`, `.streamlit/secrets.toml`, or service account JSON keys (already gitignored).
- Local credentials: create `.env` via `./setup_env.sh` (sets `GCS_PROJECT_ID`, `GCS_BUCKET_NAME`, `GOOGLE_APPLICATION_CREDENTIALS`); see `GCS_SETUP.md` for Cloud setup.
