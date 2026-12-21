"""36-month x 4-segment driver-based engine.

run_model(inputs) returns a ModelResult with:
    - segment_monthly: one row per (month, segment)
    - consolidated_monthly: one row per month, plus fixed opex and operating profit
    - annual: fiscal-year totals by segment and consolidated
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from model import formulas as f
from model.drivers import ModelInputs, SegmentDrivers

FLOW_COLUMNS = [
    "transactions",
    "tpv",
    "revenue",
    "processing_cost",
    "fraud_loss",
    "servicing_cost",
    "contribution_profit",
]


@dataclass(frozen=True)
class ModelResult:
    inputs: ModelInputs
    segment_monthly: pd.DataFrame
    consolidated_monthly: pd.DataFrame
    annual: pd.DataFrame

    @property
    def total_revenue(self) -> float:
        return float(self.consolidated_monthly["revenue"].sum())

    @property
    def total_contribution_profit(self) -> float:
        return float(self.consolidated_monthly["contribution_profit"].sum())

    def fiscal_year(self, year_index: int) -> pd.Series:
        """Consolidated totals for FY1, FY2 or FY3 (1-based)."""
        return self.annual.query("segment == 'total'").iloc[year_index - 1]


def _periods(inputs: ModelInputs) -> pd.DatetimeIndex:
    return pd.date_range(inputs.start_date, periods=inputs.horizon_months, freq="MS")


def run_segment(seg: SegmentDrivers, inputs: ModelInputs) -> pd.DataFrame:
    lv, g, n = inputs.levers, inputs.globals, inputs.horizon_months
    periods = _periods(inputs)

    churn = f.effective_churn(seg.monthly_churn, lv.churn_mult, lv.price_mult, g.churn_price_elasticity)
    merchants = f.merchants_path(seg.starting_merchants, seg.gross_adds_per_month * lv.gross_adds_mult, churn, n)

    season = np.array([g.seasonality[p.month - 1] for p in periods])
    txn_per_merchant = f.compound_path(seg.txns_per_merchant, seg.txn_growth_monthly + lv.txn_growth_add, n)
    transactions = merchants * txn_per_merchant * season

    atv = f.compound_path(seg.avg_txn_value * lv.atv_mult, f.annual_to_monthly(seg.atv_growth_annual), n)
    tpv = f.payment_volume(transactions, atv)

    rev = f.revenue(tpv, transactions, seg.take_rate_pct * lv.price_mult, seg.fee_per_txn * lv.price_mult)
    proc = f.processing_cost(
        tpv,
        transactions,
        seg.processing_cost_pct * lv.processing_cost_mult,
        seg.processing_cost_per_txn * lv.processing_cost_mult,
    )
    fraud = f.fraud_loss(tpv, seg.fraud_loss_rate * lv.fraud_mult)
    serv = f.servicing_cost(merchants, seg.servicing_cost_per_merchant)
    cp = f.contribution_profit(rev, proc, fraud, serv)

    return pd.DataFrame(
        {
            "period": periods,
            "month_index": np.arange(1, n + 1),
            "fiscal_year": (np.arange(n) // 12) + 1,
            "segment": seg.key,
            "merchants": merchants,
            "avg_txn_value": atv,
            "transactions": transactions,
            "tpv": tpv,
            "revenue": rev,
            "processing_cost": proc,
            "fraud_loss": fraud,
            "servicing_cost": serv,
            "contribution_profit": cp,
        }
    )


def _fixed_opex(inputs: ModelInputs) -> np.ndarray:
    g = inputs.globals
    years = np.arange(inputs.horizon_months) // 12
    return g.fixed_opex_monthly * (1.0 + g.fixed_opex_growth_annual) ** years


def run_model(inputs: ModelInputs | None = None) -> ModelResult:
    inputs = inputs or ModelInputs()
    seg_df = pd.concat([run_segment(s, inputs) for s in inputs.segments], ignore_index=True)

    cons = (
        seg_df.groupby(["period", "month_index", "fiscal_year"], as_index=False)[["merchants", *FLOW_COLUMNS]]
        .sum()
        .sort_values("month_index", ignore_index=True)
    )
    cons["fixed_opex"] = _fixed_opex(inputs)
    cons["operating_profit"] = cons["contribution_profit"] - cons["fixed_opex"]
    cons["contribution_margin"] = f.margin(cons["contribution_profit"], cons["revenue"])
    cons["take_rate_effective"] = f.margin(cons["revenue"], cons["tpv"])

    seg_df["contribution_margin"] = f.margin(seg_df["contribution_profit"], seg_df["revenue"])

    annual = _annual(seg_df, cons)
    return ModelResult(inputs=inputs, segment_monthly=seg_df, consolidated_monthly=cons, annual=annual)


def _annual(seg_df: pd.DataFrame, cons: pd.DataFrame) -> pd.DataFrame:
    by_seg = seg_df.groupby(["fiscal_year", "segment"], as_index=False)[FLOW_COLUMNS].sum()
    end_merchants = seg_df[seg_df["month_index"] % 12 == 0][["fiscal_year", "segment", "merchants"]]
    by_seg = by_seg.merge(end_merchants, on=["fiscal_year", "segment"])
    by_seg["fixed_opex"] = np.nan
    by_seg["operating_profit"] = np.nan

    tot = cons.groupby("fiscal_year", as_index=False)[[*FLOW_COLUMNS, "fixed_opex", "operating_profit"]].sum()
    tot["segment"] = "total"
    tot["merchants"] = cons[cons["month_index"] % 12 == 0]["merchants"].to_numpy()

    out = pd.concat([by_seg, tot], ignore_index=True)
    out["contribution_margin"] = f.margin(out["contribution_profit"], out["revenue"])
    return out.sort_values(["fiscal_year", "segment"], ignore_index=True)
