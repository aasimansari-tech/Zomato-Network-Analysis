"""Zomato Restaurant Network Analysis — Interactive Executive Dashboard."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import tempfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import compute_network_insights, run_sql_query
from src.preprocessing import CITY_NORMALIZATION_MAP, LOW_SIGNAL_COLUMNS
from src.run_pipeline import run_full_pipeline


PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "zomato_warehouse.db"
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "zomato_clean.csv"
COUNTRY_CSV = PROJECT_ROOT / "data" / "raw" / "country_code.csv"
SUMMARY_JSON = PROJECT_ROOT / "exports" / "reports" / "pipeline_summary.json"
SQL_DIR = PROJECT_ROOT / "sql"

ZOMATO_RED = "#E23744"
ZOMATO_SOFT = "#FFF1F2"
SLATE_900 = "#0F172A"
SLATE_600 = "#475569"
SLATE_200 = "#E2E8F0"
GOLD_ACCENT = "#D97706"
EMERALD_ACCENT = "#059669"
BLUE_ACCENT = "#0284C7"


st.set_page_config(
    page_title="Zomato Network Analysis | Operational Profiling",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

        :root {
            --bg: #FAFAFA;
            --bg-elevated: #FFFFFF;
            --surface-inset: #F5F5F7;
            --text: #0A0A0A;
            --text-secondary: #6B6B70;
            --border: #E7E7EA;
            --accent: #E23744;
            --ink: #111111;
            --ease: cubic-bezier(0.32, 0.72, 0, 1);
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
        }

        .stApp {
            background-color: var(--bg);
            background-image: radial-gradient(#E4E4E7 1px, transparent 1px);
            background-size: 20px 20px;
            color: var(--text);
        }

        [data-testid="stSidebar"] {
            background-color: rgba(255, 255, 255, 0.92);
            backdrop-filter: saturate(180%) blur(18px);
            border-right: 1px solid var(--border);
        }

        .main .block-container {
            padding-top: 1.25rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }

        /* Dual-Capsule Floating Header (HorizonX + FreeFrontend pattern) */
        .top-nav-shell {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            background: rgba(255, 255, 255, 0.85);
            backdrop-filter: saturate(180%) blur(20px);
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 0.55rem 1.15rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.03);
        }
        .nav-brand {
            display: flex;
            align-items: center;
            gap: 8px;
            font-weight: 700;
            font-size: 0.92rem;
            letter-spacing: -0.02em;
            color: var(--ink);
        }
        .nav-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--accent);
            box-shadow: 0 0 0 3px rgba(226, 55, 68, 0.16);
        }
        .nav-capsules {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
        }
        .nav-pill {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            color: var(--text-secondary);
            background: var(--surface-inset);
            border: 1px solid var(--border);
            padding: 0.28rem 0.7rem;
            border-radius: 999px;
        }
        .nav-pill-dark {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            color: #FFFFFF;
            background: var(--ink);
            padding: 0.28rem 0.75rem;
            border-radius: 999px;
        }

        /* Editorial Bento Hero */
        .hero-banner {
            background: linear-gradient(135deg, #FFFFFF 0%, #F8F8FA 60%, #FFF1F2 100%);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 1.55rem 2rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03);
        }
        .hero-badge {
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            background: #F5F5F7;
            color: #E23744;
            border: 1px solid #E7E7EA;
            padding: 0.22rem 0.75rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            margin-bottom: 0.55rem;
        }
        .hero-title {
            font-size: 2.05rem;
            font-weight: 800;
            letter-spacing: -0.035em;
            color: var(--ink);
            margin: 0.1rem 0 0.35rem 0;
            line-height: 1.12;
        }
        .hero-subtitle {
            font-size: 0.96rem;
            color: var(--text-secondary);
            margin: 0;
            max-width: 820px;
            line-height: 1.5;
        }

        /* Bento KPI Cards with Swiss Tabular Numerals & Monospace Index */
        .kpi-card {
            background: var(--bg-elevated);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.05rem 1.2rem;
            transition: transform 0.24s var(--ease), box-shadow 0.24s var(--ease), border-color 0.24s var(--ease);
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            border-color: #D1D5DB;
            box-shadow: 0 10px 24px rgba(17, 17, 17, 0.06);
        }
        .kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.25rem;
        }
        .kpi-label {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.69rem;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 600;
        }
        .kpi-index {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            color: #9CA3AF;
            background: var(--surface-inset);
            padding: 0.1rem 0.42rem;
            border-radius: 6px;
        }
        .kpi-value {
            font-size: 1.8rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            font-variant-numeric: tabular-nums;
            color: var(--ink);
            margin: 0.2rem 0 0.2rem 0;
        }
        .kpi-delta {
            font-size: 0.77rem;
            color: #16A34A;
            font-weight: 600;
        }

        .outlier-card {
            background: linear-gradient(135deg, #ECFDF5 0%, #FFFFFF 100%);
            border: 1px solid #A7F3D0;
            border-left: 4px solid #16A34A;
            border-radius: 16px;
            padding: 1.2rem 1.45rem;
            margin-bottom: 1rem;
        }

        /* Stark Minimalist Active Pill Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background-color: #FFFFFF;
            padding: 6px;
            border-radius: 999px;
            border: 1px solid var(--border);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 999px;
            padding: 7px 16px;
            font-weight: 600;
            font-size: 0.86rem;
            color: var(--text-secondary);
            transition: all 0.18s var(--ease);
        }
        .stTabs [aria-selected="true"] {
            background-color: var(--ink) !important;
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def ensure_pipeline_ready() -> None:
    if not DB_PATH.exists() or not PROCESSED_CSV.exists() or not SUMMARY_JSON.exists():
        with st.spinner("Initializing Zomato relational warehouse and analytics pipeline..."):
            run_full_pipeline(PROJECT_ROOT)


@st.cache_data(show_spinner=False)
def load_dashboard_data():
    df = pd.read_csv(PROCESSED_CSV)
    insights = compute_network_insights(DB_PATH)
    with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
        summary = json.load(f)
    return df, insights, summary


def render_kpi_card(label: str, value: str, delta: str, index: str = "01") -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-top">
                <div class="kpi-label">{label}</div>
                <div class="kpi-index">{index}</div>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-delta">● {delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _clean_custom_dataframe(
    raw_df: pd.DataFrame,
    country_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Apply the same deduplication, purging, and geo-normalization to a custom sheet."""
    raw_count = int(len(raw_df))
    df = raw_df.copy()

    if "RestaurantId" not in df.columns:
        df.insert(0, "RestaurantId", range(1, len(df) + 1))

    sort_cols = [c for c in ["Votes", "Rating"] if c in df.columns]
    if sort_cols:
        df = df.sort_values(by=sort_cols, ascending=[False] * len(sort_cols))

    df = df.drop_duplicates(subset=["RestaurantId"], keep="first").reset_index(drop=True)
    dups_removed = raw_count - int(len(df))

    purged = [c for c in LOW_SIGNAL_COLUMNS if c in df.columns]
    if purged:
        df = df.drop(columns=purged)

    if country_df is not None and "CountryCode" in df.columns and "Country_Name" not in df.columns:
        df = df.merge(country_df, on="CountryCode", how="left")
        df["Country_Name"] = df["Country_Name"].fillna("Unknown")
    elif "Country_Name" not in df.columns:
        df["Country_Name"] = "Custom Market"

    city_fixed = 0
    if "City" in df.columns:
        df["City"] = df["City"].astype(str).str.strip()
        before = df["City"].copy()
        df["City"] = df["City"].replace(CITY_NORMALIZATION_MAP)
        city_fixed = int((before != df["City"]).sum())

    for txt_col in ["Location", "Restaurants_name"]:
        if txt_col in df.columns:
            df[txt_col] = df[txt_col].astype(str).str.strip()

    audit = {
        "raw_rows": raw_count,
        "duplicates_removed": dups_removed,
        "clean_rows": int(len(df)),
        "city_names_corrected": city_fixed,
        "columns_purged": purged,
    }
    return df, audit


