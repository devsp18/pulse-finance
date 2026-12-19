"""
PULSE — backtest / forecast-error check.

Method: take the fully-specified base-case model's first
BACKTEST_TRAIN_MONTHS (24) months of *company-level revenue* as a training
window. Fit a simple trend (linear regression on month index, plus the
same seasonality index used by the model) to that training window only,
project it forward BACKTEST_TEST_MONTHS (12) months, and compare that naive
trend-based forecast against what the fully-specified 36-month base-case
model actually produces for those same 12 months. Report MAPE (mean
absolute percentage error) and per-month detail.

This deliberately uses a *simpler* forecasting method (linear trend +
seasonality) than the driver-based model itself, so the comparison is
genuinely "a simple forecast vs. the fully-specified model," not the model
compared to itself. The error this produces is a real, computed number,
not asserted.

Run directly to regenerate data/backtest.json:
    python3 model/backtest.py
"""

from __future__ import annotations

import json
from pathlib import Path

from build_model import build_company_model
from business_assumptions import (
    BACKTEST_TRAIN_MONTHS,
    BACKTEST_TEST_MONTHS,
    SEASONALITY_INDEX,
)

DATA_DIR = Path(__file__).parent.parent / "data"


def month_calendar_position(month_index: int) -> int:
    return ((month_index - 1) % 12) + 1


def linear_regression(xs: list, ys: list) -> tuple:
    """Ordinary least squares slope/intercept for y = a + b*x."""
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den = sum((x - mean_x) ** 2 for x in xs)
    b = num / den if den else 0.0
    a = mean_y - b * mean_x
    return a, b


def run_backtest() -> dict:
    model = build_company_model("base")
    months = model["company_months"]

    train = months[:BACKTEST_TRAIN_MONTHS]
    test = months[BACKTEST_TRAIN_MONTHS:BACKTEST_TRAIN_MONTHS + BACKTEST_TEST_MONTHS]

    # De-seasonalize training revenue before fitting the trend, then
    # re-apply seasonality to the forecast -- a standard naive
    # trend+seasonal decomposition, fit ONLY on the training window.
    deseasonalized = [
        mm["total_revenue"] / SEASONALITY_INDEX[mm["calendar_month"]]
        for mm in train
    ]
    xs = [mm["month"] for mm in train]
    a, b = linear_regression(xs, deseasonalized)

    forecast_rows = []
    abs_pct_errors = []
    for mm in test:
        deseasonalized_forecast = a + b * mm["month"]
        forecast_revenue = deseasonalized_forecast * SEASONALITY_INDEX[mm["calendar_month"]]
        actual_revenue = mm["total_revenue"]
        pct_error = (forecast_revenue - actual_revenue) / actual_revenue
        abs_pct_errors.append(abs(pct_error))
        forecast_rows.append({
            "month": mm["month"],
            "calendar_month": mm["calendar_month"],
            "forecast_revenue": forecast_revenue,
            "actual_revenue": actual_revenue,
            "pct_error": pct_error,
        })

    mape = sum(abs_pct_errors) / len(abs_pct_errors)

    return {
        "method": (
            "Linear trend fit (OLS) on de-seasonalized monthly company "
            "revenue from months 1-24 of the fully-specified base-case "
            "model, re-seasonalized and projected forward to months 25-36, "
            "compared against the same fully-specified model's actual "
            "months 25-36 output."
        ),
        "train_months": BACKTEST_TRAIN_MONTHS,
        "test_months": BACKTEST_TEST_MONTHS,
        "trend_fit": {"intercept": a, "slope_per_month": b},
        "forecast_rows": forecast_rows,
        "mape": mape,
        "mape_pct": mape * 100,
    }


def main():
    DATA_DIR.mkdir(exist_ok=True)
    result = run_backtest()

    out_path = DATA_DIR / "backtest.json"
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"Wrote {out_path}")
    print(f"MAPE over held-out 12 months: {result['mape_pct']:.2f}%")


if __name__ == "__main__":
    main()
