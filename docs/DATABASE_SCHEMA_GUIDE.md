# DoughZone Analytics BigQuery Schema Guide

This project stores analytics in a single BigQuery dataset (default: `doughzone_analytics`). The Streamlit app queries these tables directly.

## Conventions
- **Dates are strings** in `YYYYMMDD` format (`business_date`, `snapshot_date`, `review_date`). Because of the format, `BETWEEN '20250101' AND '20250131'` works correctly.
- **Location scoping**: most tables include `location_id` so queries can filter to a single restaurant/location.
- **Order join key**: `order_guid` is the primary join key across “order-level” tables.

## Tables

### `orders` (order header / totals)
One row per order.
- Keys: `order_id` (required), `order_guid` (required), `location_id` (required), `business_date` (required)
- Metrics: `total_amount`, `subtotal`, `tax_amount`, `tip_amount`, `discount_amount`
- Attributes: `order_time`, `order_type`, `created_at`

### `order_items` (line items)
Many rows per order (one per item selection).
- Join: `order_items.order_guid = orders.order_guid`
- Common fields: `item_name`, `category`, `quantity`, `unit_price`, `total_price`
- Denormalized filters: `location_id`, `business_date`

### `payments` (tenders)
Many rows per order (split payments possible).
- Join: `payments.order_guid = orders.order_guid`
- Fields: `payment_method`, `amount`, `payment_date`
- Denormalized filters: `location_id`, `business_date`

### `inventory` (snapshots)
Point-in-time inventory status (not tied to orders).
- Natural key: `location_id + item_name + snapshot_date`
- Fields: `category`, `current_stock`, `reorder_level`, `unit_cost`, `last_ordered`, `status`

### `reviews` (customer feedback)
Optional customer feedback, sometimes linkable to an order.
- Optional join: `reviews.order_guid = orders.order_guid` (when present)
- Fields: `review_id`, `review_date`, `rating`, `review_text`, `sentiment`, `category`, `location_id`

### `time_entries` (labor)
Staff time tracking by date/location.
- Common join pattern: `time_entries.location_id = orders.location_id` and `time_entries.business_date = orders.business_date`
- Fields: `employee_name`, `clock_in_time`, `clock_out_time`, `duration_minutes`

### `import_log` (ingestion audit)
Tracks files streamed into BigQuery.
- Fields: `import_id`, `location_id`, `business_date`, `file_type`, `file_name`, `rows_imported`, `import_timestamp`

## Relationships (summary)
- `orders` 1→N `order_items` (via `order_guid`)
- `orders` 1→N `payments` (via `order_guid`)
- `orders` 0→N `reviews` (via `order_guid`, optional)
- `orders` N↔N `time_entries` (by `location_id` + `business_date`, if needed)

## Parameterized filtering (recommended)
Use these parameters in generated SQL:
- `@location_id` (STRING)
- `@start_date` / `@end_date` (STRING, `YYYYMMDD`)
- `@snapshot_date` (STRING, usually the selected end date for inventory)

