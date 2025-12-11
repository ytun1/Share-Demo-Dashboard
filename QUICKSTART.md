# Quick Start Guide - DoughZone Dashboard

## Overview
This guide walks you through setting up and running the DoughZone Analytics Dashboard locally and deploying it to Streamlit Cloud.

## Prerequisites
- Python 3.8+
- Git
- Data files in `data/[LOCATION_ID]/[YYYYMMDD]/` directory structure

## Local Setup (5 minutes)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Import Data from CSV/Excel Files
```bash
python import_data.py
```

**What this does:**
- Scans the `data/` directory for CSV and Excel files
- Creates `doughzone_analytics.db` SQLite database
- Imports ~1000+ lines of data
- Prints summary: locations processed, dates, rows imported, errors

**Expected output:**
```
==================================================
IMPORT SUMMARY
==================================================
Locations processed: 1
Dates processed: 5
Files processed: 15
Total rows imported: 2,847
Errors encountered: 0
==================================================
```

### 3. Run the Dashboard
```bash
streamlit run app.py
```

Opens in browser at `http://localhost:8501`

## Using the Dashboard

### Dashboard Sections
1. **📈 Overview** - Summary metrics and trends (revenue, orders, tips)
2. **💰 Sales Analytics** - Daily revenue trends, AOV, discounts
3. **🍔 Menu Performance** - Top items by revenue and order count
4. **📦 Inventory** - Stock levels and reorder alerts

### Navigation
- **Sidebar**: Select location and date range
- **Charts**: Hover for details, zoom, pan, download as PNG
- **Tables**: Sortable, scrollable, formatted currency

## Deployment to Streamlit Cloud

### Step 1: Prepare Code
```bash
# Make sure all code is committed
git add .
git commit -m "Add Streamlit dashboard with database setup"
git push origin main
```

### Step 2: Create `.streamlit/secrets.toml` (Optional)
If using external APIs or cloud storage later:
```toml
[connections.doughzone]
type = "sqlite"
database = "doughzone_analytics.db"
```

### Step 3: Deploy to Streamlit Cloud
1. Go to https://share.streamlit.io
2. Click "New app"
3. Select your GitHub repo
4. Select `main` branch and `app.py` file
5. Click "Deploy"

### Step 4: Handle Data on Streamlit Cloud

**Option A: Pre-built Database (Simplest)**
```bash
# Locally:
python import_data.py
git add doughzone_analytics.db
git commit -m "Add pre-built database"
git push origin main

# On Streamlit Cloud: app reads from committed .db file
```

**Option B: Upload Data on Deployment**
Add to `app.py` on startup:
```python
import os
from import_data import DataImporter

# Auto-import on first run
if not os.path.exists("doughzone_analytics.db"):
    importer = DataImporter()
    importer.run_import()
```

## File Structure
```
dashboard-app/
├── app.py                          # Streamlit application
├── database.py                     # SQLite database manager
├── import_data.py                  # CSV/Excel importer
├── requirements.txt                # Python dependencies
├── doughzone_analytics.db          # SQLite database (created by import_data.py)
├── docs/                           # Project documentation
│   ├── CLAUDE.md                   # Development guide
│   └── ARCHITECTURE.md             # Architecture overview
├── README.md                       # Project overview
├── QUICKSTART.md                   # This file
│
├── data/                           # Raw data files (Git-ignored)
│   └── 90984/
│       ├── 20250116/
│       ├── 20250112/
│       └── ...
│
└── .gitignore                      # Excludes data/ and *.db
```

## Common Tasks

### Import New Data Files
```bash
# Add new CSV/Excel files to data/[LOCATION_ID]/[YYYYMMDD]/
# Then reimport:
python import_data.py
```

### Clear Database (Start Fresh)
```bash
# Delete database file
rm doughzone_analytics.db

# Reimport from scratch
python import_data.py
```

### Check Database
```bash
# View all imported locations
sqlite3 doughzone_analytics.db "SELECT DISTINCT location_id FROM orders;"

# View available dates for location 90984
sqlite3 doughzone_analytics.db "SELECT DISTINCT business_date FROM orders WHERE location_id='90984' ORDER BY business_date DESC;"

# Count total orders
sqlite3 doughzone_analytics.db "SELECT COUNT(*) FROM orders;"
```

## Troubleshooting

### "No data found in database"
- Verify `data/` folder exists with correct structure
- Run `python import_data.py` and check for errors
- Check that filenames match expected: `OrderDetails.csv`, `PaymentDetails.csv`, etc.

### Streamlit app doesn't start
```bash
# Check Python version
python --version  # Should be 3.8+

# Check Streamlit installation
pip install --upgrade streamlit

# Try running again
streamlit run app.py
```

### Database locked error
- Close any other Streamlit windows
- Don't run `import_data.py` while app is running
- Restart Python if needed

### Missing columns error during import
- Check that CSV files have expected column headers
- Supported column names (flexible): `order_guid`, `order_id`, `business_date`, `order_time`, `order_type`, etc.
- See `database.py` for full list of expected columns

## Next Steps

1. **Review Data**: Explore the dashboard with your actual data
2. **Customize**: Modify `app.py` to add custom metrics or charts
3. **Deploy**: Push to GitHub and deploy via Streamlit Cloud
4. **Integrate**: Later add Toast POS API or BigQuery integration

## Documentation
- **Development**: See `docs/CLAUDE.md` for architecture and development guide
- **Database**: See docstrings in `database.py` for query examples
- **Import**: See docstrings in `import_data.py` for import details

## Support
- Check console output for detailed error messages
- View import logs: `sqlite3 doughzone_analytics.db "SELECT * FROM import_log;"`
- See `docs/CLAUDE.md` "Troubleshooting" section for common issues
