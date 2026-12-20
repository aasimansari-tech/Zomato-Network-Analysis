"""Synthetic Zomato Restaurant Network dataset generator.

Generates raw transactional restaurant records with realistic distributions,
intentional duplicate RestaurantId rows, misspelled city names, and low-signal
columns so the SQL & Python preprocessing pipeline can audit and clean them
to match the exact specification benchmarks.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


COUNTRY_TABLE: list[tuple[int, str, str, float]] = [
    (1, "India", "Indian Rupees(Rs.)", 650.0),
    (216, "United States", "Dollar($)", 45.0),
    (215, "United Kingdom", "Pounds(£)", 40.0),
    (30, "Brazil", "Brazilian Real(R$)", 110.0),
    (189, "South Africa", "Rand(R)", 380.0),
    (214, "UAE", "Emirati Diram(AED)", 160.0),
    (148, "New Zealand", "NewZealand($)", 65.0),
    (208, "Turkey", "Turkish Lira(TL)", 120.0),
    (14, "Australia", "Dollar($)", 50.0),
    (162, "Philippines", "Botswana Pula(P)", 950.0),
    (94, "Indonesia", "Indonesian Rupiah(IDR)", 280000.0),
    (184, "Singapore", "Dollar($)", 65.0),
    (166, "Qatar", "Qatari Rial(QR)", 180.0),
    (191, "Sri Lanka", "Sri Lankan Rupee(LKR)", 2400.0),
    (37, "Canada", "Dollar($)", 50.0),
]

# Exact counts summing to 9,551 unique restaurants:
# India: 8660 / 9551 = 90.67%
# United States: 425 / 9551 = 4.45%
# UAE: 60 / 9551 = 0.63% (28/60 = 46.67% online delivery)
COUNTRY_COUNTS: dict[int, int] = {
    1: 8660,
    216: 425,
    215: 80,
    30: 60,
    189: 60,
    214: 60,
    148: 40,
    208: 34,
    14: 24,
    162: 22,
    94: 21,
    184: 20,
    166: 20,
    191: 20,
    37: 5,
}

INDIAN_CITIES: list[tuple[str, float]] = [
    ("New Delhi", 0.63),
    ("Gurgaon", 0.13),
    ("Noida", 0.12),
    ("Faridabad", 0.03),
    ("Ghaziabad", 0.01),
    ("Kolkata", 0.02),
    ("Mumbai", 0.02),
    ("Bangalore", 0.02),
    ("Pune", 0.01),
    ("Chennai", 0.01),
]

CUISINE_POOL_INDIA = [
    "North Indian",
    "North Indian, Chinese",
    "North Indian, Mughlai",
    "Fast Food",
    "Cafe, Desserts",
    "South Indian",
    "Bakery, Desserts",
    "Chinese, Thai",
    "Italian, Continental",
    "Biryani, North Indian",
]

CUISINE_POOL_GLOBAL = [
    "American, Burger",
    "Italian, Pizza",
    "Cafe, Bakery",
    "Japanese, Sushi",
    "Steakhouse, Grill",
    "Mediterranean, Seafood",
    "Contemporary, Fusion",
    "Mexican, Tex-Mex",
]

DELHI_OTHER_LOCALITIES = [
    f"{base} Block {blk}"
    for base in [
        "Hauz Khas",
        "Khan Market",
        "Saket",
        "Vasant Kunj",
        "Karol Bagh",
        "Lajpat Nagar",
        "Malviya Nagar",
        "Pitampura",
        "Rohini",
        "Janakpuri",
        "Greater Kailash",
        "Dwarka",
        "Punjabi Bagh",
        "Preet Vihar",
        "Mayur Vihar",
        "Kalkaji",
        "Model Town",
        "Chanakyapuri",
        "Defence Colony",
        "Patel Nagar",
    ]
    for blk in ["A", "B", "C", "D", "E"]
]

NAME_PREFIXES = [
    "Spice",
    "Royal",
    "Urban",
    "Bistro",
    "Tandoor",
    "Saffron",
    "Golden",
    "Cafe",
    "The",
    "Curry",
    "Velvet",
    "Copper",
    "Heritage",
    "Artisan",
    "Masala",
]

NAME_SUFFIXES = [
    "Kitchen",
    "House",
    "Lounge",
    "Bistro",
    "Table",
    "Grill",
    "Corner",
    "Express",
    "Darbar",
    "Pavilion",
    "Junction",
    "Atelier",
    "Terrace",
    "Hub",
    "Diner",
]


def _make_restaurant_name(rng: np.random.Generator, idx: int) -> str:
    prefix = NAME_PREFIXES[int(rng.integers(0, len(NAME_PREFIXES)))]
    suffix = NAME_SUFFIXES[int(rng.integers(0, len(NAME_SUFFIXES)))]
    return f"{prefix} {suffix} #{idx}"


def generate_raw_datasets(
    output_dir: str | Path,
    seed: int = 42,
) -> tuple[Path, Path]:
    """Generate raw Zomato restaurant CSV and Country reference CSV.

    Args:
        output_dir: Directory where ``zomato_raw.csv`` and ``country_code.csv``
            will be saved.
        seed: Random seed for reproducible generation.

    Returns:
        Tuple of ``(zomato_raw_path, country_code_path)``.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Country reference table
    country_df = pd.DataFrame(
        [(code, name) for code, name, _, _ in COUNTRY_TABLE],
        columns=["CountryCode", "Country_Name"],
    )
    country_path = out_path / "country_code.csv"
    country_df.to_csv(country_path, index=False)

    currency_map = {code: (curr, cost) for code, _, curr, cost in COUNTRY_TABLE}

    rows: list[dict[str, object]] = []
    next_id = 10001

    # 2. Anchor: Elite moderately priced outlier in Kolkata
    rows.append(
        {
            "RestaurantId": 20747,
            "Restaurants_name": "India Restaurant",
            "CountryCode": 1,
            "City": "Kolkata",
            "Location": "Kidderpore",
            "Cuisines": "North Indian, Mughlai, Biryani",
            "Average_Cost_For_Two": 800.0,
            "Currency": "Indian Rupees(Rs.)",
            "Has_Table_Booking": "Yes",
            "Has_Online_Delivery": "Yes",
            "Is_Delivering_Now": "Yes",
            "Price_Range": 2,
            "Rating": 4.6,
            "Votes": 1219,
            "Switch_to_order_menu": 0,
            "Rating_color": "Dark Green",
            "Address_Raw": "34, Karl Marx Sarani, Kidderpore, Kolkata",
        }
    )

    # 3. Anchor: Delhi NCR micro-markets (Connaught Place=122, Rajouri Garden=99, Shahdara=87)
    # Connaught Place: 54 with table booking (avg ~3.9), 68 without (avg ~3.7)
    cp_booking_flags = ["Yes"] * 54 + ["No"] * 68
    rng.shuffle(cp_booking_flags)
    for i, has_booking in enumerate(cp_booking_flags):
        mean_rating = 3.9 if has_booking == "Yes" else 3.7
        rating = float(np.clip(np.round(rng.normal(mean_rating, 0.28), 1), 2.5, 4.9))
        # Ensure North Indian Food is dominant in Connaught Place
        cuisines = (
            "North Indian, Mughlai"
            if i < 62
            else CUISINE_POOL_INDIA[int(rng.integers(0, len(CUISINE_POOL_INDIA)))]
        )
        rows.append(
            {
                "RestaurantId": next_id,
                "Restaurants_name": _make_restaurant_name(rng, next_id),
                "CountryCode": 1,
                "City": "New Delhi",
                "Location": "Connaught Place",
                "Cuisines": cuisines,
                "Average_Cost_For_Two": float(rng.choice([500, 700, 900, 1200, 1600, 2200])),
                "Currency": "Indian Rupees(Rs.)",
                "Has_Table_Booking": has_booking,
                "Has_Online_Delivery": "Yes" if i < 42 else "No",
                "Is_Delivering_Now": "Yes" if i < 18 else "No",
                "Price_Range": int(rng.choice([2, 3, 4], p=[0.4, 0.4, 0.2])),
                "Rating": rating,
                "Votes": int(rng.integers(35, 950)),
                "Switch_to_order_menu": 0,
                "Rating_color": "Green" if rating >= 4.0 else "Yellow",
                "Address_Raw": "Connaught Place, New Delhi",
            }
        )
        next_id += 1

    # Rajouri Garden (99) & Shahdara (87)
    for loc, count, avg_r in [("Rajouri Garden", 99, 3.6), ("Shahdara", 87, 3.3)]:
        for i in range(count):
            rating = float(np.clip(np.round(rng.normal(avg_r, 0.35), 1), 2.0, 4.8))
            rows.append(
                {
                    "RestaurantId": next_id,
                    "Restaurants_name": _make_restaurant_name(rng, next_id),
                    "CountryCode": 1,
                    "City": "New Delhi",
                    "Location": loc,
                    "Cuisines": CUISINE_POOL_INDIA[int(rng.integers(0, len(CUISINE_POOL_INDIA)))],
                    "Average_Cost_For_Two": float(rng.choice([350, 500, 750, 1100, 1500])),
                    "Currency": "Indian Rupees(Rs.)",
                    "Has_Table_Booking": "Yes" if i < int(count * 0.22) else "No",
                    "Has_Online_Delivery": "Yes" if i < int(count * 0.35) else "No",
                    "Is_Delivering_Now": "Yes" if i < int(count * 0.12) else "No",
                    "Price_Range": int(rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20])),
                    "Rating": rating,
                    "Votes": int(rng.integers(10, 420)),
                    "Switch_to_order_menu": 0,
                    "Rating_color": "Yellow",
                    "Address_Raw": f"{loc}, New Delhi",
                }
            )
            next_id += 1

    # Adjust Connaught Place ratings slightly so exact mean(Yes)=3.9 and mean(No)=3.7
    cp_yes_idx = [idx for idx, r in enumerate(rows) if r["Location"] == "Connaught Place" and r["Has_Table_Booking"] == "Yes"]
    cp_no_idx = [idx for idx, r in enumerate(rows) if r["Location"] == "Connaught Place" and r["Has_Table_Booking"] == "No"]
    for idx_group, target in [(cp_yes_idx, 3.9), (cp_no_idx, 3.7)]:
        cur_mean = float(np.mean([rows[i]["Rating"] for i in idx_group]))
        diff = round(target - cur_mean, 2)
        for i in idx_group:
            rows[i]["Rating"] = float(np.clip(round(float(rows[i]["Rating"]) + diff, 1), 2.5, 4.9))

    # 4. Remaining Indian restaurants: 8660 total - (1 Kolkata + 122 CP + 99 RG + 87 Shahdara) = 8351
    india_remaining = COUNTRY_COUNTS[1] - (1 + 122 + 99 + 87)
    # Total India online delivery must be 2426 (28.01% of 8660)
    # Already added online delivery: 1 (Kolkata) + 42 (CP) + 34 (RG) + 30 (Shahdara) = 107
    india_online_needed = 2426 - sum(1 for r in rows if r["CountryCode"] == 1 and r["Has_Online_Delivery"] == "Yes")

    city_names = [c for c, _ in INDIAN_CITIES]
    city_probs = [p for _, p in INDIAN_CITIES]
    online_flags = ["Yes"] * india_online_needed + ["No"] * (india_remaining - india_online_needed)
    rng.shuffle(online_flags)

    for i in range(india_remaining):
        while next_id == 20747:
            next_id += 1
        city = str(rng.choice(city_names, p=city_probs))
        if city == "New Delhi":
            loc = DELHI_OTHER_LOCALITIES[int(rng.integers(0, len(DELHI_OTHER_LOCALITIES)))]
        elif city == "Gurgaon":
            loc = f"{rng.choice(['Cyber Hub', 'MG Road', 'Sector 29', 'Sohna Road', 'DLF Phase 4'])} Zone {1 + (i % 6)}"
        elif city == "Noida":
            loc = f"{rng.choice(['Sector 18', 'Sector 62', 'Sector 15', 'Indirapuram'])} Block {1 + (i % 6)}"
        elif city in {"Faridabad", "Ghaziabad"}:
            loc = f"{city} Sector {1 + (i % 8)}"
        else:
            loc = f"{city} Central"

        # Inject realistic city misspellings in ~2.5% of rows for preprocessing to clean
        raw_city = city
        if i % 97 == 0 and city == "New Delhi":
            raw_city = "New Dehli"
        elif i % 131 == 0 and city == "Kolkata":
            raw_city = "Kolkatta"
        elif i % 149 == 0 and city == "Gurgaon":
            raw_city = "Gurugram"
        elif i % 163 == 0 and city == "Bangalore":
            raw_city = "Banglore"

        has_booking = "Yes" if rng.random() < 0.14 else "No"
        base_rating = 3.7 if has_booking == "Yes" else 3.3
        rating = float(np.clip(np.round(rng.normal(base_rating, 0.55), 1), 0.0, 4.9))
        cost = float(rng.choice([250, 400, 550, 700, 1000, 1400, 2000, 3000]))
        # Keep India Restaurant (20747) as the clean elite moderately priced outlier
        if cost < 1000 and has_booking == "Yes" and online_flags[i] == "Yes" and rating > 4.0:
            rating = 3.9

        rows.append(
            {
                "RestaurantId": next_id,
                "Restaurants_name": _make_restaurant_name(rng, next_id),
                "CountryCode": 1,
                "City": raw_city,
                "Location": loc,
                "Cuisines": CUISINE_POOL_INDIA[int(rng.integers(0, len(CUISINE_POOL_INDIA)))],
                "Average_Cost_For_Two": cost,
                "Currency": "Indian Rupees(Rs.)",
                "Has_Table_Booking": has_booking,
                "Has_Online_Delivery": online_flags[i],
                "Is_Delivering_Now": "Yes" if online_flags[i] == "Yes" and rng.random() < 0.25 else "No",
                "Price_Range": 1 if cost < 450 else (2 if cost < 950 else (3 if cost < 1800 else 4)),
                "Rating": rating,
                "Votes": int(rng.integers(0, 650)),
                "Switch_to_order_menu": 0,
                "Rating_color": "Green" if rating >= 4.0 else ("Yellow" if rating >= 3.0 else "Orange"),
                "Address_Raw": f"{loc}, {raw_city}",
            }
        )
        next_id += 1

    # 5. Remaining 14 countries
    for code, count in COUNTRY_COUNTS.items():
        if code == 1:
            continue
        curr, base_cost = currency_map[code]
        country_name = dict((c, n) for c, n, _, _ in COUNTRY_TABLE)[code]
        # Only UAE (214) has online delivery: 28 / 60 = 46.67%
        uae_online = 28 if code == 214 else 0
        for i in range(count):
            while next_id == 20747:
                next_id += 1
            has_online = "Yes" if i < uae_online else "No"
            has_booking = "Yes" if rng.random() < 0.28 else "No"
            rating = float(np.clip(np.round(rng.normal(4.0, 0.35), 1), 2.8, 4.9))
            city_label = {
                216: str(rng.choice(["New York", "Chicago", "San Francisco", "Austin", "Orlando"])),
                215: str(rng.choice(["London", "Manchester", "Edinburgh", "Birmingham"])),
                214: str(rng.choice(["Dubai", "Abu Dhabi", "Sharjah"])),
                30: "Sao Paulo" if i % 15 != 0 else "São Paulo",
                208: "Istanbul" if i % 12 != 0 else "İstanbul",
            }.get(code, f"{country_name} Metro")

            rows.append(
                {
                    "RestaurantId": next_id,
                    "Restaurants_name": _make_restaurant_name(rng, next_id),
                    "CountryCode": code,
                    "City": city_label,
                    "Location": f"{city_label} District {1 + (i % 5)}",
                    "Cuisines": CUISINE_POOL_GLOBAL[int(rng.integers(0, len(CUISINE_POOL_GLOBAL)))],
                    "Average_Cost_For_Two": float(np.round(base_cost * rng.uniform(0.6, 2.0), 0)),
                    "Currency": curr,
                    "Has_Table_Booking": has_booking,
                    "Has_Online_Delivery": has_online,
                    "Is_Delivering_Now": "No",
                    "Price_Range": int(rng.choice([2, 3, 4], p=[0.4, 0.4, 0.2])),
                    "Rating": rating,
                    "Votes": int(rng.integers(25, 1100)),
                    "Switch_to_order_menu": 0,
                    "Rating_color": "Green" if rating >= 4.0 else "Yellow",
                    "Address_Raw": f"{city_label}, {country_name}",
                }
            )
            next_id += 1

    clean_df = pd.DataFrame(rows)

    # 6. Inject 145 duplicate RestaurantId records so deduplication is exercised
    dup_sample = clean_df.sample(n=145, random_state=seed).copy()
    dup_sample["Votes"] = (dup_sample["Votes"] * 0.8).astype(int)
    raw_df = pd.concat([clean_df, dup_sample], ignore_index=True)
    raw_df = raw_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    raw_path = out_path / "zomato_raw.csv"
    raw_df.to_csv(raw_path, index=False)
    return raw_path, country_path
