# Changelog

## [2025-12-10] - BigQuery Integration Fix

### Fixed
- **database/bigquery.py**: Fixed BigQueryManager initialization bug that prevented running outside Streamlit
  - Wrapped Streamlit secrets check in try/except to handle non-Streamlit execution contexts
  - Added `load_dotenv()` to properly load environment variables from .env file
  - Previously failed with `StreamlitSecretNotFoundError` when running import scripts

- **app.py**: Fixed "Ask Data a Question" feature for BigQuery compatibility
  - Changed from SQLite cursor methods (`fetchall()`, `description`) to BigQuery QueryJob methods
  - Now uses `query_job.to_dataframe()` to convert results directly to pandas DataFrame
  - Fixed AttributeError: 'QueryJob' object has no attribute 'fetchall'

- **app.py**: Fixed incorrect sorting in Menu Performance and Inventory pages
  - Removed premature string formatting of numeric columns (revenue, avg_price, unit_cost)
  - Now uses `st.column_config.NumberColumn()` for proper numeric formatting and sorting
  - Menu items now sort by revenue (descending) by default instead of order_count
  - Inventory items now sort by stock level (ascending) to show low-stock items first
  - Users can now click column headers to sort numerically instead of alphabetically

### Added
- **BigQuery Dataset**: Created `doughzone_analytics` dataset with 7 tables
  - orders (4,905 rows)
  - order_items (24,376 rows)
  - payments (0 rows)
  - inventory (2,782 rows)
  - reviews (0 rows)
  - time_entries (173 rows)
  - import_log (128 rows)

### Changed
- **import_data.py**: Updated to use CSV reader for AllItemsReport instead of Excel
  - Changed from `pd.read_excel()` to `pd.read_csv()` for better compatibility
  - Removed unnecessary `.xls` file processing

### Impact
- ✅ **Data pipeline now complete**: GCS → BigQuery → Streamlit Dashboard
- ✅ **32,236 rows imported** from 416 files across 32 dates
- ✅ **BigQuery tables now populated** and queryable from Streamlit app
- ✅ **Fixed root cause**: Dataset didn't exist because import scripts couldn't initialize BigQueryManager

### Root Cause Analysis
The issue was that while data files (416 files) were successfully uploaded to GCS, they were never being imported into BigQuery because:
1. The BigQuery dataset `doughzone_analytics` was never created
2. BigQueryManager failed to initialize when run outside Streamlit due to improper exception handling
3. Import scripts couldn't run successfully to create schema or import data

---

## [2025-12-10] - Week 2: Automated Import Pipeline

### Added - Database Schema
- **database.py**: `import_queue` table for tracking file processing
  - Tracks file hash (SHA256) for deduplication
  - Status tracking: pending/processing/completed/failed
  - Error message logging for failed imports
  - Rows imported counter per file

- **database.py**: Import queue management methods (8 new methods)
  - `add_to_import_queue()` - Add file to processing queue
  - `get_pending_imports()` - Retrieve unprocessed files
  - `mark_import_processing()` - Update status to processing
  - `mark_import_completed()` - Mark success with row count
  - `mark_import_failed()` - Log errors
  - `is_file_processed()` - Check if hash already imported
  - `get_import_queue_status()` - View queue history (audit trail)

### Added - Automation
- **automation/gcs_import_worker.py**: Automated import worker (~250 lines)
  - Polls GCS bucket every 5 minutes for new files
  - Downloads only new files (hash-based detection)
  - Runs incremental import automatically
  - Uploads updated database to GCS with versioned backups
  - Cleans up temporary files after processing

### Changed
- **import_data.py**: Added incremental import logic
  - `_calculate_file_hash()` - SHA256 hash calculation
  - `_should_process_file()` - Deduplication check before import
  - Modified `_process_date_directory()` - Hash checking integration
  - Enhanced import statistics (added 'skipped' and 'new_files' counters)
  - Improved summary output with skip counts
  - Added return values to `_process_csv_file()` and `_process_excel_file()`

- **requirements.txt**: Added worker dependency
  - schedule>=1.2.0 (for periodic task scheduling)

