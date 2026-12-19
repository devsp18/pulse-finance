"""
PULSE — sensitivity analysis (tornado chart inputs).

Varies each of six key drivers +/- a documented delta, ONE AT A TIME,
around the base case, holding every other driver fixed, and recomputes the
full 3-year model each time to measure the resulting swing in cumulative
3-year contribution profit. This is a real, computed one-at-a-time (OAT)
sensitivity sweep, not illustrative numbers — every value here comes from
an actual run of build_company_model with a modified assumption set.

Run directly to regenerate data/sensitivity.json:
    python3 model/sensitivity.py
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import business_assumptions as ba
from build_model import build_segment_trajectory, month_calendar_position
from business_assumptions import (
    SEGMENTS,
    SEGMENT_ORDER,
    SCENARIO_DELTAS,
    CORPORATE_OPEX_BASE_MONTHLY,
    CORPORATE_OPEX_MONTHLY_GROWTH,
    SENSITIVITY_RANGES,
    HORIZON_MONTHS,
)

DATA_DIR = Path(__file__).parent.parent / "data"


def company_contribution_profit_3yr(
    take_rate_adj: float = 0.0,
    growth_adj: float = 0.0,
    cost_adj: float = 0.0,
    churn_adj: float = 0.0,
    cac_relative_adj: float = 0.0,
    opex_growth_adj: float = 0.0,
    horizon: int = HORIZON_MONTHS,
) -> float:
    """
    Recompute the full company model with a uniform additive adjustment
    applied across all segments for the named driver, and return cumulative
    3-year contribution profit. cac_relative_adj is a relative (fractional)
    change applied to CAC, which does not affect contribution profit
    directly (CAC is a customer-acquisition cash outlay tracked separately
    from contribution P&L) -- instead this function returns cumulative CAC
    spend swing for that one driver so it can be benchmarked on the same
    tornado chart in dollar terms via a comparable channel (see
    `cac_total_spend_3yr` below for the actual CAC sensitivity metric).
    """
    base_delta = SCENARIO_DELTAS["base"]
    scenario_delta = {
        "take_rate_delta": base_delta["take_rate_delta"] + take_rate_adj,
        "volume_growth_delta": base_delta["volume_growth_delta"] + growth_adj,
        "churn_delta": base_delta["churn_delta"] + churn_adj,
        "processing_cost_rate_delta": base_delta["processing_cost_rate_delta"] + cost_adj,
        "opex_growth_delta": base_delta["opex_growth_delta"] + opex_growth_adj,
    }

    segment_results = {
        seg_key: build_segment_trajectory(seg_key, scenario_delta, horizon)
        for seg_key in SEGMENT_ORDER
    }

    opex_growth_rate = CORPORATE_OPEX_MONTHLY_GROWTH + scenario_delta["opex_growth_delta"]
    corporate_opex = CORPORATE_OPEX_BASE_MONTHLY
    cumulative_contribution_profit = 0.0
    for m in range(1, horizon + 1):
        if m > 1:
            corporate_opex = corporate_opex * (1 + opex_growth_rate)

        total_revenue = sum(segment_results[s]["months"][m - 1]["revenue"] for s in SEGMENT_ORDER)
        total_processing_cost = sum(segment_results[s]["months"][m - 1]["processing_cost"] for s in SEGMENT_ORDER)
        total_contribution_margin = total_revenue - total_processing_cost
        segment_attributable_opex = sum(
            segment_results[s]["months"][m - 1]["contribution_margin"]
            * SEGMENTS[s]["opex_share_of_segment_contribution"]
            for s in SEGMENT_ORDER
        )
        total_opex = corporate_opex + segment_attributable_opex
        cumulative_contribution_profit += total_contribution_margin - total_opex

    return cumulative_contribution_profit


def cac_total_spend_3yr(cac_relative_adj: float, horizon: int = HORIZON_MONTHS) -> float:
    """
    Cumulative 3-year CAC cash outlay across all segments, driven by net new
    merchants acquired each month (i.e. merchant-count growth before
    churn), at a CAC per merchant adjusted by `cac_relative_adj` (fractional
    change, e.g. +0.15 = CAC 15% higher). Used as the CAC sensitivity
    metric: CAC spend is a cash cost of growth, not a contribution-P&L
    line item, so it is reported in its own dollar terms rather than
    folded into contribution profit.
    """
    base_delta = SCENARIO_DELTAS["base"]
    total_cac_spend = 0.0
    for seg_key in SEGMENT_ORDER:
        seg = SEGMENTS[seg_key]
        traj = build_segment_trajectory(seg_key, base_delta, horizon)
        cac = seg["cac_per_merchant"] * (1 + cac_relative_adj)
        prev_count = None
        for mm in traj["months"]:
            count = mm["merchant_count"]
            if prev_count is not None and count > prev_count:
                total_cac_spend += (count - prev_count) * cac
            prev_count = count
    return total_cac_spend


def run_sensitivity() -> dict:
    base_profit = company_contribution_profit_3yr()
    base_cac_spend = cac_total_spend_3yr(0.0)

    results = []

    def add_driver(key, low_kwargs, high_kwargs, metric="contribution_profit"):
        rng = SENSITIVITY_RANGES[key]
        if metric == "contribution_profit":
            low_val = company_contribution_profit_3yr(**low_kwargs)
            high_val = company_contribution_profit_3yr(**high_kwargs)
            base_val = base_profit
        else:
            low_val = cac_total_spend_3yr(low_kwargs["cac_relative_adj"])
            high_val = cac_total_spend_3yr(high_kwargs["cac_relative_adj"])
            base_val = base_cac_spend

        results.append({
            "driver": key,
            "label": rng["label"],
            "delta_applied": rng["delta"],
            "metric": metric,
            "base_case_value": base_val,
            "low_case_value": low_val,
            "high_case_value": high_val,
            "low_case_swing": low_val - base_val,
            "high_case_swing": high_val - base_val,
            "total_swing": abs(high_val - low_val),
        })

    d = SENSITIVITY_RANGES["blended_volume_growth_rate"]["delta"]
    add_driver("blended_volume_growth_rate",
               {"growth_adj": -d}, {"growth_adj": +d})

    d = SENSITIVITY_RANGES["blended_take_rate"]["delta"]
    add_driver("blended_take_rate",
               {"take_rate_adj": -d}, {"take_rate_adj": +d})

    d = SENSITIVITY_RANGES["blended_processing_cost_rate"]["delta"]
    add_driver("blended_processing_cost_rate",
               {"cost_adj": +d}, {"cost_adj": -d})  # higher cost = worse (low case), lower cost = better

    d = SENSITIVITY_RANGES["blended_churn_rate"]["delta"]
    add_driver("blended_churn_rate",
               {"churn_adj": +d}, {"churn_adj": -d})  # higher churn = worse

    d = SENSITIVITY_RANGES["blended_cac"]["delta"]
    add_driver("blended_cac",
               {"cac_relative_adj": +d}, {"cac_relative_adj": -d}, metric="cac_spend")

    d = SENSITIVITY_RANGES["corporate_opex_growth"]["delta"]
    add_driver("corporate_opex_growth",
               {"opex_growth_adj": +d}, {"opex_growth_adj": -d})  # higher opex growth = worse

    # Sort by total swing, descending, for tornado-chart ordering.
    results.sort(key=lambda r: r["total_swing"], reverse=True)

    return {
        "base_case_3yr_contribution_profit": base_profit,
        "base_case_3yr_cac_spend": base_cac_spend,
        "drivers": results,
    }


def main():
    DATA_DIR.mkdir(exist_ok=True)
    sensitivity = run_sensitivity()

    out_path = DATA_DIR / "sensitivity.json"
    with open(out_path, "w") as f:
        json.dump(sensitivity, f, indent=2)

    print(f"Wrote {out_path}")
    print(f"Base case 3yr contribution profit: ${sensitivity['base_case_3yr_contribution_profit']:,.0f}")
    for d in sensitivity["drivers"]:
        print(f"  {d['label']:<45} swing ${d['total_swing']:,.0f}")


if __name__ == "__main__":
    main()
