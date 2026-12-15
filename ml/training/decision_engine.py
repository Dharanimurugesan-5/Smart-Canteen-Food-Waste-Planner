"""Cost-Aware Preparation Recommendation & Three-Policy Scenario Simulator (FR-03, FR-04, FR-05, NFR-01)."""

from __future__ import annotations

import math
from typing import Any, Dict, List


PERISHABILITY_MAX_OVERPREP_CAP: Dict[str, float] = {
    "High": 1.12,    # Never overproduce beyond +12% over predicted demand for <=4-5h shelf life items
    "Medium": 1.25,
    "Low": 1.40,
}

POLICY_CONFIGS: Dict[str, Dict[str, Any]] = {
    "conservative": {
        "label": "Conservative Policy",
        "description": "Prioritizes minimal food waste; tolerates occasional late-service stock-outs.",
        "service_bias_z": -0.35,
        "fractile_scale": 0.78,
    },
    "balanced": {
        "label": "Balanced Policy",
        "description": "Newsvendor cost-optimal balance between unit waste cost and shortage penalty.",
        "service_bias_z": 0.0,
        "fractile_scale": 1.0,
    },
    "high_service": {
        "label": "High-Service Policy",
        "description": "Prioritizes customer availability with buffer stock within shelf-life safety limits.",
        "service_bias_z": 0.55,
        "fractile_scale": 1.15,
    },
}


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_pdf(z: float) -> float:
    return (1.0 / math.sqrt(2.0 * math.pi)) * math.exp(-0.5 * z * z)


