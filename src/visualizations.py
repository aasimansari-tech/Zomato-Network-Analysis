"""Publication-grade static chart exports for Zomato Network Analysis."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from src.analytics import NetworkInsights


ZOMATO_RED = "#E23744"
DARK_BG = "#0E1117"
CARD_BG = "#161B22"
TEXT_COLOR = "#F0F6FC"
MUTED_TEXT = "#8B949E"


def _apply_dark_style() -> None:
    sns.set_theme(style="darkgrid")
    plt.rcParams.update(
        {
            "figure.facecolor": DARK_BG,
            "axes.facecolor": CARD_BG,
            "axes.edgecolor": "#30363D",
            "axes.labelcolor": TEXT_COLOR,
            "xtick.color": MUTED_TEXT,
            "ytick.color": MUTED_TEXT,
            "text.color": TEXT_COLOR,
            "grid.color": "#21262D",
            "font.sans-serif": ["DejaVu Sans", "Arial"],
        }
    )


def export_static_charts(insights: NetworkInsights, charts_dir: str | Path) -> list[Path]:
    """Generate and save 4 high-DPI analytical charts to ``charts_dir``."""
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _apply_dark_style()
    saved: list[Path] = []

    # 1. Global Footprint & Delivery Penetration
    fig, ax = plt.subplots(figsize=(10, 5.5))
    top_countries = insights.global_footprint.head(8).sort_values("Restaurant_Count")
    colors = [ZOMATO_RED if c == "India" else "#58A6FF" for c in top_countries["Country_Name"]]
    bars = ax.barh(top_countries["Country_Name"], top_countries["Restaurant_Count"], color=colors)
    ax.set_title("Global Restaurant Footprint (Top 8 Markets)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Active Restaurant Listings")
    for bar, pct in zip(bars, top_countries["Footprint_Pct"]):
        ax.text(
            bar.get_width() + 60,
            bar.get_y() + bar.get_height() / 2,
            f"{int(bar.get_width()):,} ({pct:.2f}%)",
            va="center",
            fontsize=9.5,
            color=TEXT_COLOR,
        )
    ax.set_xlim(0, top_countries["Restaurant_Count"].max() * 1.22)
    p1 = out_dir / "01_global_footprint.png"
    fig.tight_layout()
    fig.savefig(p1, dpi=180)
    plt.close(fig)
    saved.append(p1)

    # 2. Delhi NCR Micro-Market Density
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ncr = insights.delhi_ncr_markets.head(10).sort_values("Active_Listings")
    ncr_colors = [
        ZOMATO_RED if loc in {"Connaught Place", "Rajouri Garden", "Shahdara"} else "#3FB950"
        for loc in ncr["Location"]
    ]
    bars = ax.barh(ncr["Location"], ncr["Active_Listings"], color=ncr_colors)
    ax.set_title("Delhi NCR Micro-Market Concentration (Top 10 Hubs)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Active Listings")
    for bar in bars:
        ax.text(
            bar.get_width() + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{int(bar.get_width())}",
            va="center",
            fontsize=9.5,
            color=TEXT_COLOR,
        )
    ax.set_xlim(0, ncr["Active_Listings"].max() * 1.15)
    p2 = out_dir / "02_delhi_ncr_density.png"
    fig.tight_layout()
    fig.savefig(p2, dpi=180)
    plt.close(fig)
    saved.append(p2)

    # 3. Connaught Place Table Booking Rating Premium
    fig, ax = plt.subplots(figsize=(8, 5))
    premium = insights.connaught_place_booking_premium.copy()
    premium["Label"] = premium["Has_Table_Booking"].map(
        {"Yes": "Table Booking Enabled (54)", "No": "No Table Booking (68)"}
    )
    bars = ax.bar(premium["Label"], premium["Avg_Rating"], color=[ZOMATO_RED, "#6E7681"], width=0.5)
    ax.set_ylim(0, 5.0)
    ax.set_title("Connaught Place: Reservation Infrastructure Rating Premium", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Average User Rating (out of 5.0)")
    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            f"{bar.get_height():.1f} / 5.0",
            ha="center",
            fontsize=11,
            fontweight="bold",
            color=TEXT_COLOR,
        )
    p3 = out_dir / "03_booking_rating_premium.png"
    fig.tight_layout()
    fig.savefig(p3, dpi=180)
    plt.close(fig)
    saved.append(p3)

    # 4. Connaught Place Cuisine Dominance
    fig, ax = plt.subplots(figsize=(10, 5.5))
    cuisines = insights.connaught_place_cuisines.head(8).sort_values("Restaurant_Mentions")
    c_colors = [ZOMATO_RED if c == "North Indian" else "#D29922" for c in cuisines["Cuisine"]]
    ax.barh(cuisines["Cuisine"], cuisines["Restaurant_Mentions"], color=c_colors)
    ax.set_title("Connaught Place: Top Culinary Offerings", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Venue Mentions")
    p4 = out_dir / "04_connaught_place_cuisines.png"
    fig.tight_layout()
    fig.savefig(p4, dpi=180)
    plt.close(fig)
    saved.append(p4)

    return saved
