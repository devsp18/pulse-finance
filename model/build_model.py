"""
PULSE — three-year driver-based financial model.

Builds a real, computed (not hardcoded) 36-month projection of payment
volume, transaction-fee revenue, processing cost, contribution margin, and
opex for a synthetic payments business, segment by segment, under the
assumptions in business_assumptions.py. Also computes CAC/LTV by segment
and a simple merchant-count / retention trajectory per segment.

Run directly to regenerate data/model_base.json:
    python3 model/build_model.py
"""

from __future__ import annotations

import json
from pathlib import Path

from business_assumptions import (
    SEGMENTS,
    SEGMENT_ORDER,
    SEASONALITY_INDEX,
    CORPORATE_OPEX_BASE_MONTHLY,
    CORPORATE_OPEX_MONTHLY_GROWTH,
    SCENARIO_DELTAS,
    HORIZON_MONTHS,
)

DATA_DIR = Path(__file__).parent.parent / "data"


def month_calendar_position(month_index: int) -> int:
    """1-based month index (1..36) -> calendar month 1..12."""
    return ((month_index - 1) % 12) + 1


def build_segment_trajectory(segment_key: str, scenario_delta: dict, horizon: int = HORIZON_MONTHS) -> dict:
    """
    Compute a single segment's month-by-month volume, revenue, processing
    cost, contribution margin, merchant count, and churn-driven attrition
    for `horizon` months, applying the given scenario deltas to the
    segment's base-case rates.
    """
    seg = SEGMENTS[segment_key]

    take_rate = seg["take_rate"] + scenario_delta["take_rate_delta"]
    processing_cost_rate = seg["processing_cost_rate"] + scenario_delta["processing_cost_rate_delta"]
    growth_rate = seg["monthly_volume_growth_rate"] + scenario_delta["volume_growth_delta"]
    churn_rate = max(0.0, seg["monthly_merchant_churn_rate"] + scenario_delta["churn_delta"])

    volume = seg["starting_monthly_volume"]
    merchant_count = seg["starting_monthly_volume"] / seg["avg_monthly_volume_per_merchant"]

    months = []
    for m in range(1, horizon + 1):
        if m > 1:
            # Net volume evolves as: existing base grows, then a fraction
            # churns out. Applied in that order each month.
            volume = volume * (1 + growth_rate)
            volume = volume * (1 - churn_rate)
            merchant_count = merchant_count * (1 + growth_rate) * (1 - churn_rate)

        seasonal = SEASONALITY_INDEX[month_calendar_position(m)]
        seasonal_volume = volume * seasonal

        revenue = seasonal_volume * take_rate
        processing_cost = seasonal_volume * processing_cost_rate
        contribution_margin = revenue - processing_cost

        months.append({
            "month": m,
            "calendar_month": month_calendar_position(m),
            "volume": seasonal_volume,
            "merchant_count": merchant_count,
            "revenue": revenue,
            "processing_cost": processing_cost,
            "contribution_margin": contribution_margin,
            "contribution_margin_pct": contribution_margin / revenue if revenue else 0.0,
        })

    return {
        "segment": segment_key,
        "label": seg["label"],
        "take_rate": take_rate,
        "processing_cost_rate": processing_cost_rate,
        "volume_growth_rate": growth_rate,
        "churn_rate": churn_rate,
        "cac_per_merchant": seg["cac_per_merchant"],
        "avg_monthly_volume_per_merchant": seg["avg_monthly_volume_per_merchant"],
        "opex_share_of_segment_contribution": seg["opex_share_of_segment_contribution"],
        "months": months,
    }


def compute_ltv(segment_result: dict) -> dict:
    """
    Simple, clearly-stated LTV approximation:
        LTV = (avg monthly contribution margin per merchant) / monthly churn rate
    This is the standard "contribution-margin-per-customer / churn" LTV
    approximation used widely in SaaS/payments FP&A; it assumes a stationary
    per-merchant contribution margin and churn rate, which is an
    approximation, not an exact discounted-cash-flow calculation. Stated as
    an assumption of the LTV methodology, not a precise forecast.
    """
    seg_key = segment_result["segment"]
    seg = SEGMENTS[seg_key]
    take_rate = segment_result["take_rate"]
    processing_cost_rate = segment_result["processing_cost_rate"]
    churn_rate = segment_result["churn_rate"]

    avg_monthly_contribution_per_merchant = (
        seg["avg_monthly_volume_per_merchant"] * (take_rate - processing_cost_rate)
    )
    ltv = avg_monthly_contribution_per_merchant / churn_rate if churn_rate > 0 else float("inf")
    cac = seg["cac_per_merchant"]
    ltv_to_cac = ltv / cac if cac else float("inf")
    payback_months = cac / avg_monthly_contribution_per_merchant if avg_monthly_contribution_per_merchant > 0 else float("inf")

    return {
        "segment": seg_key,
        "label": seg["label"],
        "avg_monthly_contribution_per_merchant": avg_monthly_contribution_per_merchant,
        "monthly_churn_rate": churn_rate,
        "ltv": ltv,
        "cac": cac,
        "ltv_to_cac_ratio": ltv_to_cac,
        "cac_payback_months": payback_months,
    }


