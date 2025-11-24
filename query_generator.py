"""
Natural Language to SQL Query Generator for DoughZone Analytics.
Converts user questions into SQL queries based on database schema.
"""

import re
from typing import Optional, Tuple
import pandas as pd
from datetime import datetime

class QueryGenerator:
    """Converts natural language questions into SQL queries."""

    def __init__(self, db):
        self.db = db
        self.keywords = {
            'revenue': ['revenue', 'sales', 'money', 'earned', 'income'],
            'orders': ['orders', 'number of orders', 'how many', 'total orders'],
            'items': ['items', 'menu items', 'products', 'dishes'],
            'tips': ['tips', 'gratuity', 'tipping'],
            'discounts': ['discounts', 'promotions', 'deals'],
            'tax': ['tax', 'taxes'],
            'inventory': ['inventory', 'stock', 'supplies'],
            'reviews': ['reviews', 'ratings', 'feedback', 'customer satisfaction'],
            'time_entries': ['staff', 'employees', 'hours', 'time entries'],
        }

    def generate_query(self, question: str, location_id: str, start_date: str, end_date: str) -> Optional[Tuple[str, str]]:
        """
        Generate SQL query from natural language question.
        Returns: (query, description) or (None, error_message)
        """
        question_lower = question.lower().strip()

        # Check for trend/daily/weekly/monthly/graph queries FIRST (highest priority)
        if any(word in question_lower for word in ['daily', 'by day', 'weekly', 'by week', 'w/w', 'monthly', 'by month', 'trend', 'over time', 'graph', 'chart']):
            # Determine time period
            is_weekly = any(word in question_lower for word in ['weekly', 'by week', 'w/w'])
            is_monthly = any(word in question_lower for word in ['monthly', 'by month'])

            # Check if it's a specific metric trend
            if any(word in question_lower for word in ['tax']):
                if is_weekly:
                    return self._weekly_metric_trend_query(location_id, start_date, end_date, 'tax_amount', 'Tax Amount', question_lower)
                elif is_monthly:
                    return self._monthly_metric_trend_query(location_id, start_date, end_date, 'tax_amount', 'Tax Amount', question_lower)
                else:
                    return self._metric_trend_query(location_id, start_date, end_date, 'tax_amount', 'Tax Amount', question_lower)
            elif any(word in question_lower for word in ['tip', 'tips']):
                if is_weekly:
                    return self._weekly_metric_trend_query(location_id, start_date, end_date, 'tip_amount', 'Tips', question_lower)
                elif is_monthly:
                    return self._monthly_metric_trend_query(location_id, start_date, end_date, 'tip_amount', 'Tips', question_lower)
                else:
                    return self._metric_trend_query(location_id, start_date, end_date, 'tip_amount', 'Tips', question_lower)
            elif any(word in question_lower for word in ['discount']):
                if is_weekly:
                    return self._weekly_metric_trend_query(location_id, start_date, end_date, 'discount_amount', 'Discounts', question_lower)
                elif is_monthly:
                    return self._monthly_metric_trend_query(location_id, start_date, end_date, 'discount_amount', 'Discounts', question_lower)
                else:
                    return self._metric_trend_query(location_id, start_date, end_date, 'discount_amount', 'Discounts', question_lower)
            else:
                # Default trend query (supports weekly/monthly)
                if is_weekly:
                    return self._weekly_trend_query(location_id, start_date, end_date, question_lower)
                elif is_monthly:
                    return self._monthly_trend_query(location_id, start_date, end_date, question_lower)
                else:
                    return self._trend_query(location_id, start_date, end_date, question_lower)

        # Check for specific metric queries (tax, tips, discounts total)
        if any(word in question_lower for word in ['tax total', 'total tax', 'tax amount']):
            return self._specific_metric_query(location_id, start_date, end_date, 'tax_amount', 'Tax Amount Total')

        if any(word in question_lower for word in ['tips total', 'total tips', 'total tip']):
            return self._specific_metric_query(location_id, start_date, end_date, 'tip_amount', 'Tips Total')

        if any(word in question_lower for word in ['discount total', 'total discount', 'discounts total']):
            return self._specific_metric_query(location_id, start_date, end_date, 'discount_amount', 'Discounts Total')

        # Detect query type
        if any(word in question_lower for word in ['top', 'best', 'popular']):
            if any(word in question_lower for word in ['items', 'menu', 'products', 'dishes']):
                return self._top_items_query(location_id, start_date, end_date, question_lower)

        if any(word in question_lower for word in ['revenue', 'sales', 'earn']):
            return self._specific_metric_query(location_id, start_date, end_date, 'total_amount', 'Revenue Total')

        if any(word in question_lower for word in ['compare', 'vs', 'versus']):
            return self._comparison_query(location_id, start_date, end_date, question_lower)

        if any(word in question_lower for word in ['inventory', 'stock', 'low', 'reorder']):
            return self._inventory_query(location_id, end_date, question_lower)

        if any(word in question_lower for word in ['orders', 'how many']) and 'average' not in question_lower:
            return self._orders_query(location_id, start_date, end_date, question_lower)

        if any(word in question_lower for word in ['average', 'avg', 'mean']):
            return self._average_query(location_id, start_date, end_date, question_lower)

        return None, "❌ Could not understand question. Try asking about: revenue, orders, top items, trends, inventory, or specific metrics like tax/tips."

    def _top_items_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for top performing items."""
        limit = 10
        if 'top 5' in question or '5 items' in question:
            limit = 5
        elif 'top 15' in question or '15 items' in question:
            limit = 15
        elif 'top 20' in question or '20 items' in question:
            limit = 20

        if 'revenue' in question:
            metric = 'revenue'
            order = 'SUM(oi.total_price) as revenue'
        else:
            metric = 'order_count'
            order = 'COUNT(*) as order_count'

        query = f"""
            SELECT
                oi.item_name as item,
                oi.category,
                {order},
                AVG(oi.unit_price) as avg_price
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.location_id = ? AND o.business_date BETWEEN ? AND ?
            GROUP BY oi.item_name, oi.category
            ORDER BY {metric} DESC
            LIMIT {limit}
        """
        return query, f"📊 Top {limit} items by {metric}"

    def _revenue_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for revenue analysis."""
        query = """
            SELECT
                business_date as date,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value,
                SUM(tip_amount) as tips,
                SUM(discount_amount) as discounts,
                SUM(tax_amount) as tax
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY business_date
            ORDER BY business_date DESC
        """
        return query, "💰 Daily Revenue Summary"

    def _comparison_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query comparing order types."""
        query = """
            SELECT
                order_type,
                COUNT(*) as order_count,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value,
                SUM(tip_amount) as total_tips
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY order_type
            ORDER BY revenue DESC
        """
        return query, "📈 Order Type Comparison"

    def _trend_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for trend analysis."""
        query = """
            SELECT
                business_date as date,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY business_date
            ORDER BY business_date
        """
        return query, "📉 Revenue Trend Over Time"

    def _inventory_query(self, location_id: str, snapshot_date: str, question: str) -> Tuple[str, str]:
        """Generate query for inventory status."""
        query = """
            SELECT
                item_name,
                category,
                current_stock as stock,
                reorder_level,
                CASE
                    WHEN current_stock <= 0 THEN 'critical'
                    WHEN current_stock < reorder_level THEN 'low'
                    ELSE 'good'
                END as status
            FROM inventory
            WHERE location_id = ? AND snapshot_date = ?
            ORDER BY status DESC, item_name
        """
        return query, "📦 Inventory Status"

    def _orders_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for order analysis."""
        query = """
            SELECT
                business_date as date,
                COUNT(*) as total_orders,
                SUM(CASE WHEN order_type = 'DELIVERY' THEN 1 ELSE 0 END) as delivery_orders,
                SUM(CASE WHEN order_type = 'DINE_IN' THEN 1 ELSE 0 END) as dine_in_orders,
                SUM(CASE WHEN order_type = 'TAKEOUT' THEN 1 ELSE 0 END) as takeout_orders
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY business_date
            ORDER BY business_date DESC
        """
        return query, "📊 Order Count Breakdown"

    def _average_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for average metrics."""
        query = """
            SELECT
                'Average Order Value' as metric,
                AVG(total_amount) as value
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?

            UNION ALL

            SELECT
                'Average Tip' as metric,
                AVG(tip_amount) as value
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
        """
        params = [location_id, start_date, end_date, location_id, start_date, end_date]
        return query, "📊 Average Metrics"

    def _specific_metric_query(self, location_id: str, start_date: str, end_date: str, metric_field: str, metric_label: str) -> Tuple[str, str]:
        """Generate query for a specific metric total (tax, tips, discounts, revenue)."""
        query = f"""
            SELECT
                '{metric_label}' as metric,
                SUM({metric_field}) as total
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
        """
        return query, f"💵 {metric_label} from {start_date} to {end_date}"

    def _metric_trend_query(self, location_id: str, start_date: str, end_date: str, metric_field: str, metric_label: str, question: str) -> Tuple[str, str]:
        """Generate query for a specific metric trend over time (daily breakdown)."""
        query = f"""
            SELECT
                business_date as date,
                SUM({metric_field}) as {metric_label.lower().replace(' ', '_')}
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY business_date
            ORDER BY business_date
        """
        return query, f"📊 {metric_label} by Day"

    def _weekly_metric_trend_query(self, location_id: str, start_date: str, end_date: str, metric_field: str, metric_label: str, question: str) -> Tuple[str, str]:
        """Generate query for a specific metric trend over time (weekly breakdown)."""
        query = f"""
            SELECT
                strftime('%Y-W%W', substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) || '-' || substr(business_date, 7, 2)) as week,
                SUM({metric_field}) as {metric_label.lower().replace(' ', '_')}
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY strftime('%Y-W%W', substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) || '-' || substr(business_date, 7, 2))
            ORDER BY week
        """
        return query, f"📊 {metric_label} by Week"

    def _monthly_metric_trend_query(self, location_id: str, start_date: str, end_date: str, metric_field: str, metric_label: str, question: str) -> Tuple[str, str]:
        """Generate query for a specific metric trend over time (monthly breakdown)."""
        query = f"""
            SELECT
                substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) as month,
                SUM({metric_field}) as {metric_label.lower().replace(' ', '_')}
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2)
            ORDER BY month
        """
        return query, f"📊 {metric_label} by Month"

    def _weekly_trend_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for trend analysis (weekly breakdown)."""
        query = """
            SELECT
                strftime('%Y-W%W', substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) || '-' || substr(business_date, 7, 2)) as week,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY strftime('%Y-W%W', substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) || '-' || substr(business_date, 7, 2))
            ORDER BY week
        """
        return query, "📊 Weekly Revenue Trend"

    def _monthly_trend_query(self, location_id: str, start_date: str, end_date: str, question: str) -> Tuple[str, str]:
        """Generate query for trend analysis (monthly breakdown)."""
        query = """
            SELECT
                substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2) as month,
                COUNT(*) as orders,
                SUM(total_amount) as revenue,
                AVG(total_amount) as avg_order_value
            FROM orders
            WHERE location_id = ? AND business_date BETWEEN ? AND ?
            GROUP BY substr(business_date, 1, 4) || '-' || substr(business_date, 5, 2)
            ORDER BY month
        """
        return query, "📊 Monthly Revenue Trend"
