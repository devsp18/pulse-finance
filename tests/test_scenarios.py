"""Scenario deltas apply correctly and produce internally consistent results."""

import numpy as np
import pytest

from model.drivers import SEGMENTS
from model.engine import run_model
from scenarios.definitions import SCENARIO_BY_KEY, SCENARIOS, run_all_scenarios


@pytest.fixture(scope="module")
def results():
    return run_all_scenarios()


def test_three_named_scenarios():
    assert [s.key for s in SCENARIOS] == ["base", "upside", "downside"]
    assert all(s.narrative for s in SCENARIOS)


def test_base_scenario_is_the_base_model(results, base):
    assert results["base"].total_contribution_profit == pytest.approx(base.total_contribution_profit)


def test_scenarios_are_ordered(results):
    for metric in ("total_revenue", "total_contribution_profit"):
        down, mid, up = (getattr(results[k], metric) for k in ("downside", "base", "upside"))
        assert down < mid < up


def test_downside_pricing_delta_is_applied(results):
    s = results["downside"].segment_monthly
    drivers = {d.key: d for d in SEGMENTS}
    list_price = s.tpv * s.segment.map(lambda k: drivers[k].take_rate_pct) + s.transactions * s.segment.map(
        lambda k: drivers[k].fee_per_txn
    )
    np.testing.assert_allclose(s.revenue / list_price, 0.97)


def test_upside_processing_cost_delta_is_applied(results, base):
    u, b = results["upside"].segment_monthly, base.segment_monthly
    # ATV is not part of the upside, so processing cost per dollar of volume is exactly 2% lower.
    np.testing.assert_allclose((u.processing_cost / u.tpv) / (b.processing_cost / b.tpv), 0.98)


def test_upside_has_more_merchants_downside_fewer(results, base):
    end = {k: r.consolidated_monthly.merchants.iloc[-1] for k, r in results.items()}
    assert end["downside"] < base.consolidated_monthly.merchants.iloc[-1] < end["upside"]


@pytest.mark.parametrize("key", ["base", "upside", "downside"])
def test_each_scenario_is_internally_consistent(results, key):
    r = results[key]
    s, c = r.segment_monthly, r.consolidated_monthly
    np.testing.assert_allclose(s.contribution_profit, s.revenue - s.processing_cost - s.fraud_loss - s.servicing_cost)
    np.testing.assert_allclose(c.revenue, s.groupby("month_index").revenue.sum().to_numpy())
    assert r.inputs.levers == SCENARIO_BY_KEY[key].levers


def test_scenario_rerun_is_deterministic(results):
    again = run_model(results["downside"].inputs)
    assert again.total_contribution_profit == results["downside"].total_contribution_profit
