"""Automated Exploratory Data Analysis (EDA) and Visualization for ML-05."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ml.pipeline.preprocessing import run_preprocessing

EDA_OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"


def _apply_dark_theme() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "#0B1120",
            "axes.facecolor": "#111827",
            "axes.edgecolor": "#334155",
            "axes.labelcolor": "#E2E8F0",
            "text.color": "#F8FAFC",
            "xtick.color": "#94A3B8",
            "ytick.color": "#94A3B8",
            "grid.color": "#1E293B",
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "legend.facecolor": "#0F172A",
            "legend.edgecolor": "#334155",
        }
    )


def detect_iqr_outliers(series: pd.Series) -> Dict[str, Any]:
    """Identify outliers using the 1.5 * IQR rule."""
    clean = series.dropna()
    if clean.empty:
        return {"q1": 0.0, "q3": 0.0, "iqr": 0.0, "lower": 0.0, "upper": 0.0, "outlier_count": 0}
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = clean[(clean < lower) | (clean > upper)]
    return {
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(iqr, 2),
        "lower_bound": round(lower, 2),
        "upper_bound": round(upper, 2),
        "outlier_count": int(len(outliers)),
        "outlier_values_sample": [int(v) for v in outliers.head(10).tolist()],
    }


def run_eda(df: pd.DataFrame | None = None, output_dir: Path | None = None) -> Dict[str, Any]:
    """
    Execute EDA on the processed canteen dataset:
    - Missing values check
    - Numeric summary statistics
    - IQR outlier analysis (including surprising demand day)
    - Day-type & meal-slot seasonality
    - Stock-out censoring & FR-01 reconciliation counts
    - Generates 4 labelled PNG charts in `ml/eda/outputs/`
    """
    if df is None:
        df, _ = run_preprocessing()
    else:
        df = df.copy()

    out_dir = output_dir or EDA_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    _apply_dark_theme()

    open_df = df[~df["closure_flag"]].copy()
    origin_label = ", ".join(sorted(df["data_origin"].astype(str).unique().tolist()))

    # 1. Missing values & summary stats
    missing_values = {col: int(df[col].isna().sum()) for col in df.columns}
    numeric_cols = ["units_prepared", "units_sold", "leftover_units", "waste_pct"]
    summary_stats = (
        open_df[numeric_cols].describe().round(2).to_dict()
        if not open_df.empty
        else {}
    )

    # 2. Outliers
    outliers_sold = detect_iqr_outliers(open_df["units_sold"])
    outliers_leftover = detect_iqr_outliers(open_df["leftover_units"])

    # 3. Seasonality by day_type and meal_slot
    day_type_summary = (
        open_df.groupby("day_type")[["units_prepared", "units_sold", "leftover_units"]]
        .mean()
        .round(2)
        .to_dict(orient="index")
    )
    meal_slot_summary = (
        open_df.groupby("meal_slot")[["units_prepared", "units_sold", "leftover_units"]]
        .mean()
        .round(2)
        .to_dict(orient="index")
    )
    event_comparison = (
        open_df.groupby("event_flag")[["units_prepared", "units_sold", "leftover_units"]]
        .mean()
        .round(2)
        .to_dict(orient="index")
    )

    # 4. Item-wise summary
    item_summary = (
        open_df.groupby(["item_id", "item_name"])
        .agg(
            total_prepared=("units_prepared", "sum"),
            total_sold=("units_sold", "sum"),
            total_leftover=("leftover_units", "sum"),
            avg_waste_pct=("waste_pct", "mean"),
            censored_services=("stockout_censored", "sum"),
        )
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    # Chart 1: Daily demand trend with event & closure markers
    daily = (
        df.groupby("service_date")
        .agg(
            prepared=("units_prepared", "sum"),
            sold=("units_sold", "sum"),
            leftover=("leftover_units", "sum"),
            event_flag=("event_flag", "max"),
            closure_flag=("closure_flag", "max"),
        )
        .reset_index()
        .sort_values("service_date")
    )

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(daily["service_date"], daily["prepared"], label="Prepared", color="#38BDF8", linewidth=2.2)
    ax.plot(daily["service_date"], daily["sold"], label="Sold", color="#14B8A6", linewidth=2.2)
    ax.fill_between(
        daily["service_date"],
        daily["sold"],
        daily["prepared"],
        where=daily["prepared"] >= daily["sold"],
        color="#F59E0B",
        alpha=0.18,
        label="Leftover / Waste Gap",
    )
    ev_days = daily[daily["event_flag"] == 1]
    ax.scatter(ev_days["service_date"], ev_days["sold"], color="#F43F5E", zorder=5, s=55, label="Event Day")
    cl_days = daily[daily["closure_flag"]]
    ax.scatter(cl_days["service_date"], cl_days["sold"], color="#94A3B8", marker="x", zorder=5, s=65, label="Closure Day")
    ax.set_title(f"Daily Canteen Demand Trend & Events [{origin_label}]", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Service Date")
    ax.set_ylabel("Total Units")
    ax.grid(True)
    ax.legend(loc="upper left", ncol=3, fontsize=9)
    fig.autofmt_xdate()
    fig.tight_layout()
    chart_1 = out_dir / "01_daily_demand_trend_and_events.png"
    fig.savefig(chart_1, dpi=150)
    plt.close(fig)

    # Chart 2: Item-wise waste % and stock-out censored counts
    item_df = pd.DataFrame(item_summary)
    fig, ax1 = plt.subplots(figsize=(10, 5))
    x = np.arange(len(item_df))
    bars = ax1.bar(x - 0.18, item_df["avg_waste_pct"], width=0.36, color="#F59E0B", label="Avg Waste %")
    ax1.set_ylabel("Average Waste (%)", color="#F59E0B")
    ax1.set_xticks(x)
    ax1.set_xticklabels(item_df["item_name"], rotation=15, ha="right")
    ax1.grid(True, axis="y")

    ax2 = ax1.twinx()
    ax2.bar(x + 0.18, item_df["censored_services"], width=0.36, color="#06B6D4", label="Stock-Out Censored Services")
    ax2.set_ylabel("Stock-Out Censored Services (Count)", color="#06B6D4")
    ax1.set_title(f"Item-Wise Waste % vs Stock-Out Censoring [{origin_label}]", fontsize=13, fontweight="bold", pad=12)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=9)
    fig.tight_layout()
    chart_2 = out_dir / "02_item_waste_and_stockout_rate.png"
    fig.savefig(chart_2, dpi=150)
    plt.close(fig)

    # Chart 3: Seasonality by day_type and meal_slot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    dt_df = open_df.groupby("day_type")["units_sold"].mean().reindex(["Weekday", "Exam", "Weekend"]).dropna()
    axes[0].bar(dt_df.index, dt_df.values, color=["#06B6D4", "#A855F7", "#64748B"])
    axes[0].set_title("Avg Units Sold by Day Type", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Avg Units Sold per Service")
    axes[0].grid(True, axis="y")

    ms_df = open_df.groupby("meal_slot")[["units_prepared", "units_sold", "leftover_units"]].mean()
    ms_df.plot(kind="bar", ax=axes[1], color=["#38BDF8", "#14B8A6", "#F59E0B"])
    axes[1].set_title("Avg Quantities by Meal Slot", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Units")
    axes[1].tick_params(axis="x", rotation=0)
    axes[1].grid(True, axis="y")

    fig.suptitle(f"Seasonality Breakdown [{origin_label}]", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    chart_3 = out_dir / "03_seasonality_daytype_mealslot.png"
    fig.savefig(chart_3, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Chart 4: Outliers & FR-01 Reconciliation Status
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    axes[0].boxplot(
        [open_df[open_df["meal_slot"] == s]["units_sold"].values for s in sorted(open_df["meal_slot"].unique())],
        tick_labels=sorted(open_df["meal_slot"].unique()),
        patch_artist=True,
        boxprops=dict(facecolor="#0E7490", color="#22D3EE"),
        medianprops=dict(color="#FDE047", linewidth=2),
        whiskerprops=dict(color="#94A3B8"),
        capprops=dict(color="#94A3B8"),
        flierprops=dict(marker="o", markerfacecolor="#F43F5E", markersize=6),
    )
    axes[0].set_title("Units Sold Distribution & IQR Outliers", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Units Sold")
    axes[0].grid(True, axis="y")

    recon_counts = df["reconciliation_status"].value_counts()
    colors = ["#14B8A6" if k == "MATCHED" else "#38BDF8" if k == "DOCUMENTED_DISPOSAL" else "#F43F5E" for k in recon_counts.index]
    axes[1].bar(recon_counts.index, recon_counts.values, color=colors)
    axes[1].set_title("FR-01 Inventory Reconciliation Audit", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Record Count")
    axes[1].tick_params(axis="x", rotation=12)
    axes[1].grid(True, axis="y")

    fig.suptitle(f"Data Quality, Outliers & Reconciliation [{origin_label}]", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    chart_4 = out_dir / "04_outliers_and_reconciliation.png"
    fig.savefig(chart_4, dpi=150, bbox_inches="tight")
    plt.close(fig)

    report = {
        "data_origin": origin_label,
        "total_rows": int(len(df)),
        "open_service_rows": int(len(open_df)),
        "missing_values": missing_values,
        "summary_stats": summary_stats,
        "outliers_units_sold": outliers_sold,
        "outliers_leftover_units": outliers_leftover,
        "day_type_seasonality": day_type_summary,
        "meal_slot_seasonality": meal_slot_summary,
        "event_impact": event_comparison,
        "item_summary": item_summary,
        "reconciliation_counts": df["reconciliation_status"].value_counts().to_dict(),
        "stockout_censored_count": int(df["stockout_censored"].sum()),
        "generated_charts": [str(chart_1), str(chart_2), str(chart_3), str(chart_4)],
    }

    report_path = out_dir / "eda_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    eda_res = run_eda()
    print(f"EDA completed for {eda_res['total_rows']} rows. Charts saved to {EDA_OUTPUT_DIR}")
    print("Reconciliation counts:", eda_res["reconciliation_counts"])
    print("Stockout censored rows:", eda_res["stockout_censored_count"])
