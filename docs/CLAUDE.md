# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**DoughZone Analytics Dashboard** - A React/TypeScript analytics dashboard for a pizza restaurant (Dough Zone) that visualizes POS (Point of Sale) data. The dashboard is being converted from a React prototype (`doughzone_dashboard.tsx`) into a Streamlit application to read and process data files from the `data/` directory.

### Purpose
- Display sales analytics, revenue trends, and order patterns
- Track menu item performance
- Monitor inventory status and reorder levels
- Analyze customer reviews and sentiment
- AI-assisted data insights

## Architecture

### Current State (Streamlit + SQLite)
- **Frontend**: Streamlit application (`app.py`)
- **Backend Database**: SQLite (`doughzone_analytics.db`)
- **Data Import**: Python script (`import_data.py`) reads from `data/` directory
- **Charts**: Plotly for interactive visualizations
- **Data Flow**: CSV/Excel files → database → Streamlit queries

### Data Structure
The `data/` directory contains raw restaurant sales data organized by location and date:
```
data/
├── [LOCATION_ID]/                 # e.g., 90984
│   └── [YYYYMMDD]/               # e.g., 20250116
│       ├── AccountingReport.xlsx
│       ├── AllItemsReport.xlsx
│       ├── CashEntries.xlsx
│       ├── CheckDetails.csv
│       ├── HouseAccountExport.xlsx
│       ├── ItemSelectionDetails.csv
│       ├── KitchenTimings.xlsx
│       ├── ModifiersSelectionDetails.csv
│       ├── OrderDetails.csv       # Main order data
│       ├── PaymentDetails.csv     # Payment methods/amounts
│       ├── TimeEntries.csv        # Staff hours
│       └── [Other JSON files]
```

### Database Schema
SQLite database with the following tables:
- **orders**: Main order records with totals, tips, discounts
- **order_items**: Individual items within each order
- **payments**: Payment method and amount per order
- **inventory**: Stock levels, reorder points, unit costs
- **reviews**: Customer ratings and feedback
- **time_entries**: Staff clock in/out times
- **import_log**: Records of all data imports

### Data Processing Flow
1. **Raw Files**: Data remains in `data/` directory (Git-ignored)
2. **Import Script** (`import_data.py`):
   - Recursively scans `data/[LOCATION_ID]/[YYYYMMDD]/` directories
   - Reads CSV/Excel files with flexible column name matching
   - Transforms data into database schema
   - Handles missing/malformed data gracefully
   - Logs import results
3. **Streamlit App** (`app.py`):
   - Queries database using location and date range
   - Caches database connection for performance
   - Renders interactive charts and tables
   - No dependency on original file structure

## Development Workflow

### Setup & Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Verify data directory exists
ls -la data/

# Run import (one-time or whenever data files change)
python import_data.py

# Start Streamlit app
streamlit run app.py
# Opens at http://localhost:8501
```

### Import Process
The `import_data.py` script:
1. Scans `data/[LOCATION_ID]/[YYYYMMDD]/` directories
2. Processes files in order: CSV first, then Excel
3. Maps flexible column names to database schema
4. Creates/updates `doughzone_analytics.db`
5. Logs import summary to console

**Key Insight**: The database is built once from files, then Streamlit queries the DB. This decouples the dashboard from the raw file structure.

### Adding New Data Import Handlers
When adding support for new file types:

1. **Add handler in `import_data.py`** (line ~200):
   ```python
   elif "NewFileName" in file_name:
       rows_imported = self._import_new_file(location_id, business_date, df)

   def _import_new_file(self, location_id, business_date, df):
       # Parse columns, handle types, insert into appropriate table
       # Return row count
   ```

2. **Update database schema if needed** in `database.py:create_schema()`

3. **Add query method in `DatabaseManager`** to expose the data to Streamlit

4. **Update Streamlit app** (`app.py`) to display the new metric

### Data Validation
When importing files:
- Date format in folder names: `YYYYMMDD` (e.g., `20250116`)
- Column names: Flexible (underscores and camelCase both supported)
- Numeric fields: No currency symbols or commas
- Status enum values: `'good'`, `'low'`, `'critical'`
- Sentiment enum values: `'positive'`, `'neutral'`, `'negative'`

### Key Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Import data from data/ directory into database
python import_data.py

# Run dashboard locally
streamlit run app.py

# View import logs
sqlite3 doughzone_analytics.db "SELECT * FROM import_log ORDER BY import_timestamp DESC LIMIT 10;"

# Clear database (for reimporting)
sqlite3 doughzone_analytics.db "DELETE FROM orders; DELETE FROM order_items;"

# Deploy to Streamlit Cloud
# 1. Push code to GitHub (excluding data/ and *.db)
# 2. Connect repo to Streamlit Cloud: https://share.streamlit.io
# 3. Streamlit will run: pip install -r requirements.txt && streamlit run app.py
# 4. Handle data import on Streamlit Cloud (see "Deployment Notes" below)
```

