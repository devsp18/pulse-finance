"""Pure roll-up formulas. Each function works on scalars or numpy arrays.

Keeping these separate from the engine lets the tests check every formula on
hand-computed numbers, and lets MODEL_METHODOLOGY.md point at one definition.
"""

from __future__ import annotations

import numpy as np

ArrayLike = float | np.ndarray


def merchants_path(starting: float, gross_adds: float, churn: float, months: int) -> np.ndarray:
    """Active merchants at the end of each month.

    m_t = m_{t-1} * (1 - churn) + gross_adds, with m_0 = starting.
    """
    out = np.empty(months)
    m = starting
    for t in range(months):
        m = m * (1.0 - churn) + gross_adds
        out[t] = m
    return out


def compound_path(base: float, rate: float, months: int) -> np.ndarray:
    """base * (1 + rate)^(t-1) for t = 1..months."""
    return base * (1.0 + rate) ** np.arange(months)


def annual_to_monthly(rate_annual: float) -> float:
    return (1.0 + rate_annual) ** (1.0 / 12.0) - 1.0


def payment_volume(transactions: ArrayLike, avg_txn_value: ArrayLike) -> ArrayLike:
    """TPV = transactions x average transaction value."""
    return transactions * avg_txn_value


def revenue(tpv: ArrayLike, transactions: ArrayLike, take_rate_pct: float, fee_per_txn: float) -> ArrayLike:
    """Net revenue = TPV x take rate + transactions x fixed fee."""
    return tpv * take_rate_pct + transactions * fee_per_txn


def processing_cost(tpv: ArrayLike, transactions: ArrayLike, cost_pct: float, cost_per_txn: float) -> ArrayLike:
    """Processing cost = TPV x cost % + transactions x per-transaction cost."""
    return tpv * cost_pct + transactions * cost_per_txn


def fraud_loss(tpv: ArrayLike, loss_rate: float) -> ArrayLike:
    return tpv * loss_rate


def servicing_cost(merchants: ArrayLike, cost_per_merchant: float) -> ArrayLike:
    return merchants * cost_per_merchant


def contribution_profit(
    revenue_: ArrayLike, processing_: ArrayLike, fraud_: ArrayLike, servicing_: ArrayLike
) -> ArrayLike:
    """Contribution profit = revenue - processing cost - fraud loss - servicing cost."""
    return revenue_ - processing_ - fraud_ - servicing_


def margin(numerator: ArrayLike, denominator: ArrayLike) -> ArrayLike:
    """Safe ratio: returns 0 where the denominator is 0."""
    num = np.asarray(numerator, dtype=float)
    den = np.asarray(denominator, dtype=float)
    out = np.divide(num, den, out=np.zeros_like(num), where=den != 0)
    return out if out.ndim else float(out)


def effective_churn(base_churn: float, churn_mult: float, price_mult: float, elasticity: float) -> float:
    """Churn after the churn lever and the price-elasticity response.

    churn = base * churn_mult * (1 + elasticity * (price_mult - 1)), floored at 0.
    """
    return max(0.0, base_churn * churn_mult * (1.0 + elasticity * (price_mult - 1.0)))
