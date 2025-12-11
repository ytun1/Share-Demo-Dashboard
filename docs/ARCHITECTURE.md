# DoughZone Dashboard Architecture

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INTERFACE LAYER                      │
│                    (Web Browser at localhost:8501)               │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │   Overview   │  │    Sales     │  │     Menu     │  Inventory│
│  │   Analytics  │  │  Analytics   │  │ Performance  │           │
│  └──────────────┘  └──────────────┘  └──────────────┘           │
│         ▲                  ▲                 ▲           ▲         │
└─────────┼──────────────────┼─────────────────┼───────────┼─────────┘
          │                  │                 │           │
          │                  ▼                 │           │
          │    ┌─────────────────────────┐    │           │
          │    │   app.py (Streamlit)    │    │           │
          │    │                         │    │           │
          │    │  - Location selector    │────┘           │
          │    │  - Date range picker    │                │
          │    │  - Tab navigation       │────────────────┘
          │    │  - Chart rendering      │
          │    │  - Data formatting      │
          │    └──────────┬──────────────┘
          │               │
          │     @st.cache_resource
          │               │
┌─────────┼───────────────┼────────────────────────────────────────┐
│         │               │       APPLICATION LOGIC LAYER           │
│         │               ▼                                         │
│         │    ┌────────────────────────┐                          │
│         │    │   database.py          │                          │
│         └───▶│                        │                          │
│              │ DatabaseManager class  │                          │
│              │                        │                          │
│              │ Query methods:         │                          │
│              │ • get_sales_summary()  │                          │
│              │ • get_menu_perf()      │                          │
│              │ • get_inventory()      │                          │
│              │ • get_reviews()        │                          │
│              │ • get_locations()      │                          │
│              │ • get_available_dates()│                          │
│              └──────────┬─────────────┘                          │
│                         │                                         │
└─────────────────────────┼──────────────────────────────────────┬──┘
                          │                                      │
                          ▼                                      │
        ┌─────────────────────────────────────────────┐         │
        │  doughzone_analytics.db (SQLite Database)   │         │
        │                                             │         │
        │  Tables:                                    │         │
        │  ├─ orders (order_id, location_id, date)  │         │
        │  ├─ order_items (items per order)         │         │
        │  ├─ payments (payment methods)            │         │
        │  ├─ inventory (stock levels)              │         │
        │  ├─ reviews (customer feedback)           │         │
        │  ├─ time_entries (staff hours)            │         │
        │  └─ import_log (import history)           │         │
        │                                             │         │
        │  Indexes on:                                │         │
        │  - (location_id, business_date)            │         │
        │  - (order_guid)                            │         │
        └───────────────┬──────────────────────────┘         │
                        │                                      │
        ┌───────────────┘               ┌──────────────────┘
        │                               │
        │ (created by)                  │ (deployed to)
        ▼                               ▼