def _norm_ppf(p: float) -> float:
    """Acklam's rational approximation for inverse standard normal CDF (0 < p < 1)."""
    p = min(max(p, 1e-4), 1.0 - 1e-4)
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00]
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (
            (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
        ) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
        (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
    )


def expected_waste_and_shortage(
    prep_qty: float,
    mean_demand: float,
    std_demand: float,
) -> Dict[str, float]:
    """
    Compute analytical expected leftover (waste) and expected lost-sales (shortage)
    under Normal(mean_demand, std_demand^2) demand uncertainty.
    """
    sigma = max(1.0, float(std_demand))
    mu = max(0.0, float(mean_demand))
    q = max(0.0, float(prep_qty))
    z = (q - mu) / sigma
    cdf_z = _norm_cdf(z)
    pdf_z = _norm_pdf(z)

    # E[(Q - D)+] = sigma * (z * Phi(z) + phi(z))
    exp_waste = max(0.0, sigma * (z * cdf_z + pdf_z))
    # E[(D - Q)+] = sigma * (phi(z) - z * (1 - Phi(z)))
    exp_shortage = max(0.0, sigma * (pdf_z - z * (1.0 - cdf_z)))
    return {
        "expected_waste_units": round(exp_waste, 2),
        "expected_shortage_units": round(exp_shortage, 2),
        "stockout_probability_pct": round((1.0 - cdf_z) * 100.0, 1),
    }


def recommend_preparation(
    predicted_demand: float,
    ci_lower: float,
    ci_upper: float,
    unit_cost: float,
    shortage_penalty: float,
    perishability: str = "Medium",
    shelf_life_hours: int = 5,
    policy: str = "balanced",
    waste_penalty: float | None = None,
    stockout_history_rate: float = 0.0,
) -> Dict[str, Any]:
    """
    Recommend safe preparation quantity for one service slot using Newsvendor economics,
    prediction uncertainty, and strict shelf-life / food-safety constraints (NFR-01).
    """
    mu = max(0.0, float(predicted_demand))
    sigma = max(2.0, (float(ci_upper) - float(ci_lower)) / 3.29)  # 90% interval ~ +/-1.645*sigma

    c_w = max(1.0, float(waste_penalty if waste_penalty is not None else unit_cost))
    c_s = max(1.0, float(shortage_penalty))

    # Critical fractile: Cs / (Cs + Cw)
    base_fractile = c_s / (c_s + c_w)
    cfg = POLICY_CONFIGS.get(policy, POLICY_CONFIGS["balanced"])

    adjusted_fractile = min(0.95, max(0.15, base_fractile * cfg["fractile_scale"]))
    z_star = _norm_ppf(adjusted_fractile) + cfg["service_bias_z"]

    raw_qty = mu + z_star * sigma

    # NFR-01: Shelf-life and perishability constraint (never optimize costs by ignoring food safety)
    perish_norm = perishability if perishability in PERISHABILITY_MAX_OVERPREP_CAP else "Medium"
    cap_mult = PERISHABILITY_MAX_OVERPREP_CAP[perish_norm]
    if int(shelf_life_hours) <= 4:
        cap_mult = min(cap_mult, 1.12)
    elif int(shelf_life_hours) <= 6:
        cap_mult = min(cap_mult, 1.25)

    max_safe_qty = max(1, int(round(mu * cap_mult)))
    min_safe_qty = max(1, int(round(max(1.0, mu * 0.70))))

    recommended_qty = int(round(min(max_safe_qty, max(min_safe_qty, raw_qty))))
    shelf_life_capped = raw_qty > max_safe_qty

    metrics = expected_waste_and_shortage(recommended_qty, mu, sigma)
    exp_waste_cost = round(metrics["expected_waste_units"] * c_w, 2)
    exp_shortage_cost = round(metrics["expected_shortage_units"] * c_s, 2)
    total_expected_cost = round(exp_waste_cost + exp_shortage_cost, 2)

    reasons: List[str] = [
        f"Forecasted demand is {mu:.1f} units (90% interval: {ci_lower:.0f}–{ci_upper:.0f}).",
        f"Cost trade-off uses waste cost ₹{c_w:.0f}/unit vs shortage penalty ₹{c_s:.0f}/unit "
        f"(critical fractile {base_fractile:.2f}).",
    ]
    if stockout_history_rate > 0.15:
        reasons.append(
            f"Historical stock-out censoring detected in {stockout_history_rate*100:.0f}% of past services; "
            "demand forecast incorporates uncensored demand adjustment (FR-03)."
        )
    if shelf_life_capped:
        reasons.append(
            f"Safety cap applied (NFR-01): {perish_norm} perishability ({shelf_life_hours}h shelf life) "
            f"limits preparation to <= {max_safe_qty} units to prevent unsafe carryover."
        )
    else:
        reasons.append(
            f"Within {perish_norm} perishability & {shelf_life_hours}h shelf-life bounds (NFR-01)."
        )

    return {
        "policy": policy,
        "policy_label": cfg["label"],
        "predicted_demand": round(mu, 2),
        "uncertainty_sigma": round(sigma, 2),
        "recommended_qty": recommended_qty,
        "raw_unconstrained_qty": int(round(max(1.0, raw_qty))),
        "shelf_life_capped": shelf_life_capped,
        "max_safe_qty": max_safe_qty,
        "critical_fractile": round(base_fractile, 3),
        "expected_waste_units": metrics["expected_waste_units"],
        "expected_shortage_units": metrics["expected_shortage_units"],
        "stockout_probability_pct": metrics["stockout_probability_pct"],
        "expected_waste_cost": exp_waste_cost,
        "expected_shortage_cost": exp_shortage_cost,
        "expected_lost_sales_cost": exp_shortage_cost,
        "total_expected_cost": total_expected_cost,
        "assumptions": {
            "waste_penalty_per_unit": c_w,
            "shortage_penalty_per_unit": c_s,
            "perishability": perish_norm,
            "shelf_life_hours": int(shelf_life_hours),
            "time_horizon": "Next single meal service",
        },
        "explanation": " ".join(reasons),
    }


def simulate_three_policies(
    predicted_demand: float,
    ci_lower: float,
    ci_upper: float,
    unit_cost: float,
    shortage_penalty: float,
    perishability: str = "Medium",
    shelf_life_hours: int = 5,
    waste_penalty: float | None = None,
    stockout_history_rate: float = 0.0,
) -> List[Dict[str, Any]]:
    """
    FR-04: Compare Conservative, Balanced, and High-Service policies side-by-side.
    """
    results: List[Dict[str, Any]] = []
    for policy_key in ["conservative", "balanced", "high_service"]:
        results.append(
            recommend_preparation(
                predicted_demand=predicted_demand,
                ci_lower=ci_lower,
                ci_upper=ci_upper,
                unit_cost=unit_cost,
                shortage_penalty=shortage_penalty,
                perishability=perishability,
                shelf_life_hours=shelf_life_hours,
                policy=policy_key,
                waste_penalty=waste_penalty,
                stockout_history_rate=stockout_history_rate,
            )
        )
    return results
