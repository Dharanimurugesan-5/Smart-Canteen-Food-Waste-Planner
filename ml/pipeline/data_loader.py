"""Data Loader, Kaggle CSV Schema Inspector, and Clearly Labelled Synthetic Generator."""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

REQUIRED_FIELDS: List[str] = [
    "service_date",
    "meal_slot",
    "item_id",
    "units_prepared",
    "units_sold",
    "leftover_units",
    "price_band",
    "event_flag",
    "day_type",
]

DEFAULT_SYNTHETIC_MENU: List[Dict[str, Any]] = [
    {
        "item_id": "ITEM-01",
        "item_name": "Masala Veg Thali",
        "category": "Main Meal",
        "unit_cost": 42.0,
        "selling_price": 75.0,
        "price_band": "Standard",
        "perishability": "High",
        "shelf_life_hours": 4,
        "base_lunch": 115,
        "base_snacks": 28,
    },
    {
        "item_id": "ITEM-02",
        "item_name": "Paneer Biryani Bowl",
        "category": "Main Meal",
        "unit_cost": 58.0,
        "selling_price": 110.0,
        "price_band": "Premium",
        "perishability": "High",
        "shelf_life_hours": 4,
        "base_lunch": 88,
        "base_snacks": 22,
    },
    {
        "item_id": "ITEM-03",
        "item_name": "Samosa & Chutney (2pc)",
        "category": "Snacks",
        "unit_cost": 12.0,
        "selling_price": 25.0,
        "price_band": "Budget",
        "perishability": "Medium",
        "shelf_life_hours": 6,
        "base_lunch": 65,
        "base_snacks": 130,
    },
    {
        "item_id": "ITEM-04",
        "item_name": "Curd Rice & Pickle",
        "category": "Main Meal",
        "unit_cost": 26.0,
        "selling_price": 50.0,
        "price_band": "Budget",
        "perishability": "High",
        "shelf_life_hours": 5,
        "base_lunch": 76,
        "base_snacks": 18,
    },
    {
        "item_id": "ITEM-05",
        "item_name": "Grilled Sandwich Combo",
        "category": "Fast Food",
        "unit_cost": 35.0,
        "selling_price": 70.0,
        "price_band": "Standard",
        "perishability": "Medium",
        "shelf_life_hours": 6,
        "base_lunch": 54,
        "base_snacks": 92,
    },
]


