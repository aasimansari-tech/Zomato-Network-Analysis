"""End-to-end runner for the Zomato Restaurant Network Analysis pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from src.analytics import compute_network_insights
from src.data_generator import generate_raw_datasets
from src.preprocessing import clean_and_load_warehouse
from src.visualizations import export_static_charts


def run_full_pipeline(project_root: str | Path | None = None) -> dict[str, object]:
    """Execute data generation, cleansing, SQLite warehouse load, analytics, and exports."""
    root = Path(project_root) if project_root else Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw"
    processed_csv = root / "data" / "processed" / "zomato_clean.csv"
    db_path = root / "data" / "zomato_warehouse.db"
    reports_dir = root / "exports" / "reports"
    charts_dir = root / "exports" / "charts"

    reports_dir.mkdir(parents=True, exist_ok=True)

    raw_csv, country_csv = generate_raw_datasets(raw_dir, seed=42)
    _, audit = clean_and_load_warehouse(raw_csv, country_csv, processed_csv, db_path)
    insights = compute_network_insights(db_path)

    # Export CSV reports
    insights.global_footprint.to_csv(reports_dir / "global_footprint.csv", index=False)
    insights.delhi_ncr_markets.to_csv(reports_dir / "delhi_ncr_markets.csv", index=False)
    insights.connaught_place_cuisines.to_csv(reports_dir / "connaught_place_cuisines.csv", index=False)
    insights.connaught_place_booking_premium.to_csv(reports_dir / "connaught_place_booking_premium.csv", index=False)
    insights.rolling_counts_sample.to_csv(reports_dir / "rolling_counts_sample.csv", index=False)
    insights.elite_moderately_priced.to_csv(reports_dir / "elite_moderately_priced.csv", index=False)

    summary_payload = {
        "cleansing_audit": audit.to_dict(),
        "summary_kpis": insights.summary_kpis,
    }
    with open(reports_dir / "pipeline_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    export_static_charts(insights, charts_dir)
    return summary_payload


if __name__ == "__main__":
    summary = run_full_pipeline()
    print(json.dumps(summary, indent=2))
