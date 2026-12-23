# Zomato Restaurant Network Analysis

Advanced data exploration, relational schema cleansing, geo-normalization, and operational profiling across **9,551+ restaurant listings** spanning **15 global markets**, built with **SQL Server (T-SQL)**, **Python**, **SQLite**, and an interactive **Streamlit + Plotly** dashboard.

## Architecture Overview

```mermaid
flowchart LR
    A["Raw CSVs (9,696 rows)"] --> B["Deduplication & Column Purge"]
    B --> C["CountryCode PK/FK Join & City Normalization"]
    C --> D["SQLite / SQL Server Warehouse (9,551 rows)"]
    D --> E["Analytical Windowing & Profiling"]
    E --> F["Streamlit + Plotly Light Editorial UI"]
    E --> G["CSV / JSON Reports & High-DPI Charts"]
```

## Key Analytical Findings
- **Global Footprint:** India accounts for **90.67%** of listed restaurants, followed by the United States at **4.45%**.
- **Online Delivery Gap:** Only **2 of 15** represented countries support integrated online delivery — **India (28.01%)** and **UAE (46.67%)**.
- **Delhi NCR Micro-Markets:** **Connaught Place (122)** leads in density ahead of **Rajouri Garden (99)** and **Shahdara (87)**, with **North Indian** as the dominant cuisine.
- **Reservation Rating Premium:** In Connaught Place, the **54** venues offering table booking average **3.9/5**, compared to **3.7/5** for non-booking venues.
- **Elite Moderately Priced Outlier:** Filtering for `Average_Cost_For_Two < 1000`, `Rating > 4`, `Votes > 4`, `Has_Table_Booking = 'Yes'`, and `Has_Online_Delivery = 'Yes'` surfaces **India Restaurant (`RestaurantId: 20747`)** in Kolkata.

## Visual Highlights

| Global Footprint | Delhi NCR Density |
| :---: | :---: |
| ![Global Footprint](exports/charts/01_global_footprint.png) | ![Delhi NCR Density](exports/charts/02_delhi_ncr_density.png) |

| Reservation Rating Premium | Connaught Place Cuisines |
| :---: | :---: |
| ![Booking Rating Premium](exports/charts/03_booking_rating_premium.png) | ![Connaught Place Cuisines](exports/charts/04_connaught_place_cuisines.png) |

## Project Structure
```text
zomato-network-analysis/
├── .github/workflows/ci.yml   # Automated pipeline & pytest CI
├── app.py                     # Interactive Streamlit + Plotly dashboard
├── sql/
│   ├── 01_schema_and_cleaning.sql
│   ├── 02_geo_normalization.sql
│   └── 03_analytical_queries.sql
├── src/
│   ├── data_generator.py      # Reproducible raw dataset & country table generator
│   ├── preprocessing.py       # Deduplication, low-signal purging & SQLite load
│   ├── analytics.py           # SQL analytical queries & window functions
│   ├── visualizations.py      # High-DPI static chart exports
│   └── run_pipeline.py        # End-to-end pipeline runner
├── tests/
│   └── test_pipeline.py       # Pytest verification suite
├── exports/                   # Generated CSV/JSON reports & PNG charts
├── requirements.txt
└── pyproject.toml
```

## Quick Start

```bash
# 1. Activate virtual environment
.venv\Scripts\activate

# 2. Run the end-to-end ETL & analytics pipeline
python -m src.run_pipeline

# 3. Run the test suite
pytest -v

# 4. Launch the interactive dashboard
streamlit run app.py
```