def inspect_raw_dataset(
    csv_path: str | Path,
    column_mapping: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Analyze an external Kaggle or canteen CSV file BEFORE integrating it.
    Reports actual columns, row count, null counts, and any missing official ML-05 fields.
    Does not modify the raw CSV.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset file not found: {path}")

    df = pd.read_csv(path)
    mapping = column_mapping or {}
    mapped_targets = set(mapping.values())
    actual_columns = list(df.columns)

    effective_columns = set(actual_columns) | mapped_targets
    missing_fields = [f for f in REQUIRED_FIELDS if f not in effective_columns]
    present_fields = [f for f in REQUIRED_FIELDS if f in effective_columns]

    null_counts = {col: int(df[col].isna().sum()) for col in actual_columns}
    dtypes = {col: str(df[col].dtype) for col in actual_columns}

    supplementary_plan = []
    if "units_prepared" in missing_fields:
        supplementary_plan.append(
            "units_prepared missing: must obtain daily kitchen preparation logs (cannot fabricate)."
        )
    if "leftover_units" in missing_fields:
        supplementary_plan.append(
            "leftover_units missing: record end-of-service leftover counts or mark reconciliation as pending."
        )
    if "event_flag" in missing_fields or "day_type" in missing_fields:
        supplementary_plan.append(
            "event_flag/day_type missing: enrich via campus academic calendar & canteen events table."
        )
    if "price_band" in missing_fields:
        supplementary_plan.append(
            "price_band missing: derive deterministically from menu selling price bands (Budget/Standard/Premium)."
        )
    if "meal_slot" in missing_fields:
        supplementary_plan.append(
            "meal_slot missing: map transaction timestamps into Breakfast/Lunch/Snacks/Dinner slots."
        )

    return {
        "file_path": str(path),
        "row_count": int(len(df)),
        "column_count": int(len(actual_columns)),
        "actual_columns": actual_columns,
        "dtypes": dtypes,
        "null_counts": null_counts,
        "present_required_fields": present_fields,
        "missing_required_fields": missing_fields,
        "is_schema_complete": len(missing_fields) == 0,
        "meets_minimum_60_records": len(df) >= 60,
        "supplementary_data_plan": supplementary_plan,
        "sample_rows": df.head(3).fillna("").to_dict(orient="records"),
    }


def load_raw_dataset(
    csv_path: str | Path,
    column_mapping: Optional[Dict[str, str]] = None,
    data_origin: str = "KAGGLE_OR_CANTEEN_CSV",
) -> pd.DataFrame:
    """
    Load an external CSV safely without mutating the original file, apply an explicit
    column mapping if provided, verify required schema fields, and tag `data_origin`.
    """
    path = Path(csv_path)
    report = inspect_raw_dataset(path, column_mapping=column_mapping)
    if not report["is_schema_complete"]:
        raise ValueError(
            "Dataset is missing required ML-05 fields: "
            f"{report['missing_required_fields']}. "
            f"Supplementary plan: {report['supplementary_data_plan']}"
        )

    df = pd.read_csv(path)
    if column_mapping:
        df = df.rename(columns=column_mapping)

    df["data_origin"] = data_origin
    df["is_synthetic"] = False
    return df


def generate_synthetic_dataset(
    output_path: Optional[str | Path] = None,
    num_days: int = 49,
    seed: int = 42,
) -> Path:
    """
    Generate a transparent, clearly labelled SYNTHETIC canteen dataset (>= 60 records)
    for prototyping and validation when real Kaggle/canteen observations are not yet supplied.

    All rows are explicitly tagged `data_origin = 'SYNTHETIC'` and `is_synthetic = True`.
    Never present these records as actual observed canteen data.
    """
    rng = np.random.default_rng(seed)
    SYNTHETIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    target_path = (
        Path(output_path)
        if output_path is not None
        else SYNTHETIC_DATA_DIR / "synthetic_canteen_demand.csv"
    )
    target_path.parent.mkdir(parents=True, exist_ok=True)

    start_date = date(2026, 10, 1)
    closure_dates = {date(2026, 10, 14), date(2026, 10, 28)}  # 2 unusual closure days (NFR-03)
    event_dates = {
        date(2026, 10, 8),
        date(2026, 10, 9),
        date(2026, 10, 22),
        date(2026, 11, 2),
    }
    exam_dates = {date(2026, 10, 19) + timedelta(days=i) for i in range(5)}
    surprising_demand_date = date(2026, 10, 29)  # Documented surprise spike day (SRS Sec 08)

    rows: List[Dict[str, Any]] = []
    meal_slots = ["Lunch", "Snacks"]

    for day_idx in range(num_days):
        current_date = start_date + timedelta(days=day_idx)
        weekday = current_date.weekday()  # 0=Mon .. 6=Sun
        is_closed = current_date in closure_dates
        event_flag = 1 if current_date in event_dates else 0

        if is_closed:
            day_type = "Holiday"
        elif current_date in exam_dates:
            day_type = "Exam"
        elif weekday >= 5:
            day_type = "Weekend"
        else:
            day_type = "Weekday"

        day_multiplier = {
            "Weekday": 1.0,
            "Weekend": 0.58,
            "Exam": 1.18,
            "Holiday": 0.0,
        }[day_type]
        event_multiplier = 1.32 if event_flag == 1 else 1.0
        surprise_multiplier = 1.48 if current_date == surprising_demand_date else 1.0
        weekly_trend = 1.0 + 0.004 * day_idx

        for item in DEFAULT_SYNTHETIC_MENU:
            for slot in meal_slots:
                base_demand = item["base_lunch"] if slot == "Lunch" else item["base_snacks"]

                if is_closed:
                    units_prepared = 0
                    units_sold = 0
                    leftover_units = 0
                    other_disposal_units = 0
                    latent_demand = 0
                    stockout_censored = False
                else:
                    mean_demand = (
                        base_demand
                        * day_multiplier
                        * event_multiplier
                        * surprise_multiplier
                        * weekly_trend
                    )
                    latent_demand = max(
                        2,
                        int(round(rng.normal(mean_demand, max(3.0, mean_demand * 0.12)))),
                    )
                    # Kitchen manager's heuristic preparation (lags behind events/surprises slightly)
                    heuristic_prep = max(
                        5,
                        int(
                            round(
                                base_demand
                                * day_multiplier
                                * (1.16 if event_flag == 1 else 1.0)
                                * weekly_trend
                                * rng.uniform(0.94, 1.24)
                            )
                        ),
                    )
                    units_prepared = heuristic_prep
                    units_sold = min(units_prepared, latent_demand)
                    leftover_units = max(0, units_prepared - units_sold)
                    other_disposal_units = 0
                    stockout_censored = bool(latent_demand >= units_prepared and leftover_units == 0)

                    # Inject 2 documented staff/quality disposal cases for FR-01 testing
                    if (
                        current_date in {date(2026, 10, 12), date(2026, 10, 25)}
                        and item["item_id"] == "ITEM-01"
                        and slot == "Lunch"
                    ):
                        if leftover_units >= 2:
                            other_disposal_units = 2
                            leftover_units -= 2
                        else:
                            units_prepared += 2
                            other_disposal_units = 2

                    # Inject 2 undocumented reconciliation mismatches for FR-01 alert testing
                    if (
                        current_date in {date(2026, 10, 21), date(2026, 10, 30)}
                        and item["item_id"] == "ITEM-03"
                        and slot == "Snacks"
                    ):
                        units_prepared += 4  # Undocumented gap -> triggers FR-01 mismatch

                rows.append(
                    {
                        "service_date": current_date.isoformat(),
                        "meal_slot": slot,
                        "item_id": item["item_id"],
                        "item_name": item["item_name"],
                        "category": item["category"],
                        "unit_cost": item["unit_cost"],
                        "selling_price": item["selling_price"],
                        "price_band": item["price_band"],
                        "perishability": item["perishability"],
                        "shelf_life_hours": item["shelf_life_hours"],
                        "event_flag": event_flag,
                        "day_type": day_type,
                        "closure_flag": is_closed,
                        "units_prepared": int(units_prepared),
                        "units_sold": int(units_sold),
                        "leftover_units": int(leftover_units),
                        "other_disposal_units": int(other_disposal_units),
                        "stockout_censored": stockout_censored,
                        "latent_demand_synthetic_only": int(latent_demand),
                        "data_origin": "SYNTHETIC",
                        "is_synthetic": True,
                    }
                )

    df = pd.DataFrame(rows)
    df.to_csv(target_path, index=False)

    meta = {
        "data_origin": "SYNTHETIC",
        "warning": (
            "SYNTHETIC DATASET FOR DEVELOPMENT AND TESTING ONLY. "
            "Never present these rows as actual observed canteen data."
        ),
        "record_count": int(len(df)),
        "date_range": [
            start_date.isoformat(),
            (start_date + timedelta(days=num_days - 1)).isoformat(),
        ],
        "seed": seed,
        "closure_dates": sorted([d.isoformat() for d in closure_dates]),
        "event_dates": sorted([d.isoformat() for d in event_dates]),
        "surprising_demand_date": surprising_demand_date.isoformat(),
        "items": [item["item_id"] for item in DEFAULT_SYNTHETIC_MENU],
    }
    meta_path = target_path.with_suffix(".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return target_path


def load_active_dataset(
    raw_csv_path: Optional[str | Path] = None,
    column_mapping: Optional[Dict[str, str]] = None,
) -> pd.DataFrame:
    """
    Load an explicitly provided raw CSV if present; otherwise load (or generate)
    the clearly labelled SYNTHETIC baseline dataset.
    """
    if raw_csv_path is not None:
        return load_raw_dataset(raw_csv_path, column_mapping=column_mapping)

    synthetic_path = SYNTHETIC_DATA_DIR / "synthetic_canteen_demand.csv"
    if not synthetic_path.exists():
        generate_synthetic_dataset(synthetic_path)
    df = pd.read_csv(synthetic_path)
    df["data_origin"] = "SYNTHETIC"
    df["is_synthetic"] = True
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="ML-05 Data Loader & Raw CSV Inspector")
    parser.add_argument("--inspect", type=str, help="Path to raw Kaggle/canteen CSV to inspect")
    parser.add_argument(
        "--generate-synthetic",
        action="store_true",
        help="Generate clearly labelled SYNTHETIC dataset (>= 60 records)",
    )
    parser.add_argument("--days", type=int, default=49, help="Days to generate for synthetic data")
    args = parser.parse_args()

    if args.inspect:
        report = inspect_raw_dataset(args.inspect)
        print(json.dumps(report, indent=2))
    elif args.generate_synthetic:
        path = generate_synthetic_dataset(num_days=args.days)
        print(f"Generated SYNTHETIC dataset at: {path}")
    else:
        df = load_active_dataset()
        print(
            f"Loaded {len(df)} records (data_origin={df['data_origin'].unique().tolist()})."
        )


if __name__ == "__main__":
    main()
