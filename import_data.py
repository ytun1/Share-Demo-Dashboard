"""
Data import script for DoughZone Analytics Dashboard.
Reads CSV and Excel files from the data/ directory and populates the SQLite database.
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List
import logging
from database import DatabaseManager, DB_PATH

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DATA_DIR = Path("data")


class DataImporter:
    """Imports restaurant data from CSV/Excel files into SQLite database."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = data_dir
        self.db = DatabaseManager()
        self.db.connect()
        self.import_stats = {
            'locations': 0,
            'dates': 0,
            'files': 0,
            'rows': 0,
            'errors': 0,
            'skipped': 0,      # Files already processed
            'new_files': 0,    # Newly discovered files
        }

    def close(self):
        """Close database connection."""
        self.db.close()

    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file for deduplication."""
        import hashlib
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _should_process_file(self, location_id: str, business_date: str, file_path: Path) -> tuple:
        """
        Check if file needs processing (hash-based deduplication).

        Returns:
            tuple: (should_process: bool, queue_id: int or None)
        """
        file_hash = self._calculate_file_hash(file_path)
        file_size = file_path.stat().st_size

        # Check if already processed
        if self.db.is_file_processed(file_hash):
            logger.info(f"Skipping already processed file: {file_path.name} (hash: {file_hash[:8]}...)")
            return (False, None)

        # Add to queue
        is_new = self.db.add_to_import_queue(
            location_id,
            business_date,
            str(file_path.name),  # Store filename only, not full path
            file_hash,
            file_size
        )

        if is_new:
            # Get queue_id for newly added file
            cursor = self.db.execute(
                "SELECT queue_id FROM import_queue WHERE file_hash = ? ORDER BY created_at DESC LIMIT 1",
                (file_hash,)
            )
            row = cursor.fetchone()
            queue_id = row[0] if row else None
            logger.info(f"New file queued for processing: {file_path.name} (queue_id: {queue_id})")
            return (True, queue_id)
        else:
            logger.info(f"File already in queue: {file_path.name}")
            return (False, None)

    def run_import(self):
        """Run full import process."""
        try:
            logger.info(f"Starting data import from {self.data_dir}")

            # Create schema if it doesn't exist
            self.db.create_schema()

            # Iterate through location directories
            if not self.data_dir.exists():
                logger.warning(f"Data directory not found: {self.data_dir}")
                return

            for location_dir in sorted(self.data_dir.iterdir()):
                if not location_dir.is_dir():
                    continue

                location_id = location_dir.name
                logger.info(f"Processing location: {location_id}")
                self.import_stats['locations'] += 1

                # Iterate through date directories
                for date_dir in sorted(location_dir.iterdir()):
                    if not date_dir.is_dir():
                        continue

                    business_date = date_dir.name
                    logger.info(f"  Processing date: {business_date}")
                    self.import_stats['dates'] += 1

                    # Process files in this date directory
                    self._process_date_directory(location_id, business_date, date_dir)

            logger.info(f"Import complete. Stats: {self.import_stats}")

        except Exception as e:
            logger.error(f"Import failed: {e}", exc_info=True)
            raise
        finally:
            self.close()

    def _process_date_directory(self, location_id: str, business_date: str, date_dir: Path):
        """Process all CSV and Excel files in a date directory with hash-based deduplication."""
        try:
            # Discover files
            csv_files = list(date_dir.glob("*.csv"))
            excel_files = list(date_dir.glob("*.xlsx"))

            # Process CSV files with deduplication
            for file_path in csv_files:
                try:
                    should_process, queue_id = self._should_process_file(location_id, business_date, file_path)

                    if not should_process:
                        self.import_stats['skipped'] += 1
                        continue

                    self.import_stats['new_files'] += 1

                    # Mark as processing
                    if queue_id:
                        self.db.mark_import_processing(queue_id)

                    # Process the file
                    rows = self._process_csv_file(location_id, business_date, file_path)

                    # Mark as completed
                    if queue_id:
                        self.db.mark_import_completed(queue_id, rows)

                except Exception as e:
                    logger.error(f"Error processing {file_path.name}: {e}")
                    if 'queue_id' in locals() and queue_id:
                        self.db.mark_import_failed(queue_id, str(e))
                    self.import_stats['errors'] += 1

            # Process Excel files with deduplication
            for file_path in excel_files:
                try:
                    should_process, queue_id = self._should_process_file(location_id, business_date, file_path)

                    if not should_process:
                        self.import_stats['skipped'] += 1
                        continue

                    self.import_stats['new_files'] += 1

                    # Mark as processing
                    if queue_id:
                        self.db.mark_import_processing(queue_id)

                    # Process the file
                    rows = self._process_excel_file(location_id, business_date, file_path)

                    # Mark as completed
                    if queue_id:
                        self.db.mark_import_completed(queue_id, rows)

                except Exception as e:
                    logger.error(f"Error processing {file_path.name}: {e}")
                    if 'queue_id' in locals() and queue_id:
                        self.db.mark_import_failed(queue_id, str(e))
                    self.import_stats['errors'] += 1

        except Exception as e:
            logger.error(f"Error in directory {date_dir}: {e}")
            self.import_stats['errors'] += 1

    def _process_csv_file(self, location_id: str, business_date: str, file_path: Path):
        """Process a CSV file based on its name."""
        file_name = file_path.name
        logger.info(f"    Importing CSV: {file_name}")

        try:
            df = pd.read_csv(file_path)
            rows_imported = 0

            if "OrderDetails" in file_name:
                rows_imported = self._import_order_details(location_id, business_date, df)
            elif "PaymentDetails" in file_name:
                rows_imported = self._import_payment_details(location_id, business_date, df)
            elif "ItemSelectionDetails" in file_name:
                rows_imported = self._import_item_selection(location_id, business_date, df)
            elif "CheckDetails" in file_name:
                rows_imported = self._import_check_details(location_id, business_date, df)
            elif "TimeEntries" in file_name:
                rows_imported = self._import_time_entries(location_id, business_date, df)
            elif "AllItemsReport" in file_name:
                rows_imported = self._import_all_items_report_csv(location_id, business_date, df)

            if rows_imported > 0:
                self.db.log_import(location_id, business_date, "CSV", file_name, rows_imported)
                self.import_stats['files'] += 1
                self.import_stats['rows'] += rows_imported
                logger.info(f"      Imported {rows_imported} rows")

            return rows_imported

        except Exception as e:
            logger.error(f"Error processing CSV {file_name}: {e}")
            raise

    def _process_excel_file(self, location_id: str, business_date: str, file_path: Path):
        """Process an Excel file based on its name."""
        file_name = file_path.name
        logger.info(f"    Importing Excel: {file_name}")

        try:
            # Read Excel file
            if "AccountingReport" in file_name:
                rows_imported = self._import_accounting_report(location_id, business_date, file_path)
            elif "AllItemsReport" in file_name:
                rows_imported = self._import_all_items_report(location_id, business_date, file_path)
            elif "CashEntries" in file_name:
                rows_imported = self._import_cash_entries(location_id, business_date, file_path)
            elif "HouseAccountExport" in file_name:
                rows_imported = self._import_house_account(location_id, business_date, file_path)
            elif "KitchenTimings" in file_name:
                rows_imported = self._import_kitchen_timings(location_id, business_date, file_path)
            elif "ModifiersSelectionDetails" in file_name:
                rows_imported = self._import_modifiers(location_id, business_date, file_path)
            else:
                logger.debug(f"No handler for {file_name}")
                rows_imported = 0

            if rows_imported > 0:
                self.db.log_import(location_id, business_date, "XLSX", file_name, rows_imported)
                self.import_stats['files'] += 1
                self.import_stats['rows'] += rows_imported
                logger.info(f"      Imported {rows_imported} rows")

            return rows_imported

        except Exception as e:
            logger.error(f"Error processing Excel {file_name}: {e}")
            raise

    def _import_order_details(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import order details from OrderDetails.csv."""
        if df.empty:
            return 0

        cursor = self.db.connection.cursor()
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                # Map actual CSV columns to database fields
                order_guid = str(row.get('Order Id', row.get('order_id', ''))) if pd.notna(row.get('Order Id')) else None
                order_time = str(row.get('Opened', '')) if pd.notna(row.get('Opened')) else None
                order_type = str(row.get('Dining Options', row.get('Service', ''))) if pd.notna(row.get('Dining Options')) else 'UNKNOWN'

                query = """
                    INSERT OR IGNORE INTO orders
                    (location_id, business_date, order_guid, order_time, order_type,
                     total_amount, subtotal, tax_amount, tip_amount, discount_amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                cursor.execute(query, (
                    location_id,
                    business_date,
                    order_guid,
                    order_time,
                    order_type,
                    float(row.get('Total', 0)) if pd.notna(row.get('Total')) else 0,
                    float(row.get('Amount', 0)) if pd.notna(row.get('Amount')) else 0,
                    float(row.get('Tax', 0)) if pd.notna(row.get('Tax')) else 0,
                    float(row.get('Tip', 0)) if pd.notna(row.get('Tip')) else 0,
                    float(row.get('Discount Amount', 0)) if pd.notna(row.get('Discount Amount')) else 0,
                ))
                rows_imported += 1
            except Exception as e:
                logger.warning(f"Skipping row in OrderDetails: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_payment_details(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import payment details."""
        if df.empty:
            return 0

        cursor = self.db.connection.cursor()
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                order_guid = str(row.get('order_guid', row.get('order_id', ''))) if pd.notna(row.get('order_guid')) else None
                payment_method = str(row.get('payment_method', '')) if pd.notna(row.get('payment_method')) else 'UNKNOWN'

                # Get order_id from order_guid
                order_id_query = "SELECT order_id FROM orders WHERE order_guid = ?"
                order_result = cursor.execute(order_id_query, (order_guid,)).fetchone()

                if order_result:
                    query = """
                        INSERT INTO payments (order_id, payment_method, amount, payment_date)
                        VALUES (?, ?, ?, ?)
                    """
                    cursor.execute(query, (
                        order_result[0],
                        payment_method,
                        float(row.get('amount', 0)) if pd.notna(row.get('amount')) else 0,
                        str(row.get('payment_date', business_date)) if pd.notna(row.get('payment_date')) else business_date,
                    ))
                    rows_imported += 1
            except Exception as e:
                logger.debug(f"Skipping row in PaymentDetails: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_item_selection(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import item selection details (order items)."""
        if df.empty:
            return 0

        cursor = self.db.connection.cursor()
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                # Map actual CSV columns to database fields
                order_guid = str(row.get('Order Id')) if pd.notna(row.get('Order Id')) else None

                # Get order_id from order_guid
                order_id_query = "SELECT order_id FROM orders WHERE order_guid = ?"
                order_result = cursor.execute(order_id_query, (order_guid,)).fetchone()

                if order_result:
                    query = """
                        INSERT INTO order_items (order_id, item_name, category, quantity, unit_price, total_price)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """
                    cursor.execute(query, (
                        order_result[0],
                        str(row.get('Menu Item', '')) if pd.notna(row.get('Menu Item')) else '',
                        str(row.get('Sales Category', '')) if pd.notna(row.get('Sales Category')) else '',
                        int(row.get('Qty', 1)) if pd.notna(row.get('Qty')) else 1,
                        float(row.get('Gross Price', 0)) if pd.notna(row.get('Gross Price')) else 0,
                        float(row.get('Net Price', 0)) if pd.notna(row.get('Net Price')) else 0,
                    ))
                    rows_imported += 1
            except Exception as e:
                logger.warning(f"Skipping row in ItemSelectionDetails: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_check_details(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import check details (similar to order details)."""
        # Similar to order details - implement based on your actual CSV structure
        return self._import_order_details(location_id, business_date, df)

    def _import_all_items_report_csv(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import all items report CSV and use it to generate inventory snapshot."""
        if df.empty:
            return 0

        cursor = self.db.connection.cursor()
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                item_name = str(row.get('Menu Item', '')) if pd.notna(row.get('Menu Item')) else ''
                category = str(row.get('Menu Group', '')) if pd.notna(row.get('Menu Group')) else ''

                if not item_name:
                    continue

                # Use Item Qty as current stock and estimate reorder level at 10% of avg daily qty
                current_stock = float(row.get('Item Qty', 0)) if pd.notna(row.get('Item Qty')) else 0
                reorder_level = max(10, current_stock * 0.1)  # 10% of current or minimum 10
                unit_cost = float(row.get('Avg Price', 0)) if pd.notna(row.get('Avg Price')) else 0

                # Get last ordered date from order history
                cursor.execute("""
                    SELECT MAX(o.business_date)
                    FROM order_items oi
                    JOIN orders o ON oi.order_id = o.order_id
                    WHERE oi.item_name = ? AND o.location_id = ?
                """, (item_name, location_id))
                last_ordered_result = cursor.fetchone()
                last_ordered = last_ordered_result[0] if last_ordered_result and last_ordered_result[0] else None

                query = """
                    INSERT OR IGNORE INTO inventory
                    (location_id, item_name, category, current_stock, reorder_level, unit_cost, last_ordered, snapshot_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """
                cursor.execute(query, (
                    location_id,
                    item_name,
                    category,
                    current_stock,
                    reorder_level,
                    unit_cost,
                    last_ordered,
                    business_date,
                ))
                rows_imported += 1
            except Exception as e:
                logger.debug(f"Skipping row in AllItemsReport CSV: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_time_entries(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import time entries (staff hours)."""
        if df.empty:
            return 0

        cursor = self.db.connection.cursor()
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                query = """
                    INSERT INTO time_entries
                    (location_id, business_date, employee_name, clock_in_time, clock_out_time, entry_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                """
                cursor.execute(query, (
                    location_id,
                    business_date,
                    str(row.get('employee_name', '')) if pd.notna(row.get('employee_name')) else '',
                    str(row.get('clock_in_time', '')) if pd.notna(row.get('clock_in_time')) else None,
                    str(row.get('clock_out_time', '')) if pd.notna(row.get('clock_out_time')) else None,
                    business_date,
                ))
                rows_imported += 1
            except Exception as e:
                logger.debug(f"Skipping row in TimeEntries: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_accounting_report(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import accounting report (stub - implement based on actual structure)."""
        # Read first sheet to inspect structure
        try:
            df = pd.read_excel(file_path, sheet_name=0)
            logger.debug(f"AccountingReport columns: {df.columns.tolist()}")
            # Implement based on actual column structure
            return 0
        except Exception as e:
            logger.debug(f"Could not read AccountingReport: {e}")
            return 0

    def _import_all_items_report(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import all items report and use it to generate inventory snapshot."""
        if not file_path.exists():
            return 0

        try:
            df = pd.read_csv(file_path)
            if df.empty:
                return 0

            cursor = self.db.connection.cursor()
            rows_imported = 0

            for _, row in df.iterrows():
                try:
                    item_name = str(row.get('Menu Item', '')) if pd.notna(row.get('Menu Item')) else ''
                    category = str(row.get('Menu Group', '')) if pd.notna(row.get('Menu Group')) else ''

                    if not item_name:
                        continue

                    # Use Item Qty as current stock and estimate reorder level at 10% of avg daily qty
                    current_stock = float(row.get('Item Qty', 0)) if pd.notna(row.get('Item Qty')) else 0
                    reorder_level = max(10, current_stock * 0.1)  # 10% of current or minimum 10
                    unit_cost = float(row.get('Avg Price', 0)) if pd.notna(row.get('Avg Price')) else 0

                    query = """
                        INSERT INTO inventory
                        (location_id, item_name, category, current_stock, reorder_level, unit_cost, snapshot_date)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                    cursor.execute(query, (
                        location_id,
                        item_name,
                        category,
                        current_stock,
                        reorder_level,
                        unit_cost,
                        business_date,
                    ))
                    rows_imported += 1
                except Exception as e:
                    logger.debug(f"Skipping row in AllItemsReport: {e}")
                    continue

            self.db.connection.commit()
            return rows_imported

        except Exception as e:
            logger.warning(f"Error importing AllItemsReport: {e}")
            return 0

    def _import_cash_entries(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import cash entries (stub)."""
        return 0

    def _import_house_account(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import house account export (stub)."""
        return 0

    def _import_kitchen_timings(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import kitchen timings (stub)."""
        return 0

    def _import_modifiers(self, location_id: str, business_date: str, file_path: Path) -> int:
        """Import modifiers selection details (stub)."""
        return 0


def main():
    """Run the import process."""
    importer = DataImporter()
    importer.run_import()

    print("\n" + "="*50)
    print("IMPORT SUMMARY")
    print("="*50)
    stats = importer.import_stats
    print(f"Locations processed: {stats['locations']}")
    print(f"Dates processed: {stats['dates']}")
    print(f"New files processed: {stats['new_files']}")
    print(f"Files skipped (already imported): {stats['skipped']}")
    print(f"Total rows imported: {stats['rows']:,}")
    print(f"Errors encountered: {stats['errors']}")
    print("="*50)


if __name__ == "__main__":
    main()
