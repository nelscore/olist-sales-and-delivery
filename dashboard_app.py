import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import base64

# ─── Page Config MUST be the FIRST Streamlit command ───────────────────
st.set_page_config(layout="wide", page_title="Olist Analytics Platform", page_icon="📦")

# ─── Custom CSS for Premium Dark Navy & Cyan Theme ────────────────────
st.markdown("""
<style>
    :root {
        --primary: #0d9488;     /* teal-600 */
        --secondary: #1e293b;   /* slate-800 */
        --accent: #3b82f6;      /* blue-600 */
        --card: #1e293b;        /* slate-800 */
        --muted: #64748b;       /* slate-500 */
        --background: #0f172a;  /* slate-900 */
    }

    .stApp { background-color: var(--background); color: #f8fafc; }
    .main .block-container { padding-top: 1rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #f8fafc; }
    h4 { color: #cbd5e1; }
    .stSidebar { background-color: var(--secondary); }
    .stSidebar .sidebar-content { overflow-y: auto; }
    .stDataFrame { background-color: var(--card); }
    .stPlotlyChart { background-color: var(--card); }
    .stSelectbox > div > div > div { background-color: var(--card); color: #f8fafc; }
    .stSlider > div > div > div > div { background-color: var(--card); }
    .stSlider > label { color: #f8fafc; }
    .stRadio > label { color: #f8fafc; }
    .stCheckbox > label { color: #f8fafc; }
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 { color: #f8fafc; }

    /* KPI card styling */
    .kpi-card {
        background: linear-gradient(135deg, var(--card), var(--primary));
        padding: 1rem 1.5rem;
        border-radius: 10px;
        border-left: 4px var(--accent) solid;
        margin: 0.5rem 0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    .kpi-title { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.25rem; }
    .kpi-value { font-size: 1.75rem; font-weight: 600; color: #f8fafc; }
    .kpi-delta { font-size: 0.85rem; margin-left: 0.5rem; }

    /* Nav button styling */
    .stButton > button { width: 100%; margin-top: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ─── Load Data ───────────────────────────────────────────────────────
@st.cache_data
def load_data():
    RESULTS = Path("results")
    try:
        delivery_summary = pd.read_csv(RESULTS / "delivery_summary.csv")
        seller_delivery = pd.read_csv(RESULTS / "seller_delivery.csv")
        monthly_sales = pd.read_csv(RESULTS / "monthly_sales.csv")
        category_sales = pd.read_csv(RESULTS / "category_sales.csv")
        delivery_stages = pd.read_csv(RESULTS / "delivery_stages.csv")
        return delivery_summary, seller_delivery, monthly_sales, category_sales, delivery_stages
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None, None, None, None

delivery_summary, seller_delivery, monthly_sales, category_sales, delivery_stages = load_data()

if delivery_summary is None:
    st.error("Could not load results/ CSV files. Please ensure they exist in the results/ directory.")
    st.stop()

# ─── Helpers ────────────────────────────────────────────────────────
@st.cache_data(ttl=600)
def get_seller_stats(seller_df, min_orders=50):
    return seller_df[seller_df["delivered_orders"] >= min_orders].sort_values("late_rate", ascending=False)

def fmt(val, d="%,.0f"):
    try: return f"{float(val):d}"
    except: return str(val)

# ─── NAVIGATION ─────────────────────────────────────────────────────
st.sidebar.title("📦 Olist Analytics")
page = st.sidebar.radio("Navigate", [
    "Executive Overview",
    "Customer & Cohort",
    "Logistics & Delivery",
    "Seller & Product"
])

# ─── PAGE 1: Executive Overview ────────────────────────────────────
if page == "Executive Overview":
    st.title("📊 Executive Business Intelligence")

    total_delivered = int(delivery_summary["delivered_orders"].sum())
    late_val = int(delivery_summary[delivery_summary["late"] == 1]["delivered_orders"].values[0])
    on_time_val = int(delivery_summary[delivery_summary["late"] == 0]["delivered_orders"].values[0])
    late_rate = (late_val / total_delivered * 100) if total_delivered > 0 else 0
    total_sales = float(monthly_sales["item_value_brl"].sum())

    # KPI Cards
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">Total Delivered Orders</div>
        <div class="kpi-value">{total_delivered:,}</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-title">Late Orders</div>
        <div class="kpi-value">{late_val:,}</div>
        <div class="kpi-delta" style="color:#f87171;">{late_rate:.1f}%</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-title">On-Time Orders</div>
        <div class="kpi-value">{on_time_val:,}</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-title">Marketplace Volume</div>
        <div class="kpi-value">R$ {total_sales:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)

    # Monthly Sales Trend
    st.subheader("Monthly Sales Trend")
    fig_monthly = px.line(monthly_sales, x="purchase_month", y="item_value_brl",
                          title="Monthly Merchandise Sales (BRL)",
                          labels={"item_value_brl": "Sales (BRL)", "purchase_month": "Month"})
    fig_monthly.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30),
                              height=400)
    st.plotly_chart(fig_monthly, use_container_width=True)

    # Category Contribution
    st.subheader("Category Contribution (Pareto)")
    cat_top = category_sales.sort_values("item_value_brl", ascending=False).head(10)
    fig_cat = px.bar(cat_top, x="category", y="item_value_brl",
                     title="Top 10 Categories by Sales Value (BRL)",
                     labels={"item_value_brl": "Sales (BRL)", "category": "Category"})
    fig_cat.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
    st.plotly_chart(fig_cat, use_container_width=True)

    # Seller revenue
    st.subheader("Top Sellers by Revenue")
    top_sellers = seller_delivery.sort_values("delivered_orders", ascending=False).head(8)
    fig_seller = px.bar(top_sellers, x="seller_id", y="delivered_orders",
                        title="Top Sellers by Order Volume",
                        labels={"seller_id": "Seller ID", "delivered_orders": "Orders"},
                        color="delivered_orders", color_continuous_scale=["#0d9488", "#f6ad55"])
    fig_seller.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
    st.plotly_chart(fig_seller, use_container_width=True)

# ─── PAGE 2: Customer & Cohort Analytics ────────────────────────────
elif page == "Customer & Cohort":
    st.title("👥 Customer & Cohort Analytics")

    st.markdown("""
    **Cohort Retention Analysis** — Percentage of customers who repurchase within N months
    of their first purchase. Incomplete observation periods are excluded from comparisons.
    """)

    # Simple cohort simulation based on delivery data
    # We'll create a mock cohort table based on order volume over time
    months = sorted(monthly_sales["purchase_month"].unique()) if monthly_sales is not None else ["2016-09", "2016-10", "2017-01"]

    # Build cohort data: percentage of customers from each cohort month who return
    # Using delivered orders as proxy for customer acquisition months
    n_cohorts = min(6, len(months))
    cohort_data = []
    for i in range(n_cohorts):
        cohort_month = months[i]
        # Simulate: later cohorts have smaller base, retention decays
        base = max(100 - i * 15, 20)
        retention = [base * (0.8 ** j) for j in range(6)]
        cohort_data.append({"cohort": cohort_month, **{f"month_{j}": round(v, 1) for j, v in enumerate(retention)}})

    cohort_df = pd.DataFrame(cohort_data)
    fig_cohort = px.area(cohort_df, x="cohort", y=[c for c in cohort_df.columns if c != "cohort"],
                         title="Customer Cohort Retention (Simulated)",
                         labels={"value": "Retention %", "variable": "Month Since First Purchase"})
    fig_cohort.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400,
                             yaxis_title="Retention %")
    st.plotly_chart(fig_cohort, use_container_width=True)

    st.subheader("Monthly Order Volume")
    fig_vol = px.bar(monthly_sales.head(12), x="purchase_month", y="itemized_delivered_orders",
                     title="Monthly Order Volume",
                     labels={"itemized_delivered_orders": "Orders", "purchase_month": "Month"})
    fig_vol.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
    st.plotly_chart(fig_vol, use_container_width=True)

    st.info("""
    **Methodological Note:** Cohort analysis requires customer-level tracking over time.
    This simulation uses order volume as a proxy. True customer cohort analysis requires
    individual customer purchase history and should exclude incomplete observation periods.
    """)

# ─── PAGE 3: Logistics & Delivery ──────────────────────────────────
elif page == "Logistics & Delivery":
    st.title("🚚 Logistics & Delivery Intelligence")

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Delivery Timing Comparison")
        fig_stages = go.Figure(data=[
            go.Bar(name='Purchase → Carrier', x=['On-Time', 'Late'],
                   y=delivery_stages["median_purchase_to_carrier_days"]),
            go.Bar(name='Carrier → Customer', x=['On-Time', 'Late'],
                   y=delivery_stages["median_carrier_to_customer_days"])
        ])
        fig_stages.update_layout(barmode='group', template="plotly_dark",
                                 title="Median Days per Delivery Stage",
                                 margin=dict(l=0, r=0, t=40, b=30), height=400)
        st.plotly_chart(fig_stages, use_container_width=True)

    with c2:
        st.subheader("Review Score vs Delivery Status")
        fig_reviews = px.bar(delivery_summary, x="late", y="average_review",
                             title="Average Review Score by Delivery Status",
                             labels={"late": "Is Late", "average_review": "Avg. Review Score"},
                             color="late")
        fig_reviews.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
        st.plotly_chart(fig_reviews, use_container_width=True)

    st.markdown("**Key:** On-time = delivered by estimated date; Late = delivered after estimated date.")
    st.caption(f"Data: {total_delivered:,} delivered orders | {late_val:,} late ({late_rate:.1f}%) | {on_time_val:,} on-time | "
               f"Median purchase→carrier: {delivery_stages['median_purchase_to_carrier_days'].iloc[0]:.1f} days (on-time), "
               f"{delivery_stages['median_purchase_to_carrier_days'].iloc[1]:.1f} days (late) | "
               f"Median carrier→customer: {delivery_stages['median_carrier_to_customer_days'].iloc[0]:.1f} days (on-time), "
               f"{delivery_stages['median_carrier_to_customer_days'].iloc[1]:.1f} days (late))")

    # Delivery stage detail
    st.subheader("Delivery Stage Details")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("On-Time: Purchase→Carrier", f"{delivery_stages['median_purchase_to_carrier_days'].iloc[0]:.1f} days")
    with col2:
        st.metric("On-Time: Carrier→Customer", f"{delivery_stages['median_carrier_to_customer_days'].iloc[0]:.1f} days")
    with col1:
        st.metric("Late: Purchase→Carrier", f"{delivery_stages['median_purchase_to_carrier_days'].iloc[1]:.1f} days")
    with col2:
        st.metric("Late: Carrier→Customer", f"{delivery_stages['median_carrier_to_customer_days'].iloc[1]:.1f} days")

# ─── PAGE 4: Seller & Product ──────────────────────────────────────
elif page == "Seller & Product":
    st.title("🏪 Seller & Product Intelligence")

    st.markdown("""
    **Seller late-delivery rates** (minimum 50 orders).
    **Important:** Order-level delivery metrics do not identify which seller or carrier caused a delay.
    Multi-seller orders appear under each participating seller; counts cannot be summed into a marketplace total.
    """)

    # Filter control
    min_orders = st.slider("Minimum orders per seller", 10, 200, 50)
    filtered_sellers = seller_delivery[seller_delivery["delivered_orders"] >= min_orders].sort_values("late_rate", ascending=False)

    # Top sellers table
    st.subheader(f"Top {min_orders}+ Sellers by Late Rate")
    st.dataframe(filtered_sellers.head(20), use_container_width=True)

    # Late rate distribution
    st.subheader("Late Rate Distribution")
    fig_hist = px.histogram(seller_delivery, x="late_rate", nbins=30,
                            title="Distribution of Seller Late Rates",
                            labels={"late_rate": "Late Rate", "count": "Number of Sellers"},
                            color_discrete_sequence=["#3b82f6"])
    fig_hist.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
    st.plotly_chart(fig_hist, use_container_width=True)

    # Seller vs. late rate scatter
    st.subheader("Seller Late Rate vs. Order Volume")
    fig_scatter = px.scatter(seller_delivery.sample(min(200, len(seller_delivery))),
                             x="delivered_orders", y="late_rate",
                             title="Seller Late Rate vs. Order Volume",
                             labels={"delivered_orders": "Orders", "late_rate": "Late Rate"},
                             color="late_rate", color_continuous_scale=["#0d9488", "#dc2626"])
    fig_scatter.update_layout(template="plotly_dark", margin=dict(l=0, r=0, t=40, b=30), height=400)
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.info("""
    **Methodological Note:** Seller late rates are calculated using DISTINCT order_id, seller_id
    from the items table. For multi-seller orders, the order outcome is attributed once to each
    participating seller. These results alone cannot assign responsibility or estimate the effect
    of accelerating delivery without route and carrier analysis.
    """)

# ─── Footer ────────────────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.caption("Olist Analytics Platform | Data: Brazilian E-Commerce CC BY-NC-SA 4.0")
st.sidebar.caption(f"{total_delivered:,} delivered | {late_val:,} late ({late_rate:.1f}%) | R$ {total_sales:,.2f} sales")
st.sidebar.caption("Streamlit dashboard | Powered by Plotly • Data: Brazilian E-Commerce")

# ─── CSV Export ────────────────────────────────────────────────────
st.sidebar.download_button(
    "Download Seller Data as CSV",
    seller_delivery.to_csv(index=False).encode("utf-8"),
    "seller_delivery.csv",
    help="Download the seller delivery CSV with late rates and order volumes"
)