"""
Customer Segmentation — RFM Analysis
=====================================
Segments customers by Recency, Frequency, Monetary value.
Produces scored tiers used for targeted marketing campaigns.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime, timedelta

OUTPUT = Path(__file__).parent / "output"
OUTPUT.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
PALETTE = ["#DC2626", "#D97706", "#2563EB", "#16A34A", "#7C3AED"]


# ── Generate sample transaction data ───────────────────────
def generate_transactions(n_customers=2000, n_transactions=15000) -> pd.DataFrame:
    np.random.seed(7)
    snapshot = datetime(2024, 1, 1)

    customer_ids = np.random.choice(range(1, n_customers + 1), n_transactions)
    dates = [snapshot - timedelta(days=int(d)) for d in np.random.exponential(180, n_transactions)]
    amounts = np.random.lognormal(4.2, 0.9, n_transactions).round(2)

    return pd.DataFrame({
        "customer_id": customer_ids,
        "order_date": dates,
        "amount": amounts,
    })


# ── RFM Calculation ─────────────────────────────────────────
def compute_rfm(df: pd.DataFrame, snapshot_date: datetime) -> pd.DataFrame:
    rfm = df.groupby("customer_id").agg(
        recency=("order_date", lambda x: (snapshot_date - x.max()).days),
        frequency=("order_date", "count"),
        monetary=("amount", "sum"),
    ).reset_index()

    # Score each dimension 1–5 (5 = best)
    rfm["r_score"] = pd.qcut(rfm["recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    return rfm


# ── Segmentation ────────────────────────────────────────────
def assign_segment(score: int) -> str:
    if score >= 13:
        return "Champions"
    elif score >= 10:
        return "Loyal"
    elif score >= 7:
        return "Potential"
    elif score >= 5:
        return "At Risk"
    else:
        return "Lost"


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    return (
        rfm.groupby("segment")
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .round(1)
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )


# ── Cohort Retention ────────────────────────────────────────
def cohort_analysis(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["order_month"] = pd.to_datetime(df["order_date"]).dt.to_period("M")
    df["cohort"] = df.groupby("customer_id")["order_month"].transform("min")
    df["period"] = (df["order_month"] - df["cohort"]).apply(lambda x: x.n)

    cohort_data = (
        df.groupby(["cohort", "period"])["customer_id"]
        .nunique()
        .reset_index()
    )
    cohort_pivot = cohort_data.pivot(index="cohort", columns="period", values="customer_id")
    retention = cohort_pivot.divide(cohort_pivot[0], axis=0) * 100
    return retention.round(1)


# ── Visualize ───────────────────────────────────────────────
def plot_segments(summary: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle("Customer Segmentation — RFM", fontsize=14, fontweight="bold")

    axes[0].bar(summary["segment"], summary["customers"],
                color=PALETTE[:len(summary)])
    axes[0].set_title("Customers per Segment")
    axes[0].set_ylabel("Count")

    axes[1].pie(
        summary["total_revenue"],
        labels=summary["segment"],
        autopct="%1.1f%%",
        colors=PALETTE[:len(summary)],
        startangle=90,
    )
    axes[1].set_title("Revenue Share by Segment")

    plt.tight_layout()
    plt.savefig(OUTPUT / "segments.png", bbox_inches="tight")
    plt.close()
    print("  Saved: segments.png")


def plot_rfm_scatter(rfm: pd.DataFrame) -> None:
    seg_colors = {
        "Champions": "#16A34A", "Loyal": "#2563EB",
        "Potential": "#D97706", "At Risk": "#DC2626", "Lost": "#6B7280"
    }
    fig, ax = plt.subplots(figsize=(10, 6))
    for seg, group in rfm.groupby("segment"):
        ax.scatter(
            group["frequency"], group["monetary"],
            label=seg, alpha=0.5, s=20,
            color=seg_colors.get(seg, "#000")
        )
    ax.set_xlabel("Frequency (orders)")
    ax.set_ylabel("Monetary (total spend)")
    ax.set_title("RFM Scatter — Frequency vs Monetary", fontsize=13, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT / "rfm_scatter.png", bbox_inches="tight")
    plt.close()
    print("  Saved: rfm_scatter.png")


def plot_retention(retention: pd.DataFrame) -> None:
    plt.figure(figsize=(13, 6))
    sns.heatmap(
        retention.iloc[:12, :7],
        annot=True, fmt=".0f",
        cmap="YlOrRd_r",
        vmin=0, vmax=100,
        linewidths=0.3,
        cbar_kws={"label": "Retention %"},
    )
    plt.title("Cohort Retention Rate (%)", fontsize=13, fontweight="bold")
    plt.xlabel("Months since first purchase")
    plt.tight_layout()
    plt.savefig(OUTPUT / "cohort_retention.png", bbox_inches="tight")
    plt.close()
    print("  Saved: cohort_retention.png")


# ── Main ────────────────────────────────────────────────────
def run():
    print("Loading transactions...")
    df = generate_transactions()
    snapshot = datetime(2024, 1, 1)

    print("Computing RFM...")
    rfm = compute_rfm(df, snapshot)
    rfm["segment"] = rfm["rfm_score"].apply(assign_segment)

    summary = segment_summary(rfm)
    print(f"\n{'Segment':<12} {'Customers':>10} {'Avg Spend':>10} {'Revenue':>12}")
    print("-" * 46)
    for _, row in summary.iterrows():
        print(f"{row['segment']:<12} {row['customers']:>10,.0f} {row['avg_monetary']:>10,.0f} {row['total_revenue']:>12,.0f}")

    print("\nRunning cohort analysis...")
    retention = cohort_analysis(df)

    print("\nGenerating charts...")
    plot_segments(summary)
    plot_rfm_scatter(rfm)
    plot_retention(retention)

    print("\nExporting...")
    rfm.to_csv(OUTPUT / "rfm_scores.csv", index=False)
    summary.to_csv(OUTPUT / "segment_summary.csv", index=False)
    retention.to_csv(OUTPUT / "cohort_retention.csv")
    print("Done.")


if __name__ == "__main__":
    run()
