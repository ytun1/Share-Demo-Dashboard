# Repository Guidelines

## Project Structure & Module Organization
The repository is a daily snapshot of Dough Zone location 90984. Raw vendor exports live under `90984/`, and each subfolder follows the `YYYYMMDD/` convention (for example, `90984/20250209/`). Every dated folder must contain the full export set: operational tables such as `OrderDetails.csv`, `PaymentDetails.csv`, `KitchenTimings.csv`, and `TimeEntries.csv`, plus menu JSON files (`MenuExport*.json`) and the accounting workbook. Keep intermediate notebooks, dashboards, or ad-hoc scratch files outside of these dated folders so the history of raw inputs stays auditable.

## Data Refresh & Validation Workflow
Create a new drop by mirroring the most recent tree: `mkdir -p 90984/20250210` and copy the exact filenames received from Revel. After copying, confirm file counts and schema consistency before committing. A quick spot-check can be done inline:

```bash
python - <<'PY'
import pandas as pd
orders = pd.read_csv("90984/20250209/OrderDetails.csv")
payments = pd.read_csv("90984/20250209/PaymentDetails.csv")
print(orders.columns.tolist())
print(payments['PaymentAmount'].sum())
PY
```

Any derived aggregations should be produced in downstream analytics projects; only canonical exports belong here.

## Database & Automation
Provision PostgreSQL schemas once via `python setup_database.py --host 127.0.0.1 --port 5432 --dbname postgres --user postgres`. Load new drops with `python load_data.py --location 90984 --date 20250210 --host 127.0.0.1 --user postgres --password '<secret>'`. To keep up automatically, configure cron (or launchd) to run `python auto_loader.py --location 90984 --root "<repo-root>" --host 127.0.0.1 --user postgres` every 30 minutes; the script checks `meta.etl_run_log` and only loads missing folders. Update `.pgpass` or `DATABASE_URL` env vars instead of storing passwords in code.

## Coding Style & Naming Conventions
When adding helper scripts or notebooks, default to Python 3.11, use 4-space indentation, and name modules `snake_case.py`. Prefer pandas for tabular work and keep variable names descriptive (`order_df`, `payment_totals`). Always name dated folders `YYYYMMDD` with no separators, matching the POS export naming.

## Testing Guidelines
Because this is a data repository, “tests” are validation checks. Verify row counts against the vendor dashboards, ensure `CheckDetails.csv` and `OrderDetails.csv` share matching `CheckId` values, and confirm currency columns round to two decimals. If you automate checks, mirror the inline pattern above or place scripts under `tools/` and run them with `python tools/validate_exports.py 20250209`. Document any anomalies in a `NOTES.md` file inside the dated folder so downstream analysts understand deviations.

## Commit & Pull Request Guidelines
Use concise, present-tense subjects that identify the date, e.g., `data: add 20250209 exports` or `fix: patch missing payments 20250124`. Commits should only include the new dated folder plus any documentation updates. Pull requests must summarize the change, list validation evidence (row counts, payment totals), and call out impacted dashboards or notebooks. If sensitive figures change materially, attach before/after screenshots from the analytics dashboard or finance source system to speed up review.

## Security & Compliance
These files include financial and labor data, so keep everything in the encrypted Drive workspace and never email exports. Redact customer-level fields before sharing snippets in issues. Remove credentials or API tokens from notebooks before committing, and prefer environment variables for any future automation scripts.

## Dashboard & Analytics
`dashboard.py` is the Streamlit front end. Install dependencies with `pip install streamlit pandas psycopg[binary]`, run `streamlit run dashboard.py`, and select a date folder; toggle “PostgreSQL Insights” in the sidebar to show multi-day metrics (requires the database to be loaded). For reproducibility, keep environment-specific settings (paths, DSNs) in `.streamlit/secrets.toml` or shell exports instead of hard-coding them.
