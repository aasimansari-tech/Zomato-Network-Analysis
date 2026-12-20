"""Analytical SQL & DataFrame profiling for Zomato Restaurant Network."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
import pandas as pd


DELHI_NCR_CITIES = ("New Delhi", "Gurgaon", "Noida", "Faridabad", "Ghaziabad")


@dataclass
class NetworkInsights:
    """Container for all analytical tables and headline KPIs."""

    global_footprint: pd.DataFrame
    delhi_ncr_markets: pd.DataFrame
    connaught_place_cuisines: pd.DataFrame
    connaught_place_booking_premium: pd.DataFrame
    rolling_counts_sample: pd.DataFrame
    elite_moderately_priced: pd.DataFrame
    summary_kpis: dict[str, object]


def run_sql_query(db_path: str | Path, query: str) -> pd.DataFrame:
    """Execute a read-only SQL query against the SQLite warehouse."""
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(query, conn)


def compute_network_insights(db_path: str | Path) -> NetworkInsights:
    """Execute the core analytical profiling queries against the SQLite warehouse."""
    # 1. Global Footprint & Delivery Service Models
    global_footprint = run_sql_query(
        db_path,
        """
        SELECT
            Country_Name,
            COUNT(RestaurantId) AS Restaurant_Count,
            ROUND(COUNT(RestaurantId) * 100.0 / SUM(COUNT(RestaurantId)) OVER (), 2) AS Footprint_Pct,
            SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) AS Online_Delivery_Count,
            ROUND(
                SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(RestaurantId),
                2
            ) AS Online_Delivery_Pct,
            ROUND(AVG(Rating), 2) AS Avg_Rating
        FROM Zomato_Dataset
        GROUP BY Country_Name
        ORDER BY Restaurant_Count DESC;
        """,
    )

    # 2. Delhi NCR Micro-Market Density
    city_list_sql = ", ".join(f"'{c}'" for c in DELHI_NCR_CITIES)
    delhi_ncr_markets = run_sql_query(
        db_path,
        f"""
        SELECT
            Location,
            City,
            COUNT(RestaurantId) AS Active_Listings,
            ROUND(AVG(Rating), 2) AS Avg_Rating,
            SUM(CASE WHEN Has_Table_Booking = 'Yes' THEN 1 ELSE 0 END) AS Table_Booking_Count,
            SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) AS Online_Delivery_Count
        FROM Zomato_Dataset
        WHERE City IN ({city_list_sql})
        GROUP BY Location, City
        ORDER BY Active_Listings DESC
        LIMIT 15;
        """,
    )

    # 3. Connaught Place Culinary Domination (explode comma-separated cuisines)
    cp_raw = run_sql_query(
        db_path,
        """
        SELECT Cuisines
        FROM Zomato_Dataset
        WHERE Location = 'Connaught Place';
        """,
    )
    cuisine_series = (
        cp_raw["Cuisines"]
        .dropna()
        .str.split(",")
        .explode()
        .str.strip()
        .value_counts()
        .reset_index()
    )
    cuisine_series.columns = ["Cuisine", "Restaurant_Mentions"]
    connaught_place_cuisines = cuisine_series.head(10)

    # 4. Connaught Place Table Booking Rating Premium
    connaught_place_booking_premium = run_sql_query(
        db_path,
        """
        SELECT
            Has_Table_Booking,
            COUNT(RestaurantId) AS Venue_Count,
            ROUND(AVG(Rating), 1) AS Avg_Rating,
            MIN(Rating) AS Min_Rating,
            MAX(Rating) AS Max_Rating,
            ROUND(AVG(Votes), 1) AS Avg_Votes
        FROM Zomato_Dataset
        WHERE Location = 'Connaught Place'
        GROUP BY Has_Table_Booking
        ORDER BY Has_Table_Booking DESC;
        """,
    )

    # 5. Analytical Windowing: Rolling Count Across Distinct Markets
    rolling_counts_sample = run_sql_query(
        db_path,
        """
        SELECT
            RestaurantId,
            Restaurants_name,
            City,
            Location,
            Rating,
            COUNT(RestaurantId) OVER (
                PARTITION BY Location
                ORDER BY RestaurantId
            ) AS Rolling_Count
        FROM Zomato_Dataset
        WHERE Location IN ('Connaught Place', 'Rajouri Garden', 'Shahdara', 'Kidderpore')
        ORDER BY Location, RestaurantId
        LIMIT 150;
        """,
    )

    # 6. Operational Profiling: Finding Elite Moderately Priced Venues
    elite_moderately_priced = run_sql_query(
        db_path,
        """
        SELECT
            RestaurantId,
            Restaurants_name,
            City,
            Location,
            Cuisines,
            Average_Cost_For_Two,
            Rating,
            Votes,
            Has_Table_Booking,
            Has_Online_Delivery
        FROM Zomato_Dataset
        WHERE Average_Cost_For_Two < 1000
          AND Rating > 4
          AND Votes > 4
          AND Has_Table_Booking = 'Yes'
          AND Has_Online_Delivery = 'Yes'
        ORDER BY Rating DESC, Votes DESC;
        """,
    )

    india_row = global_footprint[global_footprint["Country_Name"] == "India"].iloc[0]
    us_row = global_footprint[global_footprint["Country_Name"] == "United States"].iloc[0]
    uae_row = global_footprint[global_footprint["Country_Name"] == "UAE"].iloc[0]

    cp_yes = connaught_place_booking_premium[
        connaught_place_booking_premium["Has_Table_Booking"] == "Yes"
    ].iloc[0]
    cp_no = connaught_place_booking_premium[
        connaught_place_booking_premium["Has_Table_Booking"] == "No"
    ].iloc[0]

    delivery_countries = int((global_footprint["Online_Delivery_Count"] > 0).sum())

    summary_kpis = {
        "total_restaurants": int(global_footprint["Restaurant_Count"].sum()),
        "total_countries": int(len(global_footprint)),
        "countries_with_online_delivery": delivery_countries,
        "india_footprint_pct": float(india_row["Footprint_Pct"]),
        "us_footprint_pct": float(us_row["Footprint_Pct"]),
        "india_online_delivery_pct": float(india_row["Online_Delivery_Pct"]),
        "uae_online_delivery_pct": float(uae_row["Online_Delivery_Pct"]),
        "cp_total_venues": int(cp_yes["Venue_Count"] + cp_no["Venue_Count"]),
        "cp_booking_venues": int(cp_yes["Venue_Count"]),
        "cp_booking_avg_rating": float(cp_yes["Avg_Rating"]),
        "cp_non_booking_avg_rating": float(cp_no["Avg_Rating"]),
        "top_cp_cuisine": str(connaught_place_cuisines.iloc[0]["Cuisine"]),
        "elite_outlier_count": int(len(elite_moderately_priced)),
        "elite_outlier_name": str(elite_moderately_priced.iloc[0]["Restaurants_name"])
        if len(elite_moderately_priced) > 0
        else "",
        "elite_outlier_id": int(elite_moderately_priced.iloc[0]["RestaurantId"])
        if len(elite_moderately_priced) > 0
        else None,
    }

    return NetworkInsights(
        global_footprint=global_footprint,
        delhi_ncr_markets=delhi_ncr_markets,
        connaught_place_cuisines=connaught_place_cuisines,
        connaught_place_booking_premium=connaught_place_booking_premium,
        rolling_counts_sample=rolling_counts_sample,
        elite_moderately_priced=elite_moderately_priced,
        summary_kpis=summary_kpis,
    )
