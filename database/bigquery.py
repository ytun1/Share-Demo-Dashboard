"""
BigQuery module for DoughZone Analytics Dashboard.
Handles BigQuery connection, schema creation, and queries.
"""

import os
import json
import logging
from typing import List, Optional, Tuple, Any
import pandas as pd
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
from google.api_core.exceptions import GoogleAPICallError
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
# Get the directory where this file is located
current_dir = Path(__file__).resolve().parent
# Go up one level to get the project root
project_root = current_dir.parent
# Load .env from project root
load_dotenv(dotenv_path=project_root / '.env')

logger = logging.getLogger(__name__)

class BigQueryManager:
    """Manages BigQuery operations for restaurant data."""

    def __init__(self, project_id: Optional[str] = None, dataset_id: str = "doughzone_analytics"):
        # Try to get project ID from environment or Streamlit secrets
        self.project_id = (
            project_id
            or os.getenv("GCS_PROJECT_ID")
            or os.getenv("GOOGLE_CLOUD_PROJECT")
            or os.getenv("GCLOUD_PROJECT")
        )
        credentials = None

        # If not found, check Streamlit secrets
        try:
            import streamlit as st

            def _get_section(names):
                for name in names:
                    if name in st.secrets:
                        return st.secrets[name]
                return None

            def _parse_credentials_info(value):
                if value is None:
                    return None
                if isinstance(value, str):
                    raw = value.strip()
                    if not raw:
                        return None
                    try:
                        return json.loads(raw)
                    except Exception:
                        return None
                try:
                    return dict(value)
                except Exception:
                    return None

            # Check for secrets (supports both [GCS] and [gcs])
            try:
                gcs_secrets = _get_section(["GCS", "gcs"])
                if not self.project_id and "GCS_PROJECT_ID" in st.secrets:
                    self.project_id = st.secrets["GCS_PROJECT_ID"]

                if gcs_secrets:
                    if not self.project_id:
                        self.project_id = gcs_secrets.get("project_id")

                    # Try to load credentials from secrets
                    if "credentials_json" in gcs_secrets:
                        from google.oauth2 import service_account
                        credentials_info = _parse_credentials_info(gcs_secrets.get("credentials_json"))
                        if not credentials_info:
                            raise ValueError("Streamlit secrets credentials_json must be a TOML table or JSON string.")
                        
                        # Fix potential private key formatting issues (unescape newlines)
                        if "private_key" in credentials_info:
                            credentials_info["private_key"] = credentials_info["private_key"].replace("\\n", "\n")

                        credentials = service_account.Credentials.from_service_account_info(credentials_info)
                        
                        # Extract project_id from credentials if not already set
                        if not self.project_id:
                            # Try multiple possible field names for project_id
                            self.project_id = (
                                credentials_info.get("project_id") or
                                credentials_info.get("project") or
                                credentials_info.get("quota_project_id")
                            )
                        
                        if self.project_id:
                            logger.info(f"Loaded credentials for project: {self.project_id}")
                        else:
                            logger.warning("Loaded credentials but could not determine project_id from them.")
            except Exception as e:
                # Not running in Streamlit context or secrets not configured
                logger.warning(f"Could not load from Streamlit secrets: {e}")

        except ImportError:
            pass

        # Validate that we have a project ID
        if not self.project_id:
            raise ValueError(
                "BigQuery project ID not found. Please set GCS_PROJECT_ID in your .env file "
                "or configure it in Streamlit secrets ([gcs] or [GCS] with project_id / credentials_json)."
            )

        self.dataset_id = dataset_id
        
        # Initialize client
        try:
            if credentials:
                self.client = bigquery.Client(credentials=credentials, project=self.project_id)
            else:
                # Fallback to default credentials (local env)
                self.client = bigquery.Client(project=self.project_id)
            
            self.dataset_ref = f"{self.project_id}.{self.dataset_id}"
            logger.info(f"Initialized BigQuery client for dataset: {self.dataset_ref}")
        except Exception as e:
            logger.error(f"Failed to initialize BigQuery client: {e}")
            raise

    def create_schema(self):
        """Create dataset and tables if they don't exist."""
        # Create dataset
        dataset = bigquery.Dataset(self.dataset_ref)
        dataset.location = "US"  # Adjust as needed
        try:
            self.client.create_dataset(dataset, exists_ok=True)
            logger.info(f"Dataset {self.dataset_ref} ready")
        except Exception as e:
            logger.error(f"Error creating dataset: {e}")
            raise

        # Define schemas
        tables = {
            "orders": [
                bigquery.SchemaField("order_id", "STRING", mode="REQUIRED"), # Using GUID as ID or constructed ID
                bigquery.SchemaField("location_id", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("business_date", "STRING", mode="REQUIRED"), # YYYYMMDD
                bigquery.SchemaField("order_guid", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("order_time", "STRING"),
                bigquery.SchemaField("order_type", "STRING"),
                bigquery.SchemaField("total_amount", "FLOAT"),
                bigquery.SchemaField("subtotal", "FLOAT"),
                bigquery.SchemaField("tax_amount", "FLOAT"),
                bigquery.SchemaField("tip_amount", "FLOAT"),
                bigquery.SchemaField("discount_amount", "FLOAT"),
                bigquery.SchemaField("created_at", "TIMESTAMP", default_value_expression="CURRENT_TIMESTAMP()"),
            ],
            "order_items": [
                bigquery.SchemaField("order_guid", "STRING", mode="REQUIRED"), # Link via GUID
                bigquery.SchemaField("item_name", "STRING"),
                bigquery.SchemaField("category", "STRING"),
                bigquery.SchemaField("quantity", "INTEGER"),
                bigquery.SchemaField("unit_price", "FLOAT"),
                bigquery.SchemaField("total_price", "FLOAT"),
                bigquery.SchemaField("location_id", "STRING"), # Denormalized for partitioning/clustering
                bigquery.SchemaField("business_date", "STRING"),
            ],
            "payments": [
                bigquery.SchemaField("order_guid", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("payment_method", "STRING"),
                bigquery.SchemaField("amount", "FLOAT"),
                bigquery.SchemaField("payment_date", "STRING"),
                bigquery.SchemaField("location_id", "STRING"),
                bigquery.SchemaField("business_date", "STRING"),
            ],
            "inventory": [
                bigquery.SchemaField("location_id", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("item_name", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("category", "STRING"),
                bigquery.SchemaField("current_stock", "FLOAT"),
                bigquery.SchemaField("reorder_level", "FLOAT"),
                bigquery.SchemaField("unit_cost", "FLOAT"),
                bigquery.SchemaField("last_ordered", "STRING"),
                bigquery.SchemaField("snapshot_date", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("status", "STRING"), # Derived field 'good', 'low', 'critical'
            ],
            "reviews": [
                bigquery.SchemaField("review_id", "STRING"), # Generated UUID
                bigquery.SchemaField("location_id", "STRING"),
                bigquery.SchemaField("order_guid", "STRING"),
                bigquery.SchemaField("review_date", "STRING"),
                bigquery.SchemaField("rating", "INTEGER"),
                bigquery.SchemaField("review_text", "STRING"),
                bigquery.SchemaField("sentiment", "STRING"),
                bigquery.SchemaField("category", "STRING"),
            ],
             "time_entries": [
                bigquery.SchemaField("location_id", "STRING"),
                bigquery.SchemaField("business_date", "STRING"),
                bigquery.SchemaField("employee_name", "STRING"),
                bigquery.SchemaField("clock_in_time", "STRING"),
                bigquery.SchemaField("clock_out_time", "STRING"),
                bigquery.SchemaField("duration_minutes", "INTEGER"),
            ],
            "import_log": [
                bigquery.SchemaField("import_id", "STRING", mode="REQUIRED"), # UUID
                bigquery.SchemaField("location_id", "STRING"),
                bigquery.SchemaField("business_date", "STRING"),
                bigquery.SchemaField("file_type", "STRING"),
                bigquery.SchemaField("file_name", "STRING"),
                bigquery.SchemaField("rows_imported", "INTEGER"),
                bigquery.SchemaField("import_timestamp", "TIMESTAMP", default_value_expression="CURRENT_TIMESTAMP()"),
            ]
        }

        for table_name, schema in tables.items():
            table_ref = f"{self.dataset_ref}.{table_name}"
            table = bigquery.Table(table_ref, schema=schema)
            
            # Clustering/Partitioning for performance
            if "business_date" in [f.name for f in schema]:
                 # Note: business_date is STRING YYYYMMDD, specialized partitioning might require DATE type. 
                 # For simplicity in this v1, we'll cluster by location_id and business_date
                 table.clustering_fields = ["location_id", "business_date"]

            try:
                self.client.create_table(table, exists_ok=True)
                logger.info(f"Table {table_name} ready")
            except Exception as e:
                logger.error(f"Error creating table {table_name}: {e}")

    def execute(self, query: str, params: Optional[List[Any]] = None) -> bigquery.QueryJob:
        """
        Execute a query. 
        Note: BigQuery params are different from SQLite. 
        Use @param_name in query and passing job_config.query_parameters
        """
        job_config = bigquery.QueryJobConfig()
        job_config.use_legacy_sql = False
        # Allows LLM-generated SQL to reference tables as `orders`, `order_items`, etc.
        job_config.default_dataset = bigquery.DatasetReference(self.project_id, self.dataset_id)
        if params:
            job_config.query_parameters = params
        
        query_job = self.client.query(query, job_config=job_config)
        return query_job

    def query_to_df(self, query: str, params: Optional[List[Any]] = None) -> pd.DataFrame:
        """Execute query and return DataFrame."""
        return self.execute(query, params).to_dataframe()

    # --- Analytics Methods (Ported from DatabaseManager) ---

    def get_sales_summary(self, location_id: str, start_date: str, end_date: str) -> pd.DataFrame:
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
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY business_date
            ORDER BY business_date
        """.format(dataset=self.dataset_ref)
        
        params = [
            bigquery.ScalarQueryParameter("location_id", "STRING", location_id),
            bigquery.ScalarQueryParameter("start_date", "STRING", start_date),
            bigquery.ScalarQueryParameter("end_date", "STRING", end_date),
        ]
        return self.query_to_df(query, params)

    def get_menu_performance(self, location_id: str, start_date: str, end_date: str) -> pd.DataFrame:
        query = """
            SELECT
                oi.item_name as item,
                oi.category,
                COUNT(*) as order_count,
                SUM(oi.total_price) as revenue,
                AVG(oi.unit_price) as avg_price
            FROM `{dataset}.order_items` oi
            WHERE oi.location_id = @location_id AND oi.business_date BETWEEN @start_date AND @end_date
            GROUP BY oi.item_name, oi.category
            ORDER BY revenue DESC
        """.format(dataset=self.dataset_ref)
        
        params = [
            bigquery.ScalarQueryParameter("location_id", "STRING", location_id),
            bigquery.ScalarQueryParameter("start_date", "STRING", start_date),
            bigquery.ScalarQueryParameter("end_date", "STRING", end_date),
        ]
        return self.query_to_df(query, params)

    def get_inventory_status(self, location_id: str, snapshot_date: str) -> pd.DataFrame:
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
            FROM `{dataset}.inventory`
            WHERE location_id = @location_id AND snapshot_date = @snapshot_date
            ORDER BY status DESC, item_name
        """.format(dataset=self.dataset_ref)
        
        params = [
            bigquery.ScalarQueryParameter("location_id", "STRING", location_id),
            bigquery.ScalarQueryParameter("snapshot_date", "STRING", snapshot_date),
        ]
        return self.query_to_df(query, params)
    
    def get_reviews(self, location_id: str, start_date: str = None, end_date: str = None, sentiment: str = None) -> pd.DataFrame:
        query = "SELECT * FROM `{dataset}.reviews` WHERE location_id = @location_id".format(dataset=self.dataset_ref)
        params = [bigquery.ScalarQueryParameter("location_id", "STRING", location_id)]

        if start_date:
            query += " AND review_date >= @start_date"
            params.append(bigquery.ScalarQueryParameter("start_date", "STRING", start_date))
        if end_date:
            query += " AND review_date <= @end_date"
            params.append(bigquery.ScalarQueryParameter("end_date", "STRING", end_date))
        if sentiment and sentiment != 'all':
            query += " AND sentiment = @sentiment"
            params.append(bigquery.ScalarQueryParameter("sentiment", "STRING", sentiment))
        
        query += " ORDER BY review_date DESC"
        return self.query_to_df(query, params)

    def get_available_dates(self, location_id: str) -> List[str]:
        query = """
            SELECT DISTINCT business_date 
            FROM `{dataset}.orders` 
            WHERE location_id = @location_id 
            ORDER BY business_date DESC
        """.format(dataset=self.dataset_ref)
        params = [bigquery.ScalarQueryParameter("location_id", "STRING", location_id)]
        
        df = self.query_to_df(query, params)
        if not df.empty:
            return df['business_date'].tolist()
        return []

    def get_locations(self) -> List[str]:
        query = "SELECT DISTINCT location_id FROM `{dataset}.orders` ORDER BY location_id".format(dataset=self.dataset_ref)
        df = self.query_to_df(query)
        if not df.empty:
            return df['location_id'].tolist()
        return []

    def log_import(self, location_id: str, business_date: str, file_type: str, file_name: str, rows_imported: int):
        import uuid
        rows_to_insert = [{
            "import_id": str(uuid.uuid4()),
            "location_id": location_id,
            "business_date": business_date,
            "file_type": file_type,
            "file_name": file_name,
            "rows_imported": rows_imported
        }]
        errors = self.client.insert_rows_json(f"{self.dataset_ref}.import_log", rows_to_insert)
        if errors:
            logger.error(f"Error logging import: {errors}")

# Convenience factory
def get_bq_manager() -> BigQueryManager:
    return BigQueryManager()
