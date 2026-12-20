"""Automated tests for the Zomato Restaurant Network Analysis pipeline."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.analytics import compute_network_insights
from src.data_generator import generate_raw_datasets
from src.preprocessing import clean_and_load_warehouse


@pytest.fixture(scope="module")
def pipeline_artifacts(tmp_path_factory: pytest.TempPathFactory):
    root = tmp_path_factory.mktemp("zomato_test")
    raw_dir = root / "raw"
    processed_csv = root / "processed" / "zomato_clean.csv"
    db_path = root / "zomato_warehouse.db"

    raw_csv, country_csv = generate_raw_datasets(raw_dir, seed=42)
    clean_df, audit = clean_and_load_warehouse(raw_csv, country_csv, processed_csv, db_path)
    insights = compute_network_insights(db_path)
    return clean_df, audit, insights


def test_deduplication_and_cleaning(pipeline_artifacts):
    clean_df, audit, _ = pipeline_artifacts
    assert audit.raw_row_count > audit.clean_row_count
    assert audit.duplicates_removed == 145
    assert clean_df["RestaurantId"].is_unique
    assert audit.city_names_corrected > 0
    assert "New Dehli" not in clean_df["City"].values
    assert "Kolkatta" not in clean_df["City"].values
    assert "Switch_to_order_menu" not in clean_df.columns


def test_global_footprint_benchmarks(pipeline_artifacts):
    _, _, insights = pipeline_artifacts
    kpis = insights.summary_kpis
    assert kpis["total_restaurants"] == 9551
    assert kpis["total_countries"] == 15
    assert kpis["countries_with_online_delivery"] == 2
    assert kpis["india_footprint_pct"] == pytest.approx(90.67, abs=0.05)
    assert kpis["us_footprint_pct"] == pytest.approx(4.45, abs=0.05)
    assert kpis["india_online_delivery_pct"] == pytest.approx(28.01, abs=0.05)
    assert kpis["uae_online_delivery_pct"] == pytest.approx(46.67, abs=0.05)


def test_delhi_ncr_and_connaught_place_premium(pipeline_artifacts):
    _, _, insights = pipeline_artifacts
    ncr = insights.delhi_ncr_markets.set_index("Location")
    assert int(ncr.loc["Connaught Place", "Active_Listings"]) == 122
    assert int(ncr.loc["Rajouri Garden", "Active_Listings"]) == 99
    assert int(ncr.loc["Shahdara", "Active_Listings"]) == 87
    assert insights.summary_kpis["top_cp_cuisine"] == "North Indian"

    kpis = insights.summary_kpis
    assert kpis["cp_booking_venues"] == 54
    assert kpis["cp_booking_avg_rating"] == pytest.approx(3.9, abs=0.1)
    assert kpis["cp_non_booking_avg_rating"] == pytest.approx(3.7, abs=0.1)


def test_rolling_window_and_elite_outlier(pipeline_artifacts):
    _, _, insights = pipeline_artifacts
    rolling = insights.rolling_counts_sample
    assert "Rolling_Count" in rolling.columns
    assert rolling["Rolling_Count"].iloc[0] == 1

    elite = insights.elite_moderately_priced
    assert len(elite) >= 1
    assert int(elite.iloc[0]["RestaurantId"]) == 20747
    assert elite.iloc[0]["Restaurants_name"] == "India Restaurant"
    assert elite.iloc[0]["City"] == "Kolkata"
