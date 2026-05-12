"""
Financial KPI Dashboard
========================
Automated P&L analysis, budget vs actual,
cash flow waterfall, and KPI summary export.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

OUTPUT = Path(__file__).parent / "output"
OUTPUT.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "font.family": "DejaVu Sans"})


# ── Generate P&L data ───────────────────────────────────────
def generate_pl(months: int = 24) -> pd.DataFrame:
    np.random.seed(3)
    periods = pd.period_range("2022-01", periods=months, freq="M")
    revenue = 500_000 + np.cumsum(np.random.normal(8000, 15000, months))
    cogs = revenue * np.random.uniform(0.38, 0.44, months)
    opex = revenue * np.random.uniform(0.28, 0.34, months)
    budget_revenue = revenue * np.random.uniform(0.93, 1.07, months)

    gross_profit = revenue - cogs
    ebitda = gross_profit - opex
    net_income = ebitda * np.random.uniform(0.62, 0.72, months)

    return pd.DataFrame({
        "period": periods,
        "revenue": revenue.round(0),
        "cogs": cogs.round(0),
        "gross_profit": gross_profit.round(0),
        "opex": opex.round(0),
        "ebitda": ebitda.round(0),
        "net_income": net_income.round(0),
        "budget_revenue": budget_revenue.round(0),
    })


# ── KPIs ────────────────────────────────────────────────────
def compute_kpis(df: pd.DataFrame) -> dict:
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    return {
        "Total Revenue (YTD)":    f"${df.tail(12)['revenue'].sum():,.0f}",
        "Gross Margin":           f"{latest['gross_profit'] / latest['revenue'] * 100:.1f}%",
        "EBITDA Margin":          f"{latest['ebitda'] / latest['revenue'] * 100:.1f}%",
        "Net Income (latest mo)": f"${latest['net_income']:,.0f}",
        "Revenue MoM Growth":     f"{(latest['revenue'] - prev['revenue']) / prev['revenue'] * 100:+.1f}%",
        "Budget Attainment":      f"{latest['revenue'] / latest['budget_revenue'] * 100:.1f}%",
    }


# ── Waterfall chart ─────────────────────────────────────────
def plot_waterfall(df: pd.DataFrame) -> None:
    latest = df.iloc[-1]
    labels = ["Revenue", "– COGS", "Gross Profit", "– OpEx", "EBITDA", "– Tax/Other", "Net Income"]
    values = [
        latest["revenue"],
        -latest["cogs"],
        latest["gross_profit"],
        -latest["opex"],
        latest["ebitda"],
        -(latest["ebitda"] - latest["net_income"]),
        latest["net_income"],
    ]
    running = [0]
    for v in values[:-1]:
        running.append(running[-1] + v)
    running[-1] = 0  # net income starts from 0 for clarity

    colors = ["#2563EB" if v >= 0 else "#DC2626" for v in values]
    colors[0] = "#1E40AF"
    colors[-1] = "#16A34A"

    fig, ax = plt.subplots(figsize=(12, 6))
    for i, (label, val, base) in enumerate(zip(labels, values, running)):
        ax.bar(i, abs(val) / 1000, bottom=max(base, base + val) / 1000 if val < 0 else base / 1000,
               color=colors[i], alpha=0.85, width=0.6)
        ax.text(i, (base + val / 2) / 1000, f"${val/1000:,.0f}K",
                ha="center", va="center", fontsize=8, fontweight="bold", color="white")

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15)
    ax.set_ylabel("USD (thousands)")
    ax.set_title("P&L Waterfall — Latest Month", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(OUTPUT / "waterfall.png", bbox_inches="tight")
    plt.close()
    print("  Saved: waterfall.png")


# ── Budget vs Actual ────────────────────────────────────────
def plot_budget_vs_actual(df: pd.DataFrame) -> None:
    x = df["period"].astype(str)
    fig, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True)
    fig.suptitle("Budget vs Actual Revenue", fontsize=14, fontweight="bold")

    axes[0].plot(x, df["revenue"] / 1000, label="Actual", color="#2563EB", lw=2)
    axes[0].plot(x, df["budget_revenue"] / 1000, label="Budget",
                 color="#D97706", lw=2, linestyle="--")
    axes[0].fill_between(x, df["revenue"] / 1000, df["budget_revenue"] / 1000,
                         alpha=0.15, color="#2563EB")
    axes[0].set_ylabel("Revenue (K)")
    axes[0].legend()
    axes[0].tick_params(axis="x", rotation=45)

    variance_pct = (df["revenue"] - df["budget_revenue"]) / df["budget_revenue"] * 100
    bar_colors = ["#16A34A" if v >= 0 else "#DC2626" for v in variance_pct]
    axes[1].bar(x, variance_pct, color=bar_colors, alpha=0.8)
    axes[1].axhline(0, color="black", lw=0.8, linestyle="--")
    axes[1].set_ylabel("Variance (%)")
    axes[1].tick_params(axis="x", rotation=45)

    plt.tight_layout()
    plt.savefig(OUTPUT / "budget_vs_actual.png", bbox_inches="tight")
    plt.close()
    print("  Saved: budget_vs_actual.png")


# ── Margin trends ────────────────────────────────────────────
def plot_margins(df: pd.DataFrame) -> None:
    x = df["period"].astype(str)
    gross_margin = df["gross_profit"] / df["revenue"] * 100
    ebitda_margin = df["ebitda"] / df["revenue"] * 100
    net_margin = df["net_income"] / df["revenue"] * 100

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(x, gross_margin, label="Gross Margin", color="#2563EB", lw=2)
    ax.plot(x, ebitda_margin, label="EBITDA Margin", color="#16A34A", lw=2)
    ax.plot(x, net_margin, label="Net Margin", color="#D97706", lw=2)
    ax.set_ylabel("Margin (%)")
    ax.set_title("Margin Trends", fontsize=13, fontweight="bold")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    plt.savefig(OUTPUT / "margins.png", bbox_inches="tight")
    plt.close()
    print("  Saved: margins.png")


# ── Main ────────────────────────────────────────────────────
def run():
    print("Generating financial data...")
    df = generate_pl()

    print("\nKey KPIs:")
    kpis = compute_kpis(df)
    for k, v in kpis.items():
        print(f"  {k:<30} {v}")

    print("\nGenerating charts...")
    plot_waterfall(df)
    plot_budget_vs_actual(df)
    plot_margins(df)

    print("\nExporting...")
    df.to_csv(OUTPUT / "pl_data.csv", index=False)
    pd.DataFrame(list(kpis.items()), columns=["KPI", "Value"]).to_csv(
        OUTPUT / "kpi_summary.csv", index=False
    )
    print("Done.")


if __name__ == "__main__":
    run()