### Impact & Benefits
- ✅ Incremental imports - Only process new/changed files
- ✅ No duplicate data - Hash-based deduplication prevents re-imports
- ✅ Automated pipeline - Worker runs continuously without manual intervention
- ✅ Complete audit trail - import_queue table tracks all file processing
- ✅ Error recovery - Failed imports logged with error messages for debugging
- ✅ Database versioning - Timestamped backups created automatically
- ⏱️ Performance - Skips 100% of files on re-run (vs. re-processing all)

### Usage Examples
```bash
# Run import manually (incremental)
python3 import_data.py

# Start automated worker (runs every 5 minutes)
python3 -m automation.gcs_import_worker

# Check import queue status
python3 -c "from database import DatabaseManager; db = DatabaseManager(); db.connect(); print(db.get_import_queue_status())"
```

### Next Steps
- Week 3: Streamlit Cloud integration (auto-download DB from GCS, admin monitoring tab)

---

## [2025-12-10] - Week 1: GCS Storage Integration (Cloud-First Automation)

### Added - Core Infrastructure
- **automation/storage_sync.py**: GCS integration module (~350 lines)
  - Upload/download files to/from Google Cloud Storage with progress tracking
  - Database versioning with timestamped backups
  - File hash calculation (SHA256) for deduplication
  - Error handling with retries and graceful failures
  - Support for batch directory uploads
  - Metadata retrieval and file existence checks

- **upload_to_gcs.py**: Command-line upload helper script (~250 lines)
  - Interactive upload tool with file validation
  - Supports single date or all dates upload modes
  - Progress indicators and user confirmations
  - Custom bucket and credentials support
  - Validates file structure before upload (checks for CSV/Excel files)

- **test_gcs_setup.py**: GCS setup verification script
  - Checks dependencies installation
  - Validates credentials configuration
  - Tests GCS connection and permissions
  - Verifies upload capability

- **automation/__init__.py**: Package initialization
  - Exports GCSStorageSync and credential loading functions

### Added - Configuration & Documentation
- **.env.example**: Template for local GCS credentials
  - GCS_PROJECT_ID, GCS_BUCKET_NAME, GOOGLE_APPLICATION_CREDENTIALS

- **GCS_SETUP.md**: Comprehensive setup guide (2,000+ words)
  - Step-by-step GCP account and bucket creation
  - Service account setup with screenshots
  - Billing alerts configuration
  - Cost estimates and troubleshooting
  - Security best practices

### Changed
- **requirements.txt**: Added cloud storage dependencies
  - google-cloud-storage>=2.10.0
  - python-dotenv>=1.0.0
  - tqdm>=4.65.0 (progress bars)

- **.gitignore**: Enhanced security for GCS credentials
  - Added patterns: *-gcs-key.json, *service-account*.json, credentials.json
  - Protected .streamlit/secrets.toml from commits

### Impact & Benefits
- ✅ Cloud storage foundation for 27+ location scalability
- ✅ Automated upload workflow (no more manual import_data.py)
- ✅ Database versioning with timestamped backups
- ✅ Production-ready error handling and logging
- ✅ Ready for Streamlit Cloud integration (Week 3)
- 💰 Cost: ~$0.52/month (1 location), ~$7-14/month (27 locations)

### Usage Examples
```bash
# Upload all dates for a location
python upload_to_gcs.py --location 90984 --all-dates

# Upload specific date
python upload_to_gcs.py --location 90984 --date 20250210

# Test GCS setup
python test_gcs_setup.py
```

### Next Steps
- Week 2: Automated import pipeline (import_queue table, incremental imports, gcs_import_worker.py)
- Week 3: Streamlit Cloud integration (auto-download DB, admin monitoring tab)

---

## [2025-11-24] - Weekly & Monthly Trend Analysis Support

### Added
- **query_generator.py**: Support for weekly and monthly time period aggregations
  - New `_weekly_metric_trend_query()` for specific metrics by week (tax, tips, discounts)
  - New `_monthly_metric_trend_query()` for specific metrics by month
  - New `_weekly_trend_query()` for general revenue trends by week
  - New `_monthly_trend_query()` for general revenue trends by month
  - Automatic detection of "weekly", "by week", "w/w", "monthly", "by month" keywords

