"""
Database module for DoughZone Analytics Dashboard.
Handles SQLite database initialization, schema creation, and queries.
"""

import sqlite3
from pathlib import Path
from typing import List, Optional
import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Database file location
DB_PATH = Path("doughzone_analytics.db")


class DatabaseManager:
    """Manages SQLite database operations for restaurant data."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.connection = None

    def connect(self, check_same_thread=True):
        """Establish database connection."""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=check_same_thread)
            self.connection.row_factory = sqlite3.Row
            logger.info(f"Connected to database: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Database connection error: {e}")
            raise

    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def execute(self, query: str, params: tuple = ()):
        """Execute a single query."""
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        return cursor

    def execute_many(self, query: str, data: List[tuple]):
        """Execute query with multiple rows of data."""
        cursor = self.connection.cursor()
        cursor.executemany(query, data)
        self.connection.commit()
        return cursor

    def commit(self):
        """Commit current transaction."""
        if self.connection:
            self.connection.commit()

    def create_schema(self):
        """Create database schema with all required tables."""
        with self.connection:
            cursor = self.connection.cursor()

            # Orders table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT NOT NULL,
                    business_date TEXT NOT NULL,
                    order_guid TEXT UNIQUE,
                    order_time TEXT,
                    order_type TEXT,
                    total_amount REAL,
                    subtotal REAL,
                    tax_amount REAL,
                    tip_amount REAL,
                    discount_amount REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(location_id, business_date, order_guid)
                )
            """)

            # Order items table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS order_items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    item_name TEXT,
                    category TEXT,
                    quantity INTEGER,
                    unit_price REAL,
                    total_price REAL,
                    FOREIGN KEY(order_id) REFERENCES orders(order_id)
                )
            """)

            # Payments table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    payment_method TEXT,
                    amount REAL,
                    payment_date TEXT,
                    FOREIGN KEY(order_id) REFERENCES orders(order_id)
                )
            """)

            # Inventory table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS inventory (
                    inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    category TEXT,
                    current_stock REAL,
                    reorder_level REAL,
                    unit_cost REAL,
                    last_ordered TEXT,
                    snapshot_date TEXT NOT NULL,
                    UNIQUE(location_id, item_name, snapshot_date)
                )
            """)

            # Reviews table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT NOT NULL,
                    order_guid TEXT,
                    review_date TEXT,
                    rating INTEGER,
                    review_text TEXT,
                    sentiment TEXT,
                    category TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Time entries table (for staff/kitchen timing)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS time_entries (
                    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT NOT NULL,
                    business_date TEXT NOT NULL,
                    employee_name TEXT,
                    clock_in_time TEXT,
                    clock_out_time TEXT,
                    duration_minutes INTEGER,
                    entry_date TEXT
                )
            """)

            # Data import log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS import_log (
                    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT,
                    business_date TEXT,
                    file_type TEXT,
                    file_name TEXT,
                    rows_imported INTEGER,
                    import_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Import queue table (for tracking file processing status)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS import_queue (
                    queue_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location_id TEXT NOT NULL,
                    business_date TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    file_size INTEGER,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    error_message TEXT,
                    rows_imported INTEGER,
                    UNIQUE(location_id, business_date, file_hash)
                )
            """)

            # Create indexes for common queries
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_location_date ON orders(location_id, business_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_order_guid ON orders(order_guid)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments(order_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventory_location_date ON inventory(location_id, snapshot_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reviews_location_date ON reviews(location_id, review_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_time_entries_location_date ON time_entries(location_id, business_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_import_queue_status ON import_queue(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_import_queue_hash ON import_queue(file_hash)")

            logger.info("Database schema created successfully")

    def get_sales_summary(self, location_id: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Get daily sales summary for a date range.

        Args:
            location_id: Restaurant location ID
            start_date: Start date (YYYYMMDD format)
            end_date: End date (YYYYMMDD format)

        Returns:
            DataFrame with daily sales metrics
        """
        query = """
            SELECT
                business_date as date,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value,
                SUM(tip_amount) as tips,
                SUM(discount_amount) as discounts,
                SUM(tax_amount) as tax_amount,
                SUM(CASE WHEN order_type = 'DELIVERY' THEN 1 ELSE 0 END) as delivery_orders,
                SUM(CASE WHEN order_type = 'DINE_IN' THEN 1 ELSE 0 END) as dine_in_orders,
                SUM(CASE WHEN order_type = 'TAKEOUT' THEN 1 ELSE 0 END) as takeout_orders
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY business_date
            ORDER BY business_date
        """
        df = pd.read_sql_query(query, self.connection, params=(location_id, start_date, end_date))
        # Convert numeric columns
        numeric_cols = ['orders', 'revenue', 'avg_order_value', 'tips', 'discounts', 'tax_amount', 'delivery_orders', 'dine_in_orders', 'takeout_orders']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        return df

    def get_menu_performance(self, location_id: str, start_date: str, end_date: str) -> pd.DataFrame:
        """Get menu item performance metrics."""
        query = """
            SELECT
                oi.item_name as item,
                oi.category,
                COUNT(*) as order_count,
                SUM(oi.total_price) as revenue,
                AVG(oi.unit_price) as avg_price
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.location_id = ? AND o.business_date BETWEEN ? AND ?
            GROUP BY oi.item_name, oi.category
            ORDER BY revenue DESC
        """
        df = pd.read_sql_query(query, self.connection, params=(location_id, start_date, end_date))
        numeric_cols = ['order_count', 'revenue', 'avg_price']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        return df

    def get_inventory_status(self, location_id: str, snapshot_date: str) -> pd.DataFrame:
        """Get current inventory levels for a specific date."""
        query = """
            SELECT
                item_name as item,
                category,
                current_stock as stock,
                reorder_level,
                unit_cost,
                last_ordered,
                CASE
                    WHEN current_stock <= 0 THEN 'critical'
                    WHEN current_stock < reorder_level THEN 'low'
                    ELSE 'good'
                END as status
            FROM inventory
            WHERE location_id = ? AND snapshot_date = ?
            ORDER BY status DESC, item_name
        """
        df = pd.read_sql_query(query, self.connection, params=(location_id, snapshot_date))
        numeric_cols = ['stock', 'reorder_level', 'unit_cost']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        # Format last_ordered as MM/DD/YYYY
        if 'last_ordered' in df.columns:
            df['last_ordered'] = pd.to_datetime(df['last_ordered'], format='%Y%m%d', errors='coerce').dt.strftime('%m/%d/%Y')
        return df

    def get_reviews(self, location_id: str, start_date: str = None, end_date: str = None, sentiment: str = None) -> pd.DataFrame:
        """Get customer reviews with optional filtering."""
        query = "SELECT * FROM reviews WHERE location_id = ?"
        params = [location_id]

        if start_date:
            query += " AND review_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND review_date <= ?"
            params.append(end_date)
        if sentiment and sentiment != 'all':
            query += " AND sentiment = ?"
            params.append(sentiment)

        query += " ORDER BY review_date DESC"
        df = pd.read_sql_query(query, self.connection, params=params)
        return df

    def get_available_dates(self, location_id: str) -> List[str]:
        """Get all available business dates for a location."""
        query = "SELECT DISTINCT business_date FROM orders WHERE location_id = ? ORDER BY business_date DESC"
        cursor = self.execute(query, (location_id,))
        return [row[0] for row in cursor.fetchall()]

    def get_locations(self) -> List[str]:
        """Get all available location IDs."""
        query = "SELECT DISTINCT location_id FROM orders ORDER BY location_id"
        cursor = self.execute(query)
        return [row[0] for row in cursor.fetchall()]

    def clear_data(self, location_id: str = None, business_date: str = None):
        """Clear data from database (for testing/reimport)."""
        try:
            with self.connection:
                cursor = self.connection.cursor()

                if location_id and business_date:
                    # Clear specific date for location
                    cursor.execute("DELETE FROM orders WHERE location_id = ? AND business_date = ?", (location_id, business_date))
                    cursor.execute("DELETE FROM inventory WHERE location_id = ? AND snapshot_date = ?", (location_id, business_date))
                    cursor.execute("DELETE FROM time_entries WHERE location_id = ? AND business_date = ?", (location_id, business_date))
                elif location_id:
                    # Clear all data for location
                    cursor.execute("DELETE FROM orders WHERE location_id = ?", (location_id,))
                    cursor.execute("DELETE FROM inventory WHERE location_id = ?", (location_id,))
                    cursor.execute("DELETE FROM time_entries WHERE location_id = ?", (location_id,))
                else:
                    # Clear entire database
                    cursor.execute("DELETE FROM order_items")
                    cursor.execute("DELETE FROM payments")
                    cursor.execute("DELETE FROM orders")
                    cursor.execute("DELETE FROM inventory")
                    cursor.execute("DELETE FROM reviews")
                    cursor.execute("DELETE FROM time_entries")

                logger.info(f"Data cleared: location_id={location_id}, business_date={business_date}")
        except sqlite3.Error as e:
            logger.error(f"Error clearing data: {e}")
            raise

    def log_import(self, location_id: str, business_date: str, file_type: str, file_name: str, rows_imported: int):
        """Log data import operation."""
        query = """
            INSERT INTO import_log (location_id, business_date, file_type, file_name, rows_imported)
            VALUES (?, ?, ?, ?, ?)
        """
        self.execute(query, (location_id, business_date, file_type, file_name, rows_imported))
        self.commit()

    # Import queue management methods
    def add_to_import_queue(self, location_id: str, business_date: str, file_path: str, file_hash: str, file_size: int = 0):
        """Add a file to the import queue."""
        query = """
            INSERT OR IGNORE INTO import_queue
            (location_id, business_date, file_path, file_hash, file_size, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
        """
        cursor = self.execute(query, (location_id, business_date, file_path, file_hash, file_size))
        self.commit()
        return cursor.rowcount > 0  # Returns True if new file was added

    def get_pending_imports(self, location_id: str = None):
        """Get all pending import queue items."""
        if location_id:
            query = "SELECT * FROM import_queue WHERE status = 'pending' AND location_id = ? ORDER BY created_at"
            cursor = self.execute(query, (location_id,))
        else:
            query = "SELECT * FROM import_queue WHERE status = 'pending' ORDER BY created_at"
            cursor = self.execute(query)
        return cursor.fetchall()

    def mark_import_processing(self, queue_id: int):
        """Mark an import as currently being processed."""
        query = "UPDATE import_queue SET status = 'processing' WHERE queue_id = ?"
        self.execute(query, (queue_id,))
        self.commit()

    def mark_import_completed(self, queue_id: int, rows_imported: int = 0):
        """Mark an import as completed successfully."""
        query = """
            UPDATE import_queue
            SET status = 'completed', processed_at = CURRENT_TIMESTAMP, rows_imported = ?
            WHERE queue_id = ?
        """
        self.execute(query, (rows_imported, queue_id))
        self.commit()

    def mark_import_failed(self, queue_id: int, error_message: str):
        """Mark an import as failed with error message."""
        query = """
            UPDATE import_queue
            SET status = 'failed', processed_at = CURRENT_TIMESTAMP, error_message = ?
            WHERE queue_id = ?
        """
        self.execute(query, (error_message, queue_id))
        self.commit()

    def is_file_processed(self, file_hash: str) -> bool:
        """Check if a file with this hash has already been processed."""
        query = "SELECT COUNT(*) FROM import_queue WHERE file_hash = ? AND status = 'completed'"
        cursor = self.execute(query, (file_hash,))
        count = cursor.fetchone()[0]
        return count > 0

    def get_import_queue_status(self, location_id: str = None) -> pd.DataFrame:
        """Get import queue status overview."""
        if location_id:
            query = """
                SELECT
                    location_id,
                    business_date,
                    file_path,
                    status,
                    created_at,
                    processed_at,
                    rows_imported,
                    error_message
                FROM import_queue
                WHERE location_id = ?
                ORDER BY created_at DESC
                LIMIT 100
            """
            df = pd.read_sql_query(query, self.connection, params=(location_id,))
        else:
            query = """
                SELECT
                    location_id,
                    business_date,
                    file_path,
                    status,
                    created_at,
                    processed_at,
                    rows_imported,
                    error_message
                FROM import_queue
                ORDER BY created_at DESC
                LIMIT 100
            """
            df = pd.read_sql_query(query, self.connection)
        return df


# Convenience function for Streamlit caching
def get_db_manager() -> DatabaseManager:
    """Factory function to get a database manager instance."""
    db = DatabaseManager()
    db.connect()
    return db
