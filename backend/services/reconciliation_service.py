"""Inventory Reconciliation (FR-01) & Stock-Out Censoring (FR-03) Service."""

from __future__ import annotations

from typing import Any, Dict

from ml.pipeline.preprocessing import check_reconciliation


def evaluate_inventory_entry(
    units_prepared: int,
    units_sold: int,
    leftover_units: int,
    other_disposal_units: int = 0,
    is_closed: bool = False,
) -> Dict[str, Any]:
    """
    Compute FR-01 reconciliation status/diff, FR-03 stock-out censoring flag,
    and conservative unconstrained demand estimate.
    """
    recon = check_reconciliation(
        units_prepared=units_prepared,
        units_sold=units_sold,
        leftover_units=leftover_units,
        other_disposal_units=other_disposal_units,
    )

    stockout_censored = (
        (not is_closed)
        and (units_prepared > 0)
        and (units_sold >= units_prepared)
        and (leftover_units == 0)
    )

    estimated_unconstrained = float(units_sold)
    if stockout_censored:
        estimated_unconstrained = float(round(units_sold * 1.18))

    return {
        **recon,
        "stockout_censored": stockout_censored,
        "estimated_unconstrained_demand": estimated_unconstrained,
    }
