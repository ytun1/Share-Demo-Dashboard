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
            'errors': 0
        }

    def close(self):
        """Close database connection."""
        self.db.close()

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
        """Process all files in a date directory."""
        csv_files = list(date_dir.glob("*.csv"))
        excel_files = list(date_dir.glob("*.xlsx"))

        # Process CSV files
        for file_path in csv_files:
            try:
                self._process_csv_file(location_id, business_date, file_path)
            except Exception as e:
                logger.error(f"Error processing {file_path.name}: {e}")
                self.import_stats['errors'] += 1

        # Process Excel files
        for file_path in excel_files:
            try:
                self._process_excel_file(location_id, business_date, file_path)
            except Exception as e:
                logger.error(f"Error processing {file_path.name}: {e}")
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

            if rows_imported > 0:
                self.db.log_import(location_id, business_date, "CSV", file_name, rows_imported)
                self.import_stats['files'] += 1
                self.import_stats['rows'] += rows_imported
                logger.info(f"      Imported {rows_imported} rows")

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
                order_time = str(row.get('order_time', '')) if pd.notna(row.get('order_time')) else None
                order_type = str(row.get('order_type', '')) if pd.notna(row.get('order_type')) else 'UNKNOWN'
                order_guid = str(row.get('order_guid', row.get('order_id', ''))) if pd.notna(row.get('order_guid')) else None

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
                    float(row.get('total_amount', 0)) if pd.notna(row.get('total_amount')) else 0,
                    float(row.get('subtotal', 0)) if pd.notna(row.get('subtotal')) else 0,
                    float(row.get('tax_amount', 0)) if pd.notna(row.get('tax_amount')) else 0,
                    float(row.get('tip_amount', 0)) if pd.notna(row.get('tip_amount')) else 0,
                    float(row.get('discount_amount', 0)) if pd.notna(row.get('discount_amount')) else 0,
                ))
                rows_imported += 1
            except Exception as e:
                logger.debug(f"Skipping row in OrderDetails: {e}")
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
                order_guid = str(row.get('order_guid', row.get('order_id', ''))) if pd.notna(row.get('order_guid')) else None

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
                        str(row.get('item_name', row.get('item', ''))) if pd.notna(row.get('item_name')) else '',
                        str(row.get('category', '')) if pd.notna(row.get('category')) else '',
                        int(row.get('quantity', 1)) if pd.notna(row.get('quantity')) else 1,
                        float(row.get('unit_price', row.get('price', 0))) if pd.notna(row.get('unit_price')) else 0,
                        float(row.get('total_price', 0)) if pd.notna(row.get('total_price')) else 0,
                    ))
                    rows_imported += 1
            except Exception as e:
                logger.debug(f"Skipping row in ItemSelectionDetails: {e}")
                continue

        self.db.connection.commit()
        return rows_imported

    def _import_check_details(self, location_id: str, business_date: str, df: pd.DataFrame) -> int:
        """Import check details (similar to order details)."""
        # Similar to order details - implement based on your actual CSV structure
        return self._import_order_details(location_id, business_date, df)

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
        """Import all items report (stub)."""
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
    print(f"Files processed: {stats['files']}")
    print(f"Total rows imported: {stats['rows']}")
    print(f"Errors encountered: {stats['errors']}")
    print("="*50)


if __name__ == "__main__":
    main()