┌──────────────────────────┐   ┌──────────────────────┐
│   import_data.py         │   │ Streamlit Cloud      │
│                          │   │ (Optional)           │
│ DataImporter class:      │   │                      │
│ • Scans data/*/YYYYMMDD/ │   │ Reads database file  │
│ • Reads CSV/Excel files  │   │ from Git repo        │
│ • Maps columns           │   │                      │
│ • Inserts into database  │   │ OR fetches from      │
│ • Logs imports           │   │ Cloud Storage        │
└───────┬──────────────────┘   └──────────────────────┘
        │
        ▼
┌──────────────────────────────────────────────────┐
│     data/ Directory (Git-ignored)                 │
│                                                   │
│  data/                                            │
│  └── 90984/ (Location ID)                         │
│      ├── 20250116/ (Date: Jan 16, 2025)          │
│      │   ├── OrderDetails.csv                    │
│      │   ├── PaymentDetails.csv                  │
│      │   ├── ItemSelectionDetails.csv            │
│      │   ├── TimeEntries.csv                     │
│      │   └── *.xlsx (Excel reports)              │
│      ├── 20250115/                               │
│      ├── 20250114/                               │
│      └── ... (more dates)                        │
└──────────────────────────────────────────────────┘
```

## Data Flow Diagram

```
Step 1: SETUP
─────────────
python -m pip install -r requirements.txt


Step 2: IMPORT DATA (One-time or on data updates)
──────────────────────────────────────────────────
                     python import_data.py
                            │
                ┌───────────┴───────────┐
                │                       │
                ▼                       ▼
        Scan data/ directory    Create schema
                │                       │
                └───────────┬───────────┘
                            │
                ┌───────────▼────────────┐
                │ For each Date folder:  │
                │ 1. Read CSV files      │
                │ 2. Read Excel files    │
                │ 3. Parse & validate    │
                │ 4. Insert to DB        │
                │ 5. Log results         │
                └───────────┬────────────┘
                            │
                            ▼
                   doughzone_analytics.db
                    (SQLite created/updated)


Step 3: RUN DASHBOARD
─────────────────────
                    streamlit run app.py
                            │
                ┌───────────┴───────────┐
                │                       │
                ▼                       ▼
        Connect to database    Load Streamlit UI
                │                       │
                ├──────────┬────────────┤
                ▼          ▼            ▼
            Query      Query        Query
            sales      menu         inventory
            data       data         data
                │          │            │
                └──────────┴────────────┘
                            │
                            ▼
                    Display in Streamlit
                    (4 tabs with charts)
```

## Database Schema

```
orders
├─ PK: order_id
├─ location_id (TEXT) ──┐
├─ business_date (TEXT) ├─ Indexed: (location_id, business_date)
├─ order_guid (TEXT) ───┼─ Unique index
├─ order_time (TEXT)    │
├─ order_type (TEXT)    │
├─ total_amount (REAL)  │
├─ subtotal (REAL)      │
├─ tax_amount (REAL)    │
├─ tip_amount (REAL)    │
├─ discount_amount (REAL)
└─ created_at (TIMESTAMP)

order_items
├─ PK: item_id
├─ FK: order_id → orders.order_id
├─ item_name (TEXT)
├─ category (TEXT)
├─ quantity (INTEGER)
├─ unit_price (REAL)
└─ total_price (REAL)

payments
├─ PK: payment_id
├─ FK: order_id → orders.order_id
├─ payment_method (TEXT)
├─ amount (REAL)
└─ payment_date (TEXT)

inventory (snapshot per date)
├─ PK: inventory_id
├─ location_id (TEXT) ──┐
├─ item_name (TEXT) ────├─ Unique: (location_id, item_name, snapshot_date)
├─ snapshot_date (TEXT) ┤ Indexed: (location_id, snapshot_date)
├─ current_stock (REAL) │
├─ reorder_level (REAL) │
├─ unit_cost (REAL)     │
├─ last_ordered (TEXT)  │
└─ category (TEXT)

reviews
├─ PK: review_id
├─ location_id (TEXT) ──┐
├─ order_guid (TEXT)    ├─ Indexed: (location_id, review_date)
├─ review_date (TEXT)   │
├─ rating (INTEGER)     │
├─ review_text (TEXT)   │
├─ sentiment (TEXT)     │
├─ category (TEXT)
└─ created_at (TIMESTAMP)

time_entries (staff)
├─ PK: entry_id
├─ location_id (TEXT) ──┐
├─ business_date (TEXT) ├─ Indexed: (location_id, business_date)
├─ employee_name (TEXT) │
├─ clock_in_time (TEXT) │
├─ clock_out_time (TEXT)│
├─ duration_minutes (INT)
└─ entry_date (TEXT)

import_log
├─ PK: import_id
├─ location_id (TEXT)
├─ business_date (TEXT)
├─ file_type (TEXT)
├─ file_name (TEXT)
├─ rows_imported (INTEGER)
└─ import_timestamp (TIMESTAMP)
```

## Import Process Flow

```
python import_data.py
        │
        ▼
Initialize DataImporter
        │
        ├─ Connect to database
        ├─ Create schema (if needed)
        │
        ▼
Scan data/ directory
        │
        ├─ Find location directories
        └─ For each location:
                │
                ├─ Find date directories
                └─ For each date:
                        │
                        ├─ Find CSV files
                        │   ├─ OrderDetails.csv → _import_order_details()
                        │   ├─ PaymentDetails.csv → _import_payment_details()
                        │   ├─ ItemSelectionDetails.csv → _import_item_selection()
                        │   ├─ TimeEntries.csv → _import_time_entries()
                        │   └─ CheckDetails.csv → _import_check_details()
                        │
                        └─ Find Excel files
                            ├─ AccountingReport.xlsx → _import_accounting_report() [stub]
                            ├─ AllItemsReport.xlsx → _import_all_items_report() [stub]
                            ├─ CashEntries.xlsx → _import_cash_entries() [stub]
                            ├─ HouseAccountExport.xlsx → _import_house_account() [stub]
                            ├─ KitchenTimings.xlsx → _import_kitchen_timings() [stub]
                            └─ ModifiersSelectionDetails.xlsx → _import_modifiers() [stub]
        │
        ▼
For each file:
    1. Read CSV/Excel with pandas
    2. For each row:
        - Validate data types
        - Map column names (flexible)
        - Insert into appropriate table
        - Skip malformed rows
    3. Commit transaction
    4. Log import: (location, date, file_type, file_name, rows_imported)
        │
        ▼
Print summary:
    - Locations processed
    - Dates processed
    - Files processed
    - Total rows imported
    - Errors encountered
```

## Streamlit Query Execution

```
User selects location and date range
        │
        ▼
app.py receives input
        │
        ├─ get_db() [cached connection]
        │
        ├─ db.get_locations() → DISTINCT location_id FROM orders
        │
        ├─ db.get_available_dates(location_id) → DISTINCT business_date
        │
        ├─ User clicks tab
        │   │
        │   ├─ Overview:
        │   │   └─ db.get_sales_summary() → GROUP BY business_date
        │   │       └─ Calculate: revenue, orders, AOV, tips, discounts
        │   │
        │   ├─ Sales Analytics:
        │   │   └─ db.get_sales_summary() [same query]
        │   │       └─ Render: line charts, trends
        │   │
        │   ├─ Menu Performance:
        │   │   └─ db.get_menu_performance() → GROUP BY item_name, category
        │   │       └─ Render: revenue and order count charts
        │   │
        │   └─ Inventory:
        │       └─ db.get_inventory_status(end_date) → WHERE snapshot_date = end_date
        │           └─ Render: inventory table with status
        │
        ▼
Render Streamlit UI (Plotly charts + tables)
```

## Deployment Architecture

### Local Development
```
Developer Machine
├─ data/ (local CSV/Excel files)
├─ doughzone_analytics.db (local SQLite)
├─ Python environment
└─ streamlit run app.py → localhost:8501
```

### Streamlit Cloud Option A: Pre-built Database
```
GitHub Repository
├─ Code: app.py, database.py, requirements.txt
├─ Database: doughzone_analytics.db (committed)
└─ .gitignore: excludes data/ folder

Streamlit Cloud
├─ Pulls from GitHub
├─ Installs requirements.txt
├─ Reads doughzone_analytics.db (read-only)
└─ Serves at: https://share.streamlit.io/[user]/dashboard-app
```

### Streamlit Cloud Option B: Cloud Storage (Future)
```
Developer Machine
├─ data/ → python import_data.py → doughzone_analytics.db
└─ Upload to Google Cloud Storage bucket

Streamlit Cloud
├─ app.py downloads database from GCS on startup
├─ Caches in Streamlit session
├─ Queries cached database
└─ Serves dashboard
```

## Performance Considerations

### Database Optimization
- Indexes on (location_id, business_date) for fast filtering
- Index on order_guid for lookups
- Indexes on review_date and inventory snapshot_date

### Streamlit Caching
- `@st.cache_resource` for database connection (singleton per session)
- `@st.cache_data` for query results (reload on script change)
- Sidebar controls cache state when date range changes

### Scalability
- SQLite suitable for ~100k+ orders
- For larger datasets: migrate to PostgreSQL or BigQuery
- Archive old dates to reduce database size

## Extension Points

### Add New Data Source
1. Add CSV/Excel file handler in `import_data.py`
2. Define schema in `database.py` (new table or existing)
3. Add query method in `DatabaseManager`
4. Create new tab in `app.py` to display data

### Add Custom Metrics
1. Write SQL query in `database.py`
2. Create method returning DataFrame
3. Call from `app.py` and render with Plotly/Streamlit

### Add Real-time Data
1. Replace import_data.py with API client (Toast, BigQuery, etc.)
2. Schedule periodic updates (cron or cloud scheduler)
3. Database remains single source of truth