def build_company_model(scenario_name: str, horizon: int = HORIZON_MONTHS) -> dict:
    """Build the full 3-year, all-segment model for one named scenario."""
    scenario_delta = SCENARIO_DELTAS[scenario_name]
    opex_growth_rate = CORPORATE_OPEX_MONTHLY_GROWTH + scenario_delta["opex_growth_delta"]

    segment_results = {
        seg_key: build_segment_trajectory(seg_key, scenario_delta, horizon)
        for seg_key in SEGMENT_ORDER
    }

    ltv_results = {seg_key: compute_ltv(segment_results[seg_key]) for seg_key in SEGMENT_ORDER}

    company_months = []
    corporate_opex = CORPORATE_OPEX_BASE_MONTHLY
    for m in range(1, horizon + 1):
        if m > 1:
            corporate_opex = corporate_opex * (1 + opex_growth_rate)

        total_volume = sum(segment_results[s]["months"][m - 1]["volume"] for s in SEGMENT_ORDER)
        total_revenue = sum(segment_results[s]["months"][m - 1]["revenue"] for s in SEGMENT_ORDER)
        total_processing_cost = sum(segment_results[s]["months"][m - 1]["processing_cost"] for s in SEGMENT_ORDER)
        total_contribution_margin = total_revenue - total_processing_cost

        segment_attributable_opex = sum(
            segment_results[s]["months"][m - 1]["contribution_margin"]
            * segment_results[s]["opex_share_of_segment_contribution"]
            for s in SEGMENT_ORDER
        )
        total_opex = corporate_opex + segment_attributable_opex
        contribution_profit = total_contribution_margin - total_opex

        company_months.append({
            "month": m,
            "calendar_month": month_calendar_position(m),
            "total_volume": total_volume,
            "total_revenue": total_revenue,
            "total_processing_cost": total_processing_cost,
            "total_contribution_margin": total_contribution_margin,
            "contribution_margin_pct": total_contribution_margin / total_revenue if total_revenue else 0.0,
            "corporate_opex": corporate_opex,
            "segment_attributable_opex": segment_attributable_opex,
            "total_opex": total_opex,
            "contribution_profit": contribution_profit,
        })

    return {
        "scenario": scenario_name,
        "scenario_description": scenario_delta["description"],
        "horizon_months": horizon,
        "segments": segment_results,
        "ltv": ltv_results,
        "company_months": company_months,
    }


def summarize_annual(company_months: list) -> list:
    """Roll monthly company figures up into year 1 / 2 / 3 totals."""
    years = []
    for year_idx in range(3):
        slice_months = company_months[year_idx * 12:(year_idx + 1) * 12]
        if not slice_months:
            continue
        years.append({
            "year": year_idx + 1,
            "total_volume": sum(m["total_volume"] for m in slice_months),
            "total_revenue": sum(m["total_revenue"] for m in slice_months),
            "total_processing_cost": sum(m["total_processing_cost"] for m in slice_months),
            "total_contribution_margin": sum(m["total_contribution_margin"] for m in slice_months),
            "total_opex": sum(m["total_opex"] for m in slice_months),
            "contribution_profit": sum(m["contribution_profit"] for m in slice_months),
        })
    return years


def main():
    DATA_DIR.mkdir(exist_ok=True)
    model = build_company_model("base")
    model["annual_summary"] = summarize_annual(model["company_months"])

    out_path = DATA_DIR / "model_base.json"
    with open(out_path, "w") as f:
        json.dump(model, f, indent=2)

    print(f"Wrote {out_path}")
    print(f"Year 1 revenue: ${model['annual_summary'][0]['total_revenue']:,.0f}")
    print(f"Year 3 revenue: ${model['annual_summary'][2]['total_revenue']:,.0f}")
    print(f"Year 1 contribution profit: ${model['annual_summary'][0]['contribution_profit']:,.0f}")
    print(f"Year 3 contribution profit: ${model['annual_summary'][2]['contribution_profit']:,.0f}")


if __name__ == "__main__":
    main()