def main() -> None:
    inject_custom_css()
    ensure_pipeline_ready()
    df, insights, summary = load_dashboard_data()
    kpis = insights.summary_kpis
    audit = summary["cleansing_audit"]

    # Sidebar
    with st.sidebar:
        st.markdown("## 🍽️ Zomato Analytics")
        st.caption("SQL Server & Python Operational Profiling")
        st.divider()

        countries = ["All Countries"] + sorted(df["Country_Name"].unique().tolist())
        selected_country = st.selectbox("Country Market", countries, index=0)

        filtered_base = df if selected_country == "All Countries" else df[df["Country_Name"] == selected_country]
        cities = ["All Cities"] + sorted(filtered_base["City"].unique().tolist())
        selected_city = st.selectbox("City", cities, index=0)

        rating_range = st.slider("Rating Range", 0.0, 5.0, (0.0, 5.0), 0.1)
        booking_filter = st.radio("Table Booking", ["All", "Yes", "No"], horizontal=True)
        delivery_filter = st.radio("Online Delivery", ["All", "Yes", "No"], horizontal=True)

        st.divider()
        if st.button("🔄 Re-run ETL Pipeline", width="stretch"):
            st.cache_data.clear()
            run_full_pipeline(PROJECT_ROOT)
            st.rerun()

    # Apply sidebar filters for interactive explorer
    fdf = filtered_base.copy()
    if selected_city != "All Cities":
        fdf = fdf[fdf["City"] == selected_city]
    fdf = fdf[(fdf["Rating"] >= rating_range[0]) & (fdf["Rating"] <= rating_range[1])]
    if booking_filter != "All":
        fdf = fdf[fdf["Has_Table_Booking"] == booking_filter]
    if delivery_filter != "All":
        fdf = fdf[fdf["Has_Online_Delivery"] == delivery_filter]

    # Floating Frosted-Glass Top Bar + Editorial Hero Banner
    st.markdown(
        f"""
        <div class="top-nav-shell">
            <div class="nav-brand">
                <span class="nav-dot"></span>
                <span>Zomato Network Studio</span>
            </div>
            <div class="nav-capsules">
                <span class="nav-pill">{kpis['total_restaurants']:,} VENUES</span>
                <span class="nav-pill">{kpis['total_countries']} MARKETS</span>
                <span class="nav-pill">ACTIVE FILTER: {len(fdf):,}</span>
                <span class="nav-pill-dark">SQL SERVER · SQLITE</span>
            </div>
        </div>
        <div class="hero-banner">
            <div class="hero-badge">SQL SERVER & RELATIONAL ANALYTICS PIPELINE</div>
            <div class="hero-title">Zomato Restaurant Network Analysis</div>
            <p class="hero-subtitle">
                Advanced data exploration, schema cleansing, geo-normalization, and operational profiling
                across 9,500+ restaurant listings spanning 15 global markets.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top KPI Strip
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("Clean Restaurants", f"{kpis['total_restaurants']:,}", f"-{audit['duplicates_removed']} duplicates purged", "01")
    with c2:
        render_kpi_card("India Footprint", f"{kpis['india_footprint_pct']:.2f}%", f"US: {kpis['us_footprint_pct']:.2f}% (#2)", "02")
    with c3:
        render_kpi_card("Online Delivery", f"{kpis['countries_with_online_delivery']} / {kpis['total_countries']}", f"IN {kpis['india_online_delivery_pct']:.2f}% | UAE {kpis['uae_online_delivery_pct']:.2f}%", "03")
    with c4:
        render_kpi_card("Connaught Place", f"{kpis['cp_total_venues']} Venues", f"Booking: {kpis['cp_booking_avg_rating']:.1f} vs {kpis['cp_non_booking_avg_rating']:.1f}", "04")
    with c5:
        render_kpi_card("Elite Outlier", f"ID {kpis['elite_outlier_id']}", f"{kpis['elite_outlier_name']} (Kolkata)", "05")

    st.write("")

    # Main Tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "🌍 Global Footprint",
            "📍 Delhi NCR Hub",
            "⭐ Operational Profiler",
            "🗄️ SQL Studio",
            "🧹 Data Audit",
            "📂 Custom Dataset Studio",
        ]
    )

    # -------------------------------------------------------------------------
    # TAB 1: Global Footprint & Delivery Models
    # -------------------------------------------------------------------------
    with tab1:
        col_left, col_right = st.columns([1.25, 1])
        with col_left:
            gf = insights.global_footprint.copy()
            top10 = gf.head(10).sort_values("Restaurant_Count")
            fig_footprint = px.bar(
                top10,
                x="Restaurant_Count",
                y="Country_Name",
                orientation="h",
                text="Footprint_Pct",
                color="Footprint_Pct",
                color_continuous_scale=["#CBD5E1", "#FB7185", ZOMATO_RED],
                title="Global Restaurant Distribution (Top 10 Countries)",
            )
            fig_footprint.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            fig_footprint.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                coloraxis_showscale=False,
                height=440,
                xaxis_title="Active Listings",
                xaxis_range=[0, float(top10["Restaurant_Count"].max()) * 1.2],
                yaxis_title="",
                margin=dict(l=10, r=30, t=50, b=30),
            )
            st.plotly_chart(fig_footprint, width="stretch")

        with col_right:
            delivery_df = gf[gf["Online_Delivery_Count"] > 0].copy()
            fig_deliv = go.Figure(
                data=[
                    go.Bar(
                        name="Online Delivery Active",
                        x=delivery_df["Country_Name"],
                        y=delivery_df["Online_Delivery_Pct"],
                        marker_color=[ZOMATO_RED, EMERALD_ACCENT],
                        text=[f"{v:.2f}%" for v in delivery_df["Online_Delivery_Pct"]],
                        textposition="outside",
                    )
                ]
            )
            fig_deliv.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                title="Countries Supporting Online Delivery (2 of 15)",
                yaxis_title="Online Delivery Penetration (%)",
                yaxis_range=[0, 62],
                height=440,
                margin=dict(l=10, r=20, t=50, b=30),
            )
            st.plotly_chart(fig_deliv, width="stretch")

        st.subheader("Interactive 15-Country Network Map")
        iso_map = {
            "India": "IND",
            "United States": "USA",
            "United Kingdom": "GBR",
            "Brazil": "BRA",
            "South Africa": "ZAF",
            "UAE": "ARE",
            "New Zealand": "NZL",
            "Turkey": "TUR",
            "Australia": "AUS",
            "Philippines": "PHL",
            "Indonesia": "IDN",
            "Singapore": "SGP",
            "Qatar": "QAT",
            "Sri Lanka": "LKA",
            "Canada": "CAN",
        }
        map_df = gf.copy()
        map_df["ISO3"] = map_df["Country_Name"].map(iso_map)
        fig_map = px.choropleth(
            map_df,
            locations="ISO3",
            color="Online_Delivery_Pct",
            hover_name="Country_Name",
            hover_data={"Restaurant_Count": ":,", "Footprint_Pct": ":.2f", "Online_Delivery_Pct": ":.2f", "ISO3": False},
            color_continuous_scale=["#E2E8F0", "#FCA5A5", ZOMATO_RED],
            title="Global Market Footprint & Online Delivery Penetration (%)",
        )
        fig_map.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            geo=dict(showframe=False, showcoastlines=True, coastlinecolor="#CBD5E1", projection_type="natural earth"),
            height=400,
            margin=dict(l=0, r=0, t=45, b=0),
        )
        st.plotly_chart(fig_map, width="stretch")

        st.subheader("15-Country Network Breakdown")
        st.dataframe(insights.global_footprint, width="stretch", hide_index=True)

    # -------------------------------------------------------------------------
    # TAB 2: Delhi NCR Micro-Market Analysis
    # -------------------------------------------------------------------------
    with tab2:
        ncr_col1, ncr_col2 = st.columns([1.2, 1])
        with ncr_col1:
            ncr_top = insights.delhi_ncr_markets.head(10).sort_values("Active_Listings")
            fig_ncr = px.bar(
                ncr_top,
                x="Active_Listings",
                y="Location",
                orientation="h",
                color="Avg_Rating",
                color_continuous_scale=["#94A3B8", GOLD_ACCENT, ZOMATO_RED],
                text="Active_Listings",
                title="Delhi NCR Territory Concentration (Top 10 Localities)",
            )
            fig_ncr.update_traces(textposition="outside", cliponaxis=False)
            fig_ncr.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=430,
                xaxis_title="Active Restaurant Listings",
                xaxis_range=[0, float(ncr_top["Active_Listings"].max()) * 1.18],
                yaxis_title="",
                margin=dict(l=10, r=30, t=50, b=30),
            )
            st.plotly_chart(fig_ncr, width="stretch")

        with ncr_col2:
            prem = insights.connaught_place_booking_premium.copy()
            prem["Segment"] = prem["Has_Table_Booking"].map(
                {"Yes": "Table Booking (54)", "No": "No Table Booking (68)"}
            )
            fig_prem = px.bar(
                prem,
                x="Segment",
                y="Avg_Rating",
                color="Has_Table_Booking",
                color_discrete_map={"Yes": ZOMATO_RED, "No": "#94A3B8"},
                text="Avg_Rating",
                title="Connaught Place: Reservation Rating Premium (3.9 vs 3.7)",
            )
            fig_prem.update_traces(texttemplate="%{text:.1f} / 5.0", textposition="outside")
            fig_prem.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                yaxis_range=[0, 5.1],
                showlegend=False,
                height=430,
                xaxis_title="",
                yaxis_title="Average Rating",
                margin=dict(l=10, r=20, t=50, b=30),
            )
            st.plotly_chart(fig_prem, width="stretch")

        st.subheader("Connaught Place Culinary Domination")
        cuis_df = insights.connaught_place_cuisines.sort_values("Restaurant_Mentions")
        fig_cuis = px.bar(
            cuis_df,
            x="Restaurant_Mentions",
            y="Cuisine",
            orientation="h",
            color="Restaurant_Mentions",
            color_continuous_scale=["#CBD5E1", GOLD_ACCENT, ZOMATO_RED],
            text="Restaurant_Mentions",
            title="Top Culinary Offerings in Connaught Place (North Indian Dominant)",
        )
        fig_cuis.update_traces(textposition="outside", cliponaxis=False)
        fig_cuis.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            coloraxis_showscale=False,
            height=360,
            xaxis_range=[0, float(cuis_df["Restaurant_Mentions"].max()) * 1.15],
            yaxis_title="",
            margin=dict(l=10, r=30, t=50, b=30),
        )
        st.plotly_chart(fig_cuis, width="stretch")

    # -------------------------------------------------------------------------
    # TAB 3: Operational & Elite Profiler
    # -------------------------------------------------------------------------
    with tab3:
        if len(insights.elite_moderately_priced) > 0:
            top_outlier = insights.elite_moderately_priced.iloc[0]
            st.markdown(
                f"""
                <div class="outlier-card">
                    <div style="font-size:0.75rem; text-transform:uppercase; letter-spacing:0.06em; color:#047857; font-weight:700;">
                        Elite Moderately Priced Operational Outlier
                    </div>
                    <div style="font-size:1.3rem; font-weight:800; color:#0F172A; margin:0.2rem 0;">
                        {top_outlier['Restaurants_name']} (RestaurantId: {int(top_outlier['RestaurantId'])})
                    </div>
                    <div style="color:#334155; font-size:0.92rem;">
                        📍 {top_outlier['Location']}, {top_outlier['City']} &nbsp;|&nbsp;
                        ⭐ Rating: <b>{top_outlier['Rating']}/5</b> ({int(top_outlier['Votes']):,} votes) &nbsp;|&nbsp;
                        💰 Cost for Two: <b>Rs. {int(top_outlier['Average_Cost_For_Two'])}</b> &nbsp;|&nbsp;
                        🍽️ {top_outlier['Cuisines']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        sample_fdf = fdf.sample(n=min(1500, len(fdf)), random_state=42) if len(fdf) > 0 else fdf
        fig_scatter = px.scatter(
            sample_fdf,
            x="Average_Cost_For_Two",
            y="Rating",
            size="Votes",
            color="Has_Table_Booking",
            hover_name="Restaurants_name",
            hover_data=["City", "Location", "Cuisines", "Has_Online_Delivery"],
            color_discrete_map={"Yes": ZOMATO_RED, "No": BLUE_ACCENT},
            title=f"Operational Feature Matrix: Cost vs. Rating ({len(fdf):,} matching venues)",
            opacity=0.72,
        )
        fig_scatter.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=430,
        )
        st.plotly_chart(fig_scatter, width="stretch")

        st.subheader(f"Filtered Restaurant Explorer ({len(fdf):,} records)")
        st.dataframe(
            fdf.sort_values(by=["Rating", "Votes"], ascending=[False, False]).head(200),
            width="stretch",
            hide_index=True,
        )

    # -------------------------------------------------------------------------
    # TAB 4: SQL Studio & Windowing
    # -------------------------------------------------------------------------
    with tab4:
        st.subheader("Interactive SQL Warehouse Query Runner")
        preset_queries = {
            "Elite Moderately Priced Venues (Spec Query)": """SELECT RestaurantId, Restaurants_name, City, Location, Average_Cost_For_Two, Rating, Votes
FROM Zomato_Dataset
WHERE Average_Cost_For_Two < 1000
  AND Rating > 4
  AND Votes > 4
  AND Has_Table_Booking = 'Yes'
  AND Has_Online_Delivery = 'Yes';""",
            "Rolling Count Window Function (Connaught Place)": """SELECT
    RestaurantId,
    Restaurants_name,
    Location,
    Rating,
    COUNT(RestaurantId) OVER (
        PARTITION BY Location
        ORDER BY RestaurantId
    ) AS Rolling_Count
FROM Zomato_Dataset
WHERE Location = 'Connaught Place'
ORDER BY RestaurantId
LIMIT 25;""",
            "Global Footprint & Online Delivery %": """SELECT
    Country_Name,
    COUNT(RestaurantId) AS Restaurant_Count,
    ROUND(COUNT(RestaurantId) * 100.0 / SUM(COUNT(RestaurantId)) OVER (), 2) AS Footprint_Pct,
    ROUND(SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(RestaurantId), 2) AS Online_Delivery_Pct
FROM Zomato_Dataset
GROUP BY Country_Name
ORDER BY Restaurant_Count DESC;""",
        }
        chosen_preset = st.selectbox("Load Specification Query", list(preset_queries.keys()))
        sql_input = st.text_area("SQL Query (SQLite Warehouse)", value=preset_queries[chosen_preset], height=170)

        if st.button("▶ Execute Query", type="primary"):
            try:
                q_res = run_sql_query(DB_PATH, sql_input)
                st.success(f"Returned {len(q_res):,} rows.")
                st.dataframe(q_res, width="stretch", hide_index=True)
            except Exception as exc:
                st.error(f"Query failed: {exc}")

        st.subheader("Analytical Windowing: Rolling Count Across Micro-Markets")
        rolling_df = insights.rolling_counts_sample.copy()
        fig_rolling = px.line(
            rolling_df,
            x="RestaurantId",
            y="Rolling_Count",
            color="Location",
            hover_name="Restaurants_name",
            hover_data=["City", "Rating"],
            color_discrete_sequence=[ZOMATO_RED, BLUE_ACCENT, GOLD_ACCENT, EMERALD_ACCENT],
            title="COUNT(RestaurantId) OVER (PARTITION BY Location ORDER BY RestaurantId)",
        )
        fig_rolling.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=360,
            yaxis_title="Cumulative Rolling Count",
        )
        st.plotly_chart(fig_rolling, width="stretch")

        with st.expander("View Production T-SQL (SQL Server) Scripts"):
            for sql_file in sorted(SQL_DIR.glob("*.sql")):
                st.markdown(f"**`sql/{sql_file.name}`**")
                st.code(sql_file.read_text(encoding="utf-8"), language="sql")

    # -------------------------------------------------------------------------
    # TAB 5: Data Engineering & Cleansing Audit
    # -------------------------------------------------------------------------
    with tab5:
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            render_kpi_card("Raw Staging Rows", f"{audit['raw_row_count']:,}", "Before deduplication")
        with a2:
            render_kpi_card("Duplicates Removed", f"{audit['duplicates_removed']:,}", "Unique RestaurantId PK")
        with a3:
            render_kpi_card("City Typos Fixed", f"{audit['city_names_corrected']:,}", "Text-cleaning sweep")
        with a4:
            render_kpi_card("Columns Purged", f"{len(audit['low_signal_columns_purged'])}", ", ".join(audit["low_signal_columns_purged"]))

        st.write("")
        st.markdown("### Before & After Cleansing Examples")
        audit_examples = pd.DataFrame(
            [
                {"Stage": "City Normalization", "Before (Raw)": "New Dehli / New Dlehi", "After (Cleaned)": "New Delhi", "Impact": "Prevents GROUP BY fragmentation"},
                {"Stage": "City Normalization", "Before (Raw)": "Kolkatta / Calcutta", "After (Cleaned)": "Kolkata", "Impact": "Unifies Kolkata outlier metrics"},
                {"Stage": "City Normalization", "Before (Raw)": "Gurugram / Banglore", "After (Cleaned)": "Gurgaon / Bangalore", "Impact": "Standardizes NCR & South hubs"},
                {"Stage": "Primary Key Deduplication", "Before (Raw)": "9,696 rows (145 duplicate IDs)", "After (Cleaned)": "9,551 unique RestaurantId rows", "Impact": "Enforces PK_Zomato_Restaurant"},
                {"Stage": "Low-Signal Column Purge", "Before (Raw)": "Switch_to_order_menu, Rating_color, Address_Raw", "After (Cleaned)": "Dropped from warehouse", "Impact": "Reduces memory & scan overhead"},
            ]
        )
        st.dataframe(audit_examples, width="stretch", hide_index=True)

        st.markdown("### Relational Schema & Preprocessing Pipeline")
        st.markdown(
            """
            1. **Schema Validation & Deduplication:** Enforced `RestaurantId` as Primary Key (`PK_Zomato_Restaurant`) and removed redundant records via `ROW_NUMBER() OVER (PARTITION BY RestaurantId ORDER BY Votes DESC, Rating DESC)`.
            2. **Memory Optimization:** Purged low-signal attributes (`Switch_to_order_menu`, `Rating_color`, `Address_Raw`).
            3. **Relational Consolidation:** Joined `Zomato_Dataset.CountryCode` to `Country_Reference.CountryCode` (`FK_Zomato_Country`) to populate `Country_Name` across all 15 nations.
            4. **Geo-Normalization:** Standardized misspelled city names (`New Dehli` → `New Delhi`, `Kolkatta` → `Kolkata`, `Banglore` → `Bangalore`, `Gurugram` → `Gurgaon`).
            """
        )

    # -------------------------------------------------------------------------
    # TAB 6: Custom Dataset Studio (Upload or Edit Custom Sheet)
    # -------------------------------------------------------------------------
    with tab6:
        st.subheader("📂 Custom Dataset & Sheet Studio")
        st.caption(
            "Upload your own CSV restaurant sheet or enter/paste rows directly in the interactive spreadsheet below "
            "to run deduplication, city normalization, SQL profiling, and visual analytics on your own data."
        )

        template_df = df.head(5).copy()
        col_dl, col_info = st.columns([1, 2])
        with col_dl:
            st.download_button(
                "⬇️ Download Sample CSV Template",
                data=template_df.to_csv(index=False).encode("utf-8"),
                file_name="zomato_custom_template.csv",
                mime="text/csv",
                width="stretch",
            )
        with col_info:
            st.info("Supported: any CSV with restaurant columns (`RestaurantId`, `Restaurants_name`, `City`, `Location`, `Rating`, `Votes`, `Average_Cost_For_Two`, etc.).")

        input_mode = st.radio(
            "Choose Input Method",
            ["Upload CSV File", "Interactive Spreadsheet Editor (Paste / Add Rows)"],
            horizontal=True,
        )

        custom_raw_df: pd.DataFrame | None = None

        if input_mode == "Upload CSV File":
            uploaded_file = st.file_uploader("Upload your restaurant dataset (.csv)", type=["csv"])
            if uploaded_file is not None:
                custom_raw_df = pd.read_csv(uploaded_file)
                st.success(f"Loaded `{uploaded_file.name}` ({len(custom_raw_df):,} rows, {len(custom_raw_df.columns)} columns).")
        else:
            st.markdown("Edit cells, paste rows from Excel/Google Sheets, or click `+` at the bottom to add new rows:")
            starter_sheet = df.head(8)[
                [
                    "RestaurantId",
                    "Restaurants_name",
                    "CountryCode",
                    "City",
                    "Location",
                    "Cuisines",
                    "Average_Cost_For_Two",
                    "Has_Table_Booking",
                    "Has_Online_Delivery",
                    "Rating",
                    "Votes",
                ]
            ].copy()
            custom_raw_df = st.data_editor(
                starter_sheet,
                num_rows="dynamic",
                width="stretch",
                key="custom_sheet_editor",
            )

        if custom_raw_df is not None and len(custom_raw_df) > 0:
            country_ref_df = pd.read_csv(COUNTRY_CSV) if COUNTRY_CSV.exists() else None
            cleaned_custom, custom_audit = _clean_custom_dataframe(custom_raw_df, country_ref_df)

            st.divider()
            st.markdown("### Cleansing & Profiling Summary")
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                render_kpi_card("Input Rows", f"{custom_audit['raw_rows']:,}", "Uploaded / entered")
            with m2:
                render_kpi_card("Duplicates Removed", f"{custom_audit['duplicates_removed']:,}", "By RestaurantId")
            with m3:
                render_kpi_card("Clean Rows", f"{custom_audit['clean_rows']:,}", "Ready for analytics")
            with m4:
                render_kpi_card("City Typos Fixed", f"{custom_audit['city_names_corrected']:,}", "Geo-normalized")

            st.write("")
            if "City" in cleaned_custom.columns and "Rating" in cleaned_custom.columns:
                c_left, c_right = st.columns(2)
                with c_left:
                    city_counts = cleaned_custom["City"].value_counts().head(10).reset_index()
                    city_counts.columns = ["City", "Listings"]
                    fig_c = px.bar(
                        city_counts.sort_values("Listings"),
                        x="Listings",
                        y="City",
                        orientation="h",
                        text="Listings",
                        color_discrete_sequence=[ZOMATO_RED],
                        title="Custom Sheet: Top Cities by Listings",
                    )
                    fig_c.update_traces(textposition="outside", cliponaxis=False)
                    fig_c.update_layout(
                        template="plotly_white",
                        paper_bgcolor="#FFFFFF",
                        plot_bgcolor="#FFFFFF",
                        xaxis_range=[0, float(city_counts["Listings"].max()) * 1.2],
                        height=360,
                    )
                    st.plotly_chart(fig_c, width="stretch")

                with c_right:
                    fig_hist = px.histogram(
                        cleaned_custom,
                        x="Rating",
                        nbins=15,
                        color_discrete_sequence=[EMERALD_ACCENT],
                        title="Custom Sheet: Rating Distribution",
                    )
                    fig_hist.update_layout(
                        template="plotly_white",
                        paper_bgcolor="#FFFFFF",
                        plot_bgcolor="#FFFFFF",
                        height=360,
                    )
                    st.plotly_chart(fig_hist, width="stretch")

            with st.expander("Run Custom SQL on Your Sheet"):
                custom_sql = st.text_area(
                    "SQL Query against `Custom_Dataset`",
                    value="SELECT * FROM Custom_Dataset ORDER BY Rating DESC LIMIT 50;",
                    height=110,
                    key="custom_sql_box",
                )
                if st.button("▶ Run SQL on Custom Sheet", type="primary"):
                    try:
                        with sqlite3.connect(":memory:") as conn:
                            cleaned_custom.to_sql("Custom_Dataset", conn, index=False, if_exists="replace")
                            res_df = pd.read_sql_query(custom_sql, conn)
                        st.dataframe(res_df, width="stretch", hide_index=True)
                    except Exception as exc:
                        st.error(f"SQL error: {exc}")

            st.download_button(
                "⬇️ Download Cleaned Custom Dataset (CSV)",
                data=cleaned_custom.to_csv(index=False).encode("utf-8"),
                file_name="zomato_custom_cleaned.csv",
                mime="text/csv",
                width="stretch",
            )


if __name__ == "__main__":
    main()