## Important Code Sections

### Database Management (`database.py`)
- **`DatabaseManager` class**: Core database interface with context manager support
- **`create_schema()`**: Creates all tables with proper indexes (line ~30)
- **Query methods**: `get_sales_summary()`, `get_menu_performance()`, `get_inventory_status()`, etc.
- **Caching**: Used with `@st.cache_resource` in Streamlit for connection pooling

### Data Import (`import_data.py`)
- **`DataImporter` class**: Recursively processes `data/[LOCATION_ID]/[YYYYMMDD]/` directories
- **File handlers**: Separate methods for each file type (`_import_order_details()`, `_import_payment_details()`, etc.)
- **Flexible column mapping**: Handles underscore vs camelCase column names automatically
- **Import logging**: `log_import()` tracks which files were processed and row counts
- **Error handling**: Skips malformed rows but continues processing

### Streamlit App (`app.py`)
- **Session state**: Uses `@st.cache_resource` for database connection pooling
- **Location/date selection**: Sidebar controls for filtering data
- **Tabs**: Overview, Sales Analytics, Menu Performance, Inventory
- **Plotly integration**: Interactive charts with hover data and zoom capability
- **Data formatting**: `format_currency()` and `format_number()` helpers for display

## Deployment Notes

### Local Development
1. Keep `data/` directory with raw files (Git-ignored)
2. Run `python import_data.py` whenever data files change
3. `doughzone_analytics.db` is created and updated locally
4. Commit only code files (`.py`, `.md`, `requirements.txt`) to Git

### Streamlit Cloud Deployment
**Problem**: Streamlit Cloud can't store persistent database files between sessions.

**Solution Options**:

**Option A: Pre-built Database (Recommended for now)**
```bash
# Locally:
python import_data.py
# Commit the doughzone_analytics.db file to GitHub

# On Streamlit Cloud:
# App reads from committed .db file (read-only)
# No need to reimport data each time
```

**Option B: Cloud Storage (For production)**
```python
# Use Google Cloud Storage bucket to store database
# import_data.py uploads to GCS after import
# app.py downloads from GCS on startup
# (Requires GCS credentials in secrets)
```

**Option C: API Backend (For real-time data)**
```python
# Replace direct database queries with API calls
# Backend service manages database
# app.py is stateless and scalable
```

## Git Repository Status

The directory is initialized as a Git repo (branch: `file-fixes`). Deployment checklist:
1. ✅ `.gitignore` excludes `data/` folder and `*.db` (optional - see Deployment Notes)
2. ✅ `requirements.txt` specifies all dependencies
3. ✅ Code is modular (database.py, import_data.py, app.py)
4. Ready for GitHub → Streamlit Cloud connection

## Future Enhancements

### Planned Features
- Toast POS API integration (replace CSV imports with real-time API)
- Google BigQuery connection (for large-scale analytics)
- Advanced AI assistant with LLM integration
- Multi-location dashboards with comparative analysis
- Custom date range exports (PDF/Excel)

### Data Extension Points
- **Excel file handlers** (currently stubs): `_import_accounting_report()`, `_import_kitchen_timings()`, etc.
- **JSON file parsing**: Flexible schema handling for variable-structure JSON files
- **Review data enrichment**: Sentiment analysis, keyword extraction
- **Staff analytics**: Clock in/out patterns, labor cost analysis

## Common Issues & Troubleshooting

### "No data found in database"
- Run: `python import_data.py` to import from `data/` directory
- Check that `data/` folder contains `[LOCATION_ID]/[YYYYMMDD]/` structure

### Import errors for specific files
- Check console output from `import_data.py` for detailed error messages
- Verify column names match expected format (see Data Validation section)
- Most errors are logged and skipped - check `import_log` table

### Database locked error
- Only one `import_data.py` process can run at a time
- Close any open database connections
- `sqlite3 doughzone_analytics.db ".databases"` to check status

### Streamlit app slow/unresponsive
- Database queries are cached with `@st.cache_resource`
- If slow, check `get_locations()` and `get_available_dates()` queries
- Can add indexes for commonly filtered columns
