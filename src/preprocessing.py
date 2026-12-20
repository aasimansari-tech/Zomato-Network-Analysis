"""Database engineering, structural cleansing, and geo-normalization pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import sqlite3
import pandas as pd


LOW_SIGNAL_COLUMNS = ["Switch_to_order_menu", "Rating_color", "Address_Raw"]

CITY_NORMALIZATION_MAP: dict[str, str] = {
    "New Dehli": "New Delhi",
    "New Dlehi": "New Delhi",
    "NewDelhi": "New Delhi",
    "Gurugram": "Gurgaon",
    "Gurgon": "Gurgaon",
    "Kolkatta": "Kolkata",
    "Calcutta": "Kolkata",
    "Banglore": "Bangalore",
    "Bengalooru": "Bangalore",
    "Mumbay": "Mumbai",
    "Bombay": "Mumbai",
    "São Paulo": "Sao Paulo",
    "İstanbul": "Istanbul",
}


@dataclass
class CleansingAudit:
    """Audit metrics captured during preprocessing and relational loading."""

    raw_row_count: int
    duplicates_removed: int
    clean_row_count: int
    low_signal_columns_purged: list[str]
    city_names_corrected: int
    countries_joined: int
    sqlite_db_path: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def clean_and_load_warehouse(
    raw_csv_path: str | Path,
    country_csv_path: str | Path,
    processed_csv_path: str | Path,
    db_path: str | Path,
) -> tuple[pd.DataFrame, CleansingAudit]:
    """Run deduplication, low-signal purging, geo-normalization, and SQLite load.

    Args:
        raw_csv_path: Path to raw Zomato CSV.
        country_csv_path: Path to country code reference CSV.
        processed_csv_path: Destination for cleaned CSV.
        db_path: Destination SQLite database file path.

    Returns:
        Tuple of ``(cleaned_df, CleansingAudit)``.
    """
    raw_df = pd.read_csv(raw_csv_path)
    country_df = pd.read_csv(country_csv_path)
    raw_row_count = int(len(raw_df))

    # 1. Deduplication pass on RestaurantId (keep highest-voted record)
    df = (
        raw_df.sort_values(by=["Votes", "Rating"], ascending=[False, False])
        .drop_duplicates(subset=["RestaurantId"], keep="first")
        .sort_values(by="RestaurantId")
        .reset_index(drop=True)
    )
    duplicates_removed = raw_row_count - int(len(df))

    # 2. Purge low-signal attributes
    purged = [col for col in LOW_SIGNAL_COLUMNS if col in df.columns]
    df = df.drop(columns=purged)

    # 3. Primary-to-foreign key join on CountryCode
    df = df.merge(country_df, on="CountryCode", how="left")
    df["Country_Name"] = df["Country_Name"].fillna("Unknown")

    # 4. City name text-cleaning sweep
    df["City"] = df["City"].astype(str).str.strip()
    df["Location"] = df["Location"].astype(str).str.strip()
    df["Restaurants_name"] = df["Restaurants_name"].astype(str).str.strip()

    before_city = df["City"].copy()
    df["City"] = df["City"].replace(CITY_NORMALIZATION_MAP)
    city_names_corrected = int((before_city != df["City"]).sum())

    # 5. Enforce clean column ordering & types
    ordered_cols = [
        "RestaurantId",
        "Restaurants_name",
        "CountryCode",
        "Country_Name",
        "City",
        "Location",
        "Cuisines",
        "Average_Cost_For_Two",
        "Currency",
        "Has_Table_Booking",
        "Has_Online_Delivery",
        "Is_Delivering_Now",
        "Price_Range",
        "Rating",
        "Votes",
    ]
    df = df[ordered_cols]

    processed_path = Path(processed_csv_path)
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed_path, index=False)

    # 6. Load into relational SQLite warehouse with PK/FK constraints
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()

    with sqlite3.connect(db_file) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            """
            CREATE TABLE Country_Reference (
                CountryCode INTEGER PRIMARY KEY,
                Country_Name TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE Zomato_Dataset (
                RestaurantId INTEGER PRIMARY KEY,
                Restaurants_name TEXT NOT NULL,
                CountryCode INTEGER NOT NULL,
                Country_Name TEXT NOT NULL,
                City TEXT NOT NULL,
                Location TEXT NOT NULL,
                Cuisines TEXT NOT NULL,
                Average_Cost_For_Two REAL NOT NULL,
                Currency TEXT NOT NULL,
                Has_Table_Booking TEXT NOT NULL CHECK (Has_Table_Booking IN ('Yes', 'No')),
                Has_Online_Delivery TEXT NOT NULL CHECK (Has_Online_Delivery IN ('Yes', 'No')),
                Is_Delivering_Now TEXT NOT NULL CHECK (Is_Delivering_Now IN ('Yes', 'No')),
                Price_Range INTEGER NOT NULL CHECK (Price_Range BETWEEN 1 AND 4),
                Rating REAL NOT NULL CHECK (Rating BETWEEN 0.0 AND 5.0),
                Votes INTEGER NOT NULL CHECK (Votes >= 0),
                FOREIGN KEY (CountryCode) REFERENCES Country_Reference(CountryCode)
            );
            """
        )
        country_df.to_sql("Country_Reference", conn, if_exists="append", index=False)
        df.to_sql("Zomato_Dataset", conn, if_exists="append", index=False)
        conn.commit()

    audit = CleansingAudit(
        raw_row_count=raw_row_count,
        duplicates_removed=duplicates_removed,
        clean_row_count=int(len(df)),
        low_signal_columns_purged=purged,
        city_names_corrected=city_names_corrected,
        countries_joined=int(df["Country_Name"].nunique()),
        sqlite_db_path=str(db_file),
    )
    return df, audit
