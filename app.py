"""
DoughZone Analytics Dashboard - Streamlit Application
Reads from BigQuery and displays interactive analytics.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from bisect import bisect_left, bisect_right
import plotly.express as px
import plotly.graph_objects as go
from google.cloud import bigquery
from database.bigquery import BigQueryManager, get_bq_manager
from automation.gcs_import_worker import GCSImportWorker, load_credentials_from_env
from openrouter_sql import (
    DEFAULT_MODEL_ID,
    OpenRouterError,
    RECOMMENDED_MODELS,
    generate_sql_via_openrouter,
)
import logging
import os
import time


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="DoughZone Analytics",
    page_icon="🥟",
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
    /* Sidebar enlargement */
    [data-testid="stSidebarNav"] {
        font-size: 1.2em;
    }
    [data-testid="stSidebarContent"] {
        font-size: 1.2em;
    }
    .stRadio > label > div {
        font-size: 1.2em !important;
    }
    .stSelectbox > div > div > div {
        font-size: 1.2em !important;
    }
    .stSubheader {
        font-size: 1.2em !important;
    }
    /* Remove radio button bullet points */
    .stRadio > div > label > span:first-child {
        display: none !important;
        width: 0 !important;
    }
    /* Hide all SVG elements in radio buttons */
    div[role="radiogroup"] svg,
    .stRadio svg {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
    }
    /* Remove spacing left by hidden radio indicators */
    .stRadio > div > label {
        padding-left: 0 !important;
        gap: 0.75rem !important;
        margin-left: 0 !important;
    }
    /* Target the div that contains the radio circle - first div child only */
    .stRadio > div > label > div:first-of-type {
        display: none !important;
        width: 0 !important;
        margin: 0 !important;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_db():
    """Get database connection (cached for entire session)."""
    try:
        db = get_bq_manager()
        # db.create_schema() # Schema should be managed by admin/automation to avoid permission issues for viewers
        return db
    except Exception as e:
        st.error(f"Failed to connect to BigQuery: {e}")
        return None


def format_currency(value):
    """Format value as currency."""
    return f"${value:,.2f}" if value else "$0.00"


def format_number(value):
    """Format value as number."""
    return f"{value:,.0f}" if value else "0"


def format_date_display(date_str):
    """Convert YYYYMMDD to MM/DD/YYYY format."""
    if not date_str or len(date_str) != 8:
        return date_str
    try:
        return f"{date_str[4:6]}/{date_str[6:8]}/{date_str[0:4]}"
    except:
        return date_str


def _parse_yyyymmdd(date_str: str):
    try:
        return datetime.strptime(date_str, "%Y%m%d").date()
    except Exception:
        return None


def _snap_date_floor(chosen_date, available_sorted):
    """Snap to the nearest available date <= chosen_date."""
    if not available_sorted:
        return chosen_date
    idx = bisect_right(available_sorted, chosen_date) - 1
    return available_sorted[max(idx, 0)]


def _snap_date_ceil(chosen_date, available_sorted):
    """Snap to the nearest available date >= chosen_date."""
    if not available_sorted:
        return chosen_date
    idx = bisect_left(available_sorted, chosen_date)
    return available_sorted[min(idx, len(available_sorted) - 1)]


def _coerce_date_series(series: pd.Series) -> pd.Series:
    """Best-effort parse for common date encodings (YYYYMMDD strings, ISO strings)."""
    as_str = series.astype(str)
    parsed = pd.to_datetime(as_str, format="%Y%m%d", errors="coerce")
    fallback = pd.to_datetime(as_str, errors="coerce")
    return parsed.fillna(fallback)


def _format_plotly_date_xaxis(fig):
    """Make dense date axes readable."""
    try:
        fig.update_xaxes(tickformat="%m/%d", tickangle=-45)
    except Exception:
        pass


def _display_query_visualization(df: pd.DataFrame, description: str):
    """Create visualizations for query results."""
    if df.empty:
        return

    df_plot = df.copy()
    if "date" in df_plot.columns:
        df_plot["date"] = _coerce_date_series(df_plot["date"])
        df_plot = df_plot.dropna(subset=["date"]).sort_values("date")

    numeric_cols = df_plot.select_dtypes(include=["number"]).columns.tolist()
    string_cols = df_plot.select_dtypes(include=["object"]).columns.tolist()

    # Timeline/Trend charts
    if "date" in df_plot.columns and len(numeric_cols) > 0:
        col1, col2 = st.columns(2) if len(numeric_cols) > 1 else (st.columns(1)[0], None)

        with col1:
            metric = numeric_cols[0]
            fig = px.line(
                df_plot,
                x="date",
                y=metric,
                markers=True,
                title=f"{metric.title()} Over Time"
            )
            fig.update_layout(height=300, hovermode='x unified')
            _format_plotly_date_xaxis(fig)
            st.plotly_chart(fig, use_container_width=True)

        if col2 and len(numeric_cols) > 1:
            with col2:
                metric = numeric_cols[1]
                fig = px.bar(
                    df_plot,
                    x="date",
                    y=metric,
                    title=f"{metric.title()} Over Time"
                )
                fig.update_layout(height=300)
                _format_plotly_date_xaxis(fig)
                st.plotly_chart(fig, use_container_width=True)

    # Category comparisons
    elif string_cols and numeric_cols:
        for metric in numeric_cols[:2]:
            fig = px.bar(
                df_plot.sort_values(metric, ascending=False),
                y=string_cols[0],
                x=metric,
                orientation='h',
                title=f"{string_cols[0].title()} by {metric.title()}"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)


def main():
    # Header
    st.title("🥟 DoughZone Analytics Dashboard")
    st.markdown("Real-time restaurant analytics and insights")

    # Database connection
    db = get_db()

    if db is None:
        st.error("Failed to initialize the database connection. The app cannot continue.")
        return

    # Sidebar - Location and Date Selection
    st.sidebar.header("📊 Dashboard Controls")

    # Get available locations
    try:
        locations = db.get_locations()
        if not locations:
            st.warning("No locations found in the database. Data might be missing or the import worker hasn't run yet. Check GCS for data files.")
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

    # Create display labels for dates (MM/DD/YYYY format)
    # Date range selector
    st.sidebar.subheader("Date Range")
    col1, col2 = st.sidebar.columns(2)

    available_date_objs = [d for d in (_parse_yyyymmdd(s) for s in available_dates) if d is not None]
    available_date_objs_sorted = sorted(available_date_objs)
    min_available = available_date_objs_sorted[0]
    max_available = available_date_objs_sorted[-1]

    # Defaults: most recent end-date; start-date ~30th most recent if available.
    default_end = _parse_yyyymmdd(available_dates[0]) or max_available
    default_start = _parse_yyyymmdd(available_dates[min(len(available_dates) - 1, 29)]) or min_available

    with col1:
        start_date_input = st.date_input(
            "Start Date",
            value=default_start,
            min_value=min_available,
            max_value=max_available,
            key="start_date_picker",
        )

    with col2:
        end_date_input = st.date_input(
            "End Date",
            value=default_end,
            min_value=min_available,
            max_value=max_available,
            key="end_date_picker",
        )

    # Snap to the nearest dates that actually exist in the dataset.
    start_date_obj = _snap_date_floor(start_date_input, available_date_objs_sorted)
    end_date_obj = _snap_date_ceil(end_date_input, available_date_objs_sorted)

    if start_date_obj > end_date_obj:
        start_date_obj = end_date_obj

    start_date = start_date_obj.strftime("%Y%m%d")
    end_date = end_date_obj.strftime("%Y%m%d")

    if start_date_input != start_date_obj or end_date_input != end_date_obj:
        st.sidebar.caption(
            f"Adjusted to available dates: {start_date_obj.strftime('%m/%d/%Y')} → {end_date_obj.strftime('%m/%d/%Y')}"
        )

    # LLM Settings
    st.sidebar.divider()
    with st.sidebar.expander("🤖 OpenRouter (Text → SQL)", expanded=False):
        st.caption("Provide an OpenRouter API key to enable natural language → SQL queries.")

        api_key_input = st.text_input(
            "OpenRouter API Key",
            type="password",
            value=st.session_state.get("openrouter_api_key", ""),
            placeholder="sk-or-v1-…",
            help="Stored only in this Streamlit session. For deployment, set OPENROUTER_API_KEY in Streamlit secrets.",
        )

        # Optional env/secrets fallback for deployments
        openrouter_api_key = api_key_input or os.getenv("OPENROUTER_API_KEY")
        try:
            if not openrouter_api_key and hasattr(st, "secrets") and "OPENROUTER_API_KEY" in st.secrets:
                openrouter_api_key = st.secrets["OPENROUTER_API_KEY"]
        except Exception:
            pass

        if api_key_input:
            st.session_state.openrouter_api_key = api_key_input
        elif "openrouter_api_key" in st.session_state:
            del st.session_state["openrouter_api_key"]

        if openrouter_api_key:
            current_model_id = st.session_state.get("openrouter_model_id", DEFAULT_MODEL_ID)
            model_index = next(
                (i for i, m in enumerate(RECOMMENDED_MODELS) if m["id"] == current_model_id),
                0,
            )
            selected_model = st.selectbox(
                "Model",
                RECOMMENDED_MODELS,
                index=model_index,
                format_func=lambda m: m["label"],
            )
            st.session_state.openrouter_model_id = selected_model["id"]
        else:
            st.info("Enter an API key to choose a model and enable NL→SQL.")
            st.caption(f"Default model: `{DEFAULT_MODEL_ID}`")

    # Sidebar Navigation
    st.sidebar.divider()
    
    # Data Sync Section
    with st.sidebar.expander("🔄 Data Sync", expanded=False):
        st.caption("Import pending files from GCS to BigQuery")
        
        # Initialize last_sync_time if not present
        if 'last_sync_time' not in st.session_state:
            st.session_state.last_sync_time = 0
            
        current_time = time.time()
        time_since_last_sync = current_time - st.session_state.last_sync_time
        cooldown_seconds = 60
        
        if time_since_last_sync < cooldown_seconds:
            remaining = int(cooldown_seconds - time_since_last_sync)
            st.button(f"Wait {remaining}s", disabled=True, use_container_width=True, key="sync_btn_disabled")
        else:
	            if st.button("Sync Now", use_container_width=True, key="sync_btn_active"):
	                st.session_state.last_sync_time = current_time
	                with st.spinner("Syncing data..."):
	                    try:
	                        creds = load_credentials_from_env()
	                        if not creds:
	                            st.error("Missing/invalid credentials")
	                        elif not creds.get("bucket_name"):
	                            st.error("Missing GCS bucket name (set `gcs.bucket_name` in Streamlit secrets).")
	                        else:
	                            worker = GCSImportWorker(
	                                creds.get("bucket_name"),
	                                creds.get("credentials_path"),
	                                credentials_info=creds.get("credentials_info"),
	                            )
	                            stats = worker.process_new_files()

	                            if stats["status"] == "success":
	                                if stats["files_found"] > 0:
	                                    st.success(stats["message"])
	                                    time.sleep(1)
	                                    st.rerun()
	                                else:
	                                    st.info("No new files found")
	                            else:
	                                st.error(f"Sync failed: {stats['message']}")
	                    except Exception as e:
	                        st.error(f"Error: {e}")

    st.sidebar.divider()
    st.sidebar.subheader("📄 Pages")

    if st.sidebar.button("🤖 Ask Data a Question", use_container_width=True, key="btn_ask"):
        st.session_state.page = "🤖 Ask Data a Question"
    if st.sidebar.button("📈 Overview", use_container_width=True, key="btn_overview"):
        st.session_state.page = "📈 Overview"
    if st.sidebar.button("💰 Sales Analytics", use_container_width=True, key="btn_sales"):
        st.session_state.page = "💰 Sales Analytics"
    if st.sidebar.button("🍔 Menu Performance", use_container_width=True, key="btn_menu"):
        st.session_state.page = "🍔 Menu Performance"
    if st.sidebar.button("📦 Inventory", use_container_width=True, key="btn_inv"):
        st.session_state.page = "📦 Inventory"

    # Initialize session state for page
    if "page" not in st.session_state:
        st.session_state.page = "🤖 Ask Data a Question"

    page = st.session_state.page

    # Load data
    try:
        sales_data = db.get_sales_summary(selected_location, start_date, end_date)
        menu_data = db.get_menu_performance(selected_location, start_date, end_date)
        inventory_data = db.get_inventory_status(selected_location, end_date)
        reviews_data = db.get_reviews(selected_location, start_date, end_date)

        if not sales_data.empty and "date" in sales_data.columns:
            sales_data = sales_data.copy()
            sales_data["date"] = _coerce_date_series(sales_data["date"])
            sales_data = sales_data.dropna(subset=["date"]).sort_values("date")
    except Exception as e:
        st.error(f"Error loading data: {e}")
        logger.error(f"Data load error: {e}", exc_info=True)
        return

    # PAGE 1: ASK DATA A QUESTION
    if page == "🤖 Ask Data a Question":
        st.subheader("🤖 Ask Data a Question")
        st.markdown("Ask a natural language question and we'll generate SQL and run it against BigQuery.")

        st.divider()

        user_question = st.text_input(
            "Ask a question about your data (e.g., 'What are the top 10 items by revenue?')",
            placeholder="e.g., 'Show me daily revenue trends', 'What's the average order value?'",
            key="user_question",
            on_change=lambda: st.session_state.update(ask_triggered=True) if st.session_state.get("user_question") else None
        )

        ask_button = st.button("🔍 Ask", use_container_width=True)

        # Check if query should be triggered (either button click or Enter key)
        ask_triggered = ask_button or st.session_state.get("ask_triggered", False)
        if ask_triggered:
            st.session_state.ask_triggered = False

        # Process natural language query
        if ask_triggered and user_question:
            with st.spinner("🔄 Generating query..."):
                try:
                    openrouter_api_key = st.session_state.get("openrouter_api_key") or os.getenv("OPENROUTER_API_KEY")
                    try:
                        if not openrouter_api_key and hasattr(st, "secrets") and "OPENROUTER_API_KEY" in st.secrets:
                            openrouter_api_key = st.secrets["OPENROUTER_API_KEY"]
                    except Exception:
                        pass

                    if not openrouter_api_key:
                        st.error("Missing OpenRouter API key. Add it in the sidebar under “OpenRouter (Text → SQL)”.")
                        return

                    model_id = st.session_state.get("openrouter_model_id", DEFAULT_MODEL_ID)

                    sql = generate_sql_via_openrouter(
                        api_key=openrouter_api_key,
                        model_id=model_id,
                        question=user_question,
                        location_id=selected_location,
                        start_date=start_date,
                        end_date=end_date,
                    )

                    params = []
                    if "@location_id" in sql:
                        params.append(bigquery.ScalarQueryParameter("location_id", "STRING", selected_location))
                    if "@start_date" in sql:
                        params.append(bigquery.ScalarQueryParameter("start_date", "STRING", start_date))
                    if "@end_date" in sql:
                        params.append(bigquery.ScalarQueryParameter("end_date", "STRING", end_date))
                    if "@snapshot_date" in sql:
                        params.append(bigquery.ScalarQueryParameter("snapshot_date", "STRING", end_date))

                    query_job = db.execute(sql, params if params else None)
                    result_df = query_job.to_dataframe()

                    st.success(f"✅ Query executed (model: `{model_id}`)")
                    st.dataframe(result_df, use_container_width=True, hide_index=True)

                    if len(result_df) > 0:
                        _display_query_visualization(result_df, "Query Results")

                    with st.expander("📝 View Generated SQL"):
                        st.code(sql, language="sql")
                except OpenRouterError as e:
                    st.error(f"❌ OpenRouter error: {e}")
                except Exception as e:
                    st.error(f"❌ Error executing query: {e}")
                    logger.error(f"Query execution error: {e}", exc_info=True)

    # PAGE 2: OVERVIEW
    elif page == "📈 Overview":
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
            _format_plotly_date_xaxis(fig_revenue)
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

    # PAGE 3: SALES ANALYTICS
    elif page == "💰 Sales Analytics":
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
                yaxis=dict(title='Revenue ($)', title_font=dict(color='#ff6b35'), tickfont=dict(color='#ff6b35')),
                yaxis2=dict(title='Orders', title_font=dict(color='#004e89'), tickfont=dict(color='#004e89'), overlaying='y', side='right'),
                hovermode='x unified',
                height=400
            )
            _format_plotly_date_xaxis(fig_comparison)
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
            _format_plotly_date_xaxis(fig_aov)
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
                _format_plotly_date_xaxis(fig_tips)
                st.plotly_chart(fig_tips, use_container_width=True)

            with col2:
                fig_discounts = px.bar(
                    sales_data,
                    x='date',
                    y='discounts',
                    title="Daily Discounts",
                    labels={'discounts': 'Discounts ($)', 'date': 'Date'}
                )
                _format_plotly_date_xaxis(fig_discounts)
                st.plotly_chart(fig_discounts, use_container_width=True)

    # PAGE 4: MENU PERFORMANCE
    elif page == "🍔 Menu Performance":
        st.subheader("Top Performing Items")

        if not menu_data.empty:
            col1, col2 = st.columns([2, 1])

            with col1:
                # Revenue by menu item
                menu_sorted = menu_data.sort_values('revenue', ascending=True).tail(15)
                fig_menu = px.bar(
                    menu_sorted,
                    y='item',
                    x='revenue',
                    orientation='h',
                    title="Top 15 Items by Revenue",
                    labels={'revenue': 'Revenue ($)', 'item': 'Item'}
                )
                st.plotly_chart(fig_menu, use_container_width=True)

            with col1:
                # Order count by item
                menu_by_orders = menu_data.sort_values('order_count', ascending=True).tail(15)
                fig_orders = px.bar(
                    menu_by_orders,
                    y='item',
                    x='order_count',
                    orientation='h',
                    title="Top 15 Items by Order Count",
                    labels={'order_count': 'Orders', 'item': 'Item'}
                )
                st.plotly_chart(fig_orders, use_container_width=True)

            # Menu items table
            st.subheader("All Menu Items")
            display_menu = menu_data.copy()
            # Sort first, then format for display
            display_menu = display_menu.sort_values('revenue', ascending=False)
            st.dataframe(
                display_menu,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "revenue": st.column_config.NumberColumn(
                        "Revenue",
                        format="$%.2f"
                    ),
                    "avg_price": st.column_config.NumberColumn(
                        "Avg Price",
                        format="$%.2f"
                    ),
                    "order_count": st.column_config.NumberColumn(
                        "Order Count",
                        format="%d"
                    )
                }
            )
        else:
            st.info("No menu data available for selected date range")

    # PAGE 5: INVENTORY
    elif page == "📦 Inventory":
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
            # Sort by stock level (low to high) to show items needing attention first
            display_inventory = display_inventory.sort_values('stock', ascending=True)

            st.dataframe(
                display_inventory,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "item": "Item",
                    "category": "Category",
                    "stock": st.column_config.NumberColumn(
                        "Stock",
                        format="%.1f"
                    ),
                    "reorder_level": st.column_config.NumberColumn(
                        "Reorder Level",
                        format="%.1f"
                    ),
                    "unit_cost": st.column_config.NumberColumn(
                        "Unit Cost",
                        format="$%.2f"
                    ),
                    "last_ordered": "Last Ordered",
                    "status": "Status"
                }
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
            Data Source: Google BigQuery | Last Updated: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """
        </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
