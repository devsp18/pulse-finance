"""One-at-a-time sensitivity of 36-month contribution profit to six drivers.

Each driver is flexed to a documented low and high case while every other
driver stays at base. The swing is |CP(high case) - CP(low case)|, summed over
all 36 months. "Low" and "high" are defined from the driver's own perspective
(for example, low processing cost is the favourable case), so the chart reads
naturally; the swing does not depend on that labelling.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from model.drivers import Levers, ModelInputs
from model.engine import run_model


@dataclass(frozen=True)
class SensitivityDriver:
    key: str
    label: str
    range_label: str  # human-readable flex range
    low: Levers
    high: Levers
    why: str


DRIVERS: tuple[SensitivityDriver, ...] = (
    SensitivityDriver(
        key="pricing",
        label="Pricing (take rate and per-txn fee)",
        range_label="-5% / +5%",
        low=Levers(price_mult=0.95),
        high=Levers(price_mult=1.05),
        why="The one lever management sets directly; a 5% move is roughly +/-12 bps on the blended rate.",
    ),
    SensitivityDriver(
        key="txn_growth",
        label="Transaction volume growth",
        range_label="-0.25 / +0.25 pt per month",
        low=Levers(txn_growth_add=-0.0025),
        high=Levers(txn_growth_add=0.0025),
        why="Same-store growth is driven by merchant end-demand, which the business cannot control.",
    ),
    SensitivityDriver(
        key="processing_cost",
        label="Processing cost %",
        range_label="+5% / -5%",
        low=Levers(processing_cost_mult=1.05),
        high=Levers(processing_cost_mult=0.95),
        why="Interchange and network fees are the largest cost line and are set by card networks.",
    ),
    SensitivityDriver(
        key="churn",
        label="Merchant churn",
        range_label="+25% / -25%",
        low=Levers(churn_mult=1.25),
        high=Levers(churn_mult=0.75),
        why="Retention compounds: churn changes the merchant base every later month is built on.",
    ),
    SensitivityDriver(
        key="atv",
        label="Average transaction value",
        range_label="-5% / +5%",
        low=Levers(atv_mult=0.95),
        high=Levers(atv_mult=1.05),
        why="Basket size moves with inflation and consumer mix, and scales ad valorem revenue and cost together.",
    ),
    SensitivityDriver(
        key="fraud",
        label="Chargeback and fraud rate",
        range_label="+30% / -30%",
        low=Levers(fraud_mult=1.30),
        high=Levers(fraud_mult=0.70),
        why="Fraud losses are volatile and step up quickly when attack patterns change.",
    ),
)


def _apply(base: Levers, delta: Levers) -> Levers:
    """Layer a sensitivity flex on top of an existing set of levers."""
    return Levers(
        price_mult=base.price_mult * delta.price_mult,
        txn_growth_add=base.txn_growth_add + delta.txn_growth_add,
        processing_cost_mult=base.processing_cost_mult * delta.processing_cost_mult,
        churn_mult=base.churn_mult * delta.churn_mult,
        atv_mult=base.atv_mult * delta.atv_mult,
        fraud_mult=base.fraud_mult * delta.fraud_mult,
        gross_adds_mult=base.gross_adds_mult * delta.gross_adds_mult,
    )


def run_tornado(inputs: ModelInputs | None = None) -> pd.DataFrame:
    """Return one row per driver, sorted by swing (largest first)."""
    inputs = inputs or ModelInputs()
    base_cp = run_model(inputs).total_contribution_profit
    rows = []
    for d in DRIVERS:
        cp_low = run_model(inputs.with_levers(_apply(inputs.levers, d.low))).total_contribution_profit
        cp_high = run_model(inputs.with_levers(_apply(inputs.levers, d.high))).total_contribution_profit
        rows.append(
            {
                "driver": d.key,
                "label": d.label,
                "range_label": d.range_label,
                "base_cp": base_cp,
                "cp_low": cp_low,
                "cp_high": cp_high,
                "delta_low": cp_low - base_cp,
                "delta_high": cp_high - base_cp,
                "swing": abs(cp_high - cp_low),
            }
        )
    out = pd.DataFrame(rows).sort_values("swing", ascending=False, ignore_index=True)
    out["rank"] = range(1, len(out) + 1)
    return out
