"""
Natural Language to SQL Query Generator for DoughZone Analytics.
Converts user questions into BigQuery Standard SQL queries.
"""

from typing import Optional, Tuple, List, Dict, Any
from google.cloud import bigquery

class QueryGenerator:
    """Converts natural language questions into BigQuery SQL queries."""

    def __init__(self, db):
        self.db = db
        # Keywords map (same as before)

    def generate_query(self, question: str, location_id: str, start_date: str, end_date: str) -> Tuple[Optional[str], str, Optional[List[Any]]]:
        """
        Generate SQL query from natural language question.
        Returns: (query_str, description, parameters_list)
        """
        question_lower = question.lower().strip()
        
        # Base params for most queries
        params = [
            bigquery.ScalarQueryParameter("location_id", "STRING", location_id),
            bigquery.ScalarQueryParameter("start_date", "STRING", start_date),
            bigquery.ScalarQueryParameter("end_date", "STRING", end_date)
        ]

        # Helper to get params with just date for snapshots
        def get_snapshot_params():
            return [
                bigquery.ScalarQueryParameter("location_id", "STRING", location_id),
                bigquery.ScalarQueryParameter("snapshot_date", "STRING", end_date)
            ]

        # 1. TRENDS
        if any(word in question_lower for word in ['daily', 'by day', 'weekly', 'by week', 'w/w', 'monthly', 'by month', 'trend', 'over time', 'graph', 'chart']):
            is_weekly = any(word in question_lower for word in ['weekly', 'by week', 'w/w'])
            is_monthly = any(word in question_lower for word in ['monthly', 'by month'])

            if any(word in question_lower for word in ['tax']):
                metric = 'tax_amount'
                label = 'Tax Amount'
            elif any(word in question_lower for word in ['tip', 'tips']):
                metric = 'tip_amount'
                label = 'Tips'
            elif any(word in question_lower for word in ['discount']):
                metric = 'discount_amount'
                label = 'Discounts'
            else:
                # General revenue/order trend
                if is_weekly:
                    return self._weekly_trend_query(), "📊 Weekly Revenue Trend", params
                elif is_monthly:
                    return self._monthly_trend_query(), "📊 Monthly Revenue Trend", params
                else:
                    return self._trend_query(), "📉 Revenue Trend Over Time", params

            # Specific metric trend
            if is_weekly:
                return self._weekly_metric_trend_query(metric), f"📊 {label} by Week", params
            elif is_monthly:
                return self._monthly_metric_trend_query(metric), f"📊 {label} by Month", params
            else:
                return self._metric_trend_query(metric), f"📊 {label} by Day", params

        # 2. TOTALS
        if any(word in question_lower for word in ['tax total', 'total tax', 'tax amount']):
            return self._specific_metric_query('tax_amount', 'Tax Amount Total'), f"💵 Tax Total", params
        if any(word in question_lower for word in ['tips total', 'total tips', 'total tip']):
            return self._specific_metric_query('tip_amount', 'Tips Total'), f"💵 Tips Total", params
        if any(word in question_lower for word in ['discount total', 'total discount', 'discounts total']):
            return self._specific_metric_query('discount_amount', 'Discounts Total'), f"💵 Discounts Total", params
        if any(word in question_lower for word in ['revenue', 'sales', 'earn']):
             return self._specific_metric_query('total_amount', 'Revenue Total'), f"💵 Revenue Total", params

        # 3. TOP ITEMS
        if any(word in question_lower for word in ['top', 'best', 'popular']):
             return self._top_items_query(question_lower), "📊 Top Items", params

        # 4. INVENTORY
        if any(word in question_lower for word in ['inventory', 'stock', 'low', 'reorder']):
            return self._inventory_query(), "📦 Inventory Status", get_snapshot_params()

        # 5. ORDER COUNTS
        if any(word in question_lower for word in ['orders', 'how many']) and 'average' not in question_lower:
             return self._orders_query(), "📊 Order Count Breakdown", params

        # 6. AVERAGES
        if any(word in question_lower for word in ['average', 'avg', 'mean']):
             return self._average_query(), "📊 Average Metrics", params

        # 7. COMPARISON
        if any(word in question_lower for word in ['compare', 'vs', 'versus']):
             return self._comparison_query(), "📈 Order Type Comparison", params
        
        return None, "❌ Could not understand question", None

    # --- SQL Builders (BigQuery Syntax) ---

    def _trend_query(self):
        return """
            SELECT
                business_date as date,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY business_date
            ORDER BY business_date
        """.format(dataset=self.db.dataset_ref)

    def _weekly_trend_query(self):
        return """
            SELECT
                FORMAT_DATE('%Y-W%U', PARSE_DATE('%Y%m%d', business_date)) as week,
                COUNT(*) as orders,
                SUM(total_amount) as revenue
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY week
            ORDER BY week
        """.format(dataset=self.db.dataset_ref)

    def _monthly_trend_query(self):
        return """
            SELECT
                SUBSTR(business_date, 1, 6) as month,
                COUNT(*) as orders,
                SUM(total_amount) as revenue
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY month
            ORDER BY month
        """.format(dataset=self.db.dataset_ref)

    def _metric_trend_query(self, metric):
        return f"""
            SELECT
                business_date as date,
                SUM({metric}) as value
            FROM `{self.db.dataset_ref}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY business_date
            ORDER BY business_date
        """

    def _weekly_metric_trend_query(self, metric):
         return f"""
            SELECT
                FORMAT_DATE('%Y-W%U', PARSE_DATE('%Y%m%d', business_date)) as week,
                SUM({metric}) as value
            FROM `{self.db.dataset_ref}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY week
            ORDER BY week
        """

    def _monthly_metric_trend_query(self, metric):
        return f"""
            SELECT
                SUBSTR(business_date, 1, 6) as month,
                SUM({metric}) as value
            FROM `{self.db.dataset_ref}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY month
            ORDER BY month
        """

    def _specific_metric_query(self, metric_field, label):
        return f"""
            SELECT
                '{label}' as metric,
                SUM({metric_field}) as total
            FROM `{self.db.dataset_ref}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
        """

    def _top_items_query(self, question):
        limit = 10
        if 'top 5' in question: limit = 5
        elif 'top 15' in question: limit = 15
        elif 'top 20' in question: limit = 20

        if 'revenue' in question:
            order_clause = 'SUM(oi.total_price) DESC'
        else:
            order_clause = 'COUNT(*) DESC'

        return f"""
            SELECT
                oi.item_name as item,
                oi.category,
                COUNT(*) as order_count,
                SUM(oi.total_price) as revenue,
                AVG(oi.unit_price) as avg_price
            FROM `{self.db.dataset_ref}.order_items` oi
            WHERE oi.location_id = @location_id AND oi.business_date BETWEEN @start_date AND @end_date
            GROUP BY oi.item_name, oi.category
            ORDER BY {order_clause}
            LIMIT {limit}
        """

    def _inventory_query(self):
        return """
            SELECT
                item_name,
                category,
                current_stock as stock,
                reorder_level,
                status
            FROM `{dataset}.inventory`
            WHERE location_id = @location_id AND snapshot_date = @snapshot_date
            ORDER BY status DESC, item_name
        """.format(dataset=self.db.dataset_ref)

    def _orders_query(self):
        return """
            SELECT
                business_date as date,
                COUNT(*) as total_orders,
                SUM(CASE WHEN order_type = 'DELIVERY' THEN 1 ELSE 0 END) as delivery,
                SUM(CASE WHEN order_type = 'DINE_IN' THEN 1 ELSE 0 END) as dine_in,
                SUM(CASE WHEN order_type = 'TAKEOUT' THEN 1 ELSE 0 END) as takeout
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY business_date
            ORDER BY business_date DESC
        """.format(dataset=self.db.dataset_ref)

    def _average_query(self):
         return """
            SELECT
                'Average Order Value' as metric,
                AVG(total_amount) as value
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            UNION ALL
            SELECT
                'Average Tip' as metric,
                AVG(tip_amount) as value
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
        """.format(dataset=self.db.dataset_ref)

    def _comparison_query(self):
        return """
            SELECT
                order_type,
                COUNT(*) as order_count,
                SUM(total_amount) as revenue
            FROM `{dataset}.orders`
            WHERE location_id = @location_id AND business_date BETWEEN @start_date AND @end_date
            GROUP BY order_type
            ORDER BY revenue DESC
        """.format(dataset=self.db.dataset_ref)
