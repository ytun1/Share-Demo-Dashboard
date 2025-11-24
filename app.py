"""
DoughZone Analytics Dashboard - Streamlit Application
Reads from SQLite database and displays interactive analytics.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from database import DatabaseManager, DB_PATH
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="DoughZone Analytics",
    page_icon="🍕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 4px solid #ff6b35;
    }
    .metric-value {
        font-size: 28px;
        font-weight: bold;
        color: #262730;
    }
    .metric-label {
        font-size: 12px;
        color: #808080;
        margin-bottom: 10px;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_db():
    """Get database connection (cached for entire session)."""
    db = DatabaseManager()
    db.connect()
    db.create_schema()
    return db


def format_currency(value):
    """Format value as currency."""
    return f"${value:,.2f}" if value else "$0.00"


def format_number(value):
    """Format value as number."""
    return f"{value:,.0f}" if value else "0"


def main():
    # Header
    st.title("🍕 DoughZone Analytics Dashboard")
    st.markdown("Real-time restaurant analytics and insights")

    # Database connection
    db = get_db()

    # Sidebar - Location and Date Selection
    st.sidebar.header("📊 Dashboard Controls")

    # Get available locations
    try:
        locations = db.get_locations()
        if not locations:
            st.warning("No data found in database. Please run `python import_data.py` to import data.")
            return
    except Exception as e:
        st.error(f"Error loading locations: {e}")
        return

    # Location selector
    selected_location = st.sidebar.selectbox("Select Location", locations)

    # Get available dates for selected location
    try:
        available_dates = db.get_available_dates(selected_location)
        if not available_dates:
            st.warning(f"No data available for location {selected_location}")
            return
    except Exception as e:
        st.error(f"Error loading dates: {e}")
        return

    # Date range selector
    st.sidebar.subheader("Date Range")
    col1, col2 = st.sidebar.columns(2)

    with col1:
        start_date = st.selectbox(
            "Start Date",
            available_dates,
            index=min(len(available_dates) - 1, 29),  # Default to 30 days ago if available
            key="start_date"
        )

    with col2:
        end_date = st.selectbox(
            "End Date",
            available_dates,
            index=0,  # Default to most recent
            key="end_date"
        )

    # Load data
    try:
        sales_data = db.get_sales_summary(selected_location, start_date, end_date)
        menu_data = db.get_menu_performance(selected_location, start_date, end_date)
        inventory_data = db.get_inventory_status(selected_location, end_date)
        reviews_data = db.get_reviews(selected_location, start_date, end_date)
    except Exception as e:
        st.error(f"Error loading data: {e}")
        logger.error(f"Data load error: {e}", exc_info=True)
        return

    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview", "💰 Sales Analytics", "🍔 Menu Performance", "📦 Inventory"])

    # TAB 1: OVERVIEW
    with tab1:
        st.subheader("Summary Metrics")

        if not sales_data.empty:
            col1, col2, col3, col4 = st.columns(4)

            total_revenue = sales_data['revenue'].sum()
            total_orders = sales_data['orders'].sum()
            avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
            avg_tip = sales_data['tips'].sum() / total_orders if total_orders > 0 else 0

            with col1:
                st.metric(
                    "Total Revenue",
                    format_currency(total_revenue),
                    delta=f"{((sales_data['revenue'].iloc[-7:].sum() / sales_data['revenue'].iloc[-14:-7].sum() - 1) * 100):.1f}% vs prev week" if len(sales_data) >= 14 else None
                )

            with col2:
                st.metric(
                    "Total Orders",
                    format_number(total_orders),
                    delta=f"{((sales_data['orders'].iloc[-7:].sum() / sales_data['orders'].iloc[-14:-7].sum() - 1) * 100):.1f}% vs prev week" if len(sales_data) >= 14 else None
                )

            with col3:
                st.metric("Avg Order Value", format_currency(avg_order_value))

            with col4:
                st.metric("Avg Tip", format_currency(avg_tip))

            # Revenue trend chart
            st.subheader("Revenue Trend")
            fig_revenue = px.line(
                sales_data,
                x='date',
                y='revenue',
                markers=True,
                title="Daily Revenue",
                labels={'revenue': 'Revenue ($)', 'date': 'Date'}
            )
            fig_revenue.update_layout(hovermode='x unified', height=400)
            st.plotly_chart(fig_revenue, use_container_width=True)

            # Order type distribution
            col1, col2 = st.columns(2)

            with col1:
                order_type_data = {
                    'Type': ['Delivery', 'Dine-In', 'Takeout'],
                    'Orders': [
                        sales_data['delivery_orders'].sum(),
                        sales_data['dine_in_orders'].sum(),
                        sales_data['takeout_orders'].sum()
                    ]
                }
                fig_orders = px.pie(
                    order_type_data,
                    values='Orders',
                    names='Type',
                    title="Order Type Distribution"
                )
                st.plotly_chart(fig_orders, use_container_width=True)

            with col2:
                st.subheader("Peak Hours")
                # Group orders by hour (requires hour data in database)
                st.info("Hour-level analysis requires additional data processing")

    # TAB 2: SALES ANALYTICS
    with tab2:
        st.subheader("Sales Trends")

        if not sales_data.empty:
            # Revenue vs Orders comparison
            fig_comparison = go.Figure()
            fig_comparison.add_trace(go.Bar(
                x=sales_data['date'],
                y=sales_data['revenue'],
                name='Revenue ($)',
                marker_color='#ff6b35',
                yaxis='y'
            ))
            fig_comparison.add_trace(go.Scatter(
                x=sales_data['date'],
                y=sales_data['orders'],
                name='Orders',
                marker_color='#004e89',
                yaxis='y2',
                mode='lines+markers'
            ))
            fig_comparison.update_layout(
                title="Revenue vs Orders",
                xaxis=dict(title='Date'),
                yaxis=dict(title='Revenue ($)', titlefont=dict(color='#ff6b35'), tickfont=dict(color='#ff6b35')),
                yaxis2=dict(title='Orders', titlefont=dict(color='#004e89'), tickfont=dict(color='#004e89'), overlaying='y', side='right'),
                hovermode='x unified',
                height=400
            )
            st.plotly_chart(fig_comparison, use_container_width=True)

            # Average order value trend
            fig_aov = px.line(
                sales_data,
                x='date',
                y='avg_order_value',
                markers=True,
                title="Average Order Value Trend",
                labels={'avg_order_value': 'AOV ($)', 'date': 'Date'}
            )
            fig_aov.update_layout(hovermode='x unified', height=400)
            st.plotly_chart(fig_aov, use_container_width=True)

            # Tips and Discounts
            col1, col2 = st.columns(2)

            with col1:
                fig_tips = px.bar(
                    sales_data,
                    x='date',
                    y='tips',
                    title="Daily Tips",
                    labels={'tips': 'Tips ($)', 'date': 'Date'}
                )
                st.plotly_chart(fig_tips, use_container_width=True)

            with col2:
                fig_discounts = px.bar(
                    sales_data,
                    x='date',
                    y='discounts',
                    title="Daily Discounts",
                    labels={'discounts': 'Discounts ($)', 'date': 'Date'}
                )
                st.plotly_chart(fig_discounts, use_container_width=True)

    # TAB 3: MENU PERFORMANCE
    with tab3:
        st.subheader("Top Performing Items")

        if not menu_data.empty:
            col1, col2 = st.columns([2, 1])

            with col1:
                # Revenue by menu item
                menu_sorted = menu_data.sort_values('revenue', ascending=True).tail(15)
                fig_menu = px.barh(
                    menu_sorted,
                    x='revenue',
                    y='item',
                    title="Top 15 Items by Revenue",
                    labels={'revenue': 'Revenue ($)', 'item': 'Item'}
                )
                st.plotly_chart(fig_menu, use_container_width=True)

            with col1:
                # Order count by item
                menu_by_orders = menu_data.sort_values('order_count', ascending=True).tail(15)
                fig_orders = px.barh(
                    menu_by_orders,
                    x='order_count',
                    y='item',
                    title="Top 15 Items by Order Count",
                    labels={'order_count': 'Orders', 'item': 'Item'}
                )
                st.plotly_chart(fig_orders, use_container_width=True)

            # Menu items table
            st.subheader("All Menu Items")
            display_menu = menu_data.copy()
            display_menu['revenue'] = display_menu['revenue'].apply(format_currency)
            display_menu['avg_price'] = display_menu['avg_price'].apply(format_currency)
            st.dataframe(
                display_menu.sort_values('order_count', ascending=False),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No menu data available for selected date range")

    # TAB 4: INVENTORY
    with tab4:
        st.subheader(f"Inventory Status as of {end_date}")

        if not inventory_data.empty:
            # Status summary
            col1, col2, col3 = st.columns(3)

            good_count = len(inventory_data[inventory_data['status'] == 'good'])
            low_count = len(inventory_data[inventory_data['status'] == 'low'])
            critical_count = len(inventory_data[inventory_data['status'] == 'critical'])

            with col1:
                st.metric("✅ Good", good_count)

            with col2:
                st.metric("⚠️ Low", low_count)

            with col3:
                st.metric("🚨 Critical", critical_count)

            # Inventory table
            st.subheader("Inventory Items")
            display_inventory = inventory_data.copy()
            display_inventory['unit_cost'] = display_inventory['unit_cost'].apply(format_currency)

            # Color code by status
            st.dataframe(
                display_inventory.sort_values('status', ascending=False),
                use_container_width=True,
                hide_index=True
            )

            # Items needing attention
            if critical_count > 0 or low_count > 0:
                st.warning(f"⚠️ {critical_count + low_count} items need attention!")
                needs_attention = inventory_data[inventory_data['status'].isin(['critical', 'low'])]
                st.dataframe(needs_attention[['item', 'stock', 'reorder_level', 'status']], use_container_width=True, hide_index=True)
        else:
            st.info("No inventory data available for selected date")

    # Footer
    st.divider()
    st.markdown("""
        <div style='text-align: center; color: gray; font-size: 12px;'>
            Data Source: Local SQLite Database | Last Updated: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """
        </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
