# Changelog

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