### Changed
- **query_generator.py**: Expanded trend detection to include weekly/monthly keywords alongside daily/trend/graph
  - Now prioritizes time-period keywords to route to appropriate grouping function
  - Uses SQLite string functions to convert YYYYMMDD format to proper date format

### Impact & Examples
- Natural language queries now support multiple time periods for flexible analysis
- Users can ask questions with different granularities:
  - Daily: "Show me daily revenue" → Daily breakdown (32 rows)
  - Weekly: "What's the weekly revenue like?" → Weekly breakdown (5 rows)
  - Monthly: "Show me monthly tax trends" → Monthly breakdown (2 rows)
- All metric types work with all time periods (revenue, tax, tips, discounts)
- Query results include appropriate aggregations (count, sum, average)

## [2025-11-24] - Inventory Date Formatting & Last Ordered Population

### Added
- **import_data.py**: Logic to populate `last_ordered` field by querying order history
  - For each inventory item, queries the most recent order date from order_items table
  - Successfully populated 85% of inventory items (items not ordered have NULL value)
  - Items with no order history (e.g., discontinued items, never-ordered menu items) remain NULL

### Changed
- **database.py**: Format `last_ordered` as MM/DD/YYYY in inventory queries
- **app.py**: Improved inventory column header from 'last_ordered' to 'Last Ordered'

### Fixed
- **inventory table**: `last_ordered` field now contains accurate order dates instead of always being NULL
  - Previous: All 2,779 inventory records had last_ordered = None
  - Current: 2,361 items (85%) show actual last order dates in MM/DD/YYYY format, 418 items (15%) with NULL indicate never-ordered items

## [2025-11-24] - UI Navigation Redesign & Branding Update

### Added
- **app.py**: Sidebar navigation with radio buttons for page selection instead of top tabs
- **app.py**: "Ask Data a Question" as dedicated front page landing experience

### Changed
- **app.py**: Replaced pizza icon (🍕) with Xiao Long Bao icon (🥟) to reflect Chinese cuisine branding
- **app.py**: Restructured navigation from horizontal tabs to vertical sidebar menu for better UX
- **app.py**: Page structure converted from `st.tabs()` to conditional page routing with if/elif statements

## [2025-11-24] - Natural Language Query & Date Formatting Feature

### Added
- **query_generator.py**: New module for converting natural language questions to SQL queries with support for:
  - Top items analysis (revenue and order count)
  - Revenue and sales metrics
  - Order type comparisons
  - Trend analysis over time
  - Inventory status queries
  - Order breakdown by type
  - Average metrics calculations
- **app.py**: "Ask Data a Question" feature with text input for natural language queries
- **app.py**: Automatic visualization generation for query results (line charts for trends, bar charts for categories)
- **app.py**: Date formatting to MM/DD/YYYY display format while maintaining YYYYMMDD database format
- **app.py**: Expandable SQL query viewer to show generated queries to users

### Fixed
- **requirements.txt**: Corrected openpyxl version from non-existent 3.11.0 to available 3.1.5
- **database.py**: Added `check_same_thread=False` parameter to sqlite3.connect() to resolve Streamlit threading errors
- **app.py**: Updated get_db() function to pass `check_same_thread=False` when connecting to database
- **import_data.py**: Fixed OrderDetails CSV column mappings (Order Id, Total, Tip, Discount Amount, Amount)
- **import_data.py**: Fixed ItemSelectionDetails CSV column mappings (Menu Item, Sales Category, Qty, Net Price)
- **import_data.py**: Changed logger.debug() to logger.warning() for better error visibility in imports
- **app.py**: Replaced non-existent px.barh() with px.bar(orientation='h') for horizontal bar charts

### Impact
- Successfully imported 9,825 orders with 24,376 order items from 3 locations across 32 dates
- Users can now ask questions like "What are the top 10 items by revenue?" and get instant visualizations
- Date selectors now display user-friendly MM/DD/YYYY format instead of database format YYYYMMDD
- Streamlit app no longer crashes with SQLite thread safety errors
- All menu performance charts now render correctly
