"""
Sales Performance Analysis
==========================
Full pipeline: load → clean → analyze → export
Dataset: transaction records with date, product, region, revenue
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
from pathlib import Path
from datetime import datetime, timedelta

# ── Config ─────────────────────────────────────────────────
OUTPUT = Path(__file__).parent / "output"
OUTPUT.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({"figure.dpi": 130, "font.family": "DejaVu Sans"})
COLORS = ["#2563EB", "#16A34A", "#DC2626", "#D97706", "#7C3AED"]


# ── Generate realistic sample data ─────────────────────────
def generate_data(n: int = 12000) -> pd.DataFrame:
    np.random.seed(42)
    start = datetime(2022, 1, 1)
    dates = [start + timedelta(days=int(x)) for x in np.random.uniform(0, 730, n)]

    regions = np.random.choice(
        ["North", "South", "East", "West", "Central"],
        n, p=[0.25, 0.20, 0.22, 0.18, 0.15]
    )
    categories = np.random.choice(
        ["Electronics", "Clothing", "Food", "Home", "Sports"],
        n, p=[0.30, 0.25, 0.20, 0.15, 0.10]
    )
    base_revenue = {
        "Electronics": 320, "Clothing": 85, "Food": 45,
        "Home": 140, "Sports": 95
    }
    revenue = np.array([
        max(5, np.random.normal(base_revenue[c], base_revenue[c] * 0.35))
        for c in categories
    ])

    return pd.DataFrame({
        "date": dates,
        "region": regions,
        "category": categories,
        "revenue": revenue.round(2),
        "quantity": np.random.poisson(3, n) + 1,
        "discount_pct": np.random.choice([0, 5, 10, 15, 20], n, p=[0.5, 0.2, 0.15, 0.1, 0.05]),
    })


# ── Clean ───────────────────────────────────────────────────
def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates()
    df["date"] = pd.to_datetime(df["date"])
    df["year_month"] = df["date"].dt.to_period("M")
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["weekday"] = df["date"].dt.day_name()
    df["net_revenue"] = df["revenue"] * (1 - df["discount_pct"] / 100)
    df["revenue_zscore"] = (df["revenue"] - df["revenue"].mean()) / df["revenue"].std()
    return df


# ── Analysis ────────────────────────────────────────────────
def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    m = (
        df.groupby("year_month")
        .agg(
            orders=("revenue", "count"),
            gross_revenue=("revenue", "sum"),
            net_revenue=("net_revenue", "sum"),
            avg_order=("revenue", "mean"),
        )
        .reset_index()
    )
    m["rolling_3m"] = m["net_revenue"].rolling(3).mean()
    m["mom_growth"] = m["net_revenue"].pct_change() * 100
    return m


def regional_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("region")
        .agg(
            total_revenue=("net_revenue", "sum"),
            orders=("revenue", "count"),
            avg_order=("revenue", "mean"),
            top_category=("category", lambda x: x.value_counts().index[0]),
        )
        .sort_values("total_revenue", ascending=False)
        .reset_index()
    )


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    cat = (
        df.groupby(["category", "year"])
        .agg(revenue=("net_revenue", "sum"), orders=("revenue", "count"))
        .reset_index()
    )
    cat["revenue_share"] = cat.groupby("year")["revenue"].transform(
        lambda x: x / x.sum() * 100
    )
    return cat


def detect_outliers(df: pd.DataFrame) -> pd.DataFrame:
    q1, q3 = df["revenue"].quantile([0.25, 0.75])
    iqr = q3 - q1
    mask = (df["revenue"] < q1 - 1.5 * iqr) | (df["revenue"] > q3 + 1.5 * iqr)
    return df[mask].copy()


# ── Visualize ───────────────────────────────────────────────
def plot_monthly_trend(monthly: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True)
    fig.suptitle("Monthly Sales Performance", fontsize=15, fontweight="bold", y=0.98)

    x = monthly["year_month"].astype(str)
    axes[0].bar(x, monthly["net_revenue"] / 1000, color=COLORS[0], alpha=0.7, label="Net Revenue")
    axes[0].plot(x, monthly["rolling_3m"] / 1000, color=COLORS[1], lw=2.5, label="3M Rolling Avg")
    axes[0].set_ylabel("Revenue (K)")
    axes[0].legend()
    axes[0].tick_params(axis="x", rotation=45)

    colors = [COLORS[1] if v >= 0 else COLORS[2] for v in monthly["mom_growth"].fillna(0)]
    axes[1].bar(x, monthly["mom_growth"].fillna(0), color=colors, alpha=0.8)
    axes[1].axhline(0, color="black", lw=0.8, linestyle="--")
    axes[1].set_ylabel("MoM Growth (%)")
    axes[1].tick_params(axis="x", rotation=45)

    plt.tight_layout()
    plt.savefig(OUTPUT / "monthly_trend.png", bbox_inches="tight")
    plt.close()
    print("  Saved: monthly_trend.png")


def plot_regional(regional: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle("Regional Performance", fontsize=14, fontweight="bold")

    axes[0].barh(regional["region"], regional["total_revenue"] / 1000,
                 color=COLORS[:len(regional)])
    axes[0].set_xlabel("Net Revenue (K)")
    axes[0].set_title("Revenue by Region")

    axes[1].pie(
        regional["total_revenue"],
        labels=regional["region"],
        autopct="%1.1f%%",
        colors=COLORS[:len(regional)],
        startangle=90,
    )
    axes[1].set_title("Revenue Share")

    plt.tight_layout()
    plt.savefig(OUTPUT / "regional_breakdown.png", bbox_inches="tight")
    plt.close()
    print("  Saved: regional_breakdown.png")


def plot_heatmap(df: pd.DataFrame) -> None:
    pivot = df.pivot_table(
        values="net_revenue", index="category",
        columns="month", aggfunc="sum"
    ).fillna(0)

    plt.figure(figsize=(13, 5))
    sns.heatmap(
        pivot / 1000, annot=True, fmt=".0f",
        cmap="Blues", linewidths=0.5,
        cbar_kws={"label": "Revenue (K)"}
    )
    plt.title("Revenue Heatmap — Category × Month", fontsize=13, fontweight="bold")
    plt.xlabel("Month")
    plt.tight_layout()
    plt.savefig(OUTPUT / "heatmap.png", bbox_inches="tight")
    plt.close()
    print("  Saved: heatmap.png")


# ── Main ────────────────────────────────────────────────────
def run():
    print("Loading data...")
    df = generate_data()
    df = clean(df)
    print(f"  {len(df):,} records loaded\n")

    print("Running analysis...")
    monthly = monthly_trend(df)
    regional = regional_summary(df)
    categories = category_performance(df)
    outliers = detect_outliers(df)

    print(f"  Total net revenue : ${df['net_revenue'].sum():,.0f}")
    print(f"  Total orders      : {len(df):,}")
    print(f"  Avg order value   : ${df['revenue'].mean():.2f}")
    print(f"  Outliers detected : {len(outliers)} ({len(outliers)/len(df)*100:.1f}%)")
    print(f"  Best month        : {monthly.loc[monthly['net_revenue'].idxmax(), 'year_month']}")
    print(f"  Best region       : {regional.iloc[0]['region']}\n")

    print("Generating charts...")
    plot_monthly_trend(monthly)
    plot_regional(regional)
    plot_heatmap(df)

    print("\nExporting results...")
    monthly.to_csv(OUTPUT / "monthly_summary.csv", index=False)
    regional.to_csv(OUTPUT / "regional_summary.csv", index=False)
    categories.to_csv(OUTPUT / "category_performance.csv", index=False)
    outliers.to_csv(OUTPUT / "outliers.csv", index=False)
    print("  All exports done.")
    print(f"\nFinished. Results in: {OUTPUT}")


if __name__ == "__main__":
    run()
