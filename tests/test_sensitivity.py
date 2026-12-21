"""Tornado math: each driver's isolated swing is computed correctly."""

import pytest

from model.drivers import Levers, ModelInputs
from model.engine import run_model
from sensitivity.tornado import DRIVERS, _apply


def test_six_named_drivers_including_required_three():
    keys = {d.key for d in DRIVERS}
    assert len(DRIVERS) == 6
    assert {"pricing", "txn_growth", "processing_cost"} <= keys


@pytest.mark.parametrize("driver", DRIVERS, ids=lambda d: d.key)
def test_swing_matches_independent_runs(tornado, driver):
    row = tornado.set_index("driver").loc[driver.key]
    low = run_model(ModelInputs(levers=driver.low)).total_contribution_profit
    high = run_model(ModelInputs(levers=driver.high)).total_contribution_profit
    assert row.cp_low == pytest.approx(low)
    assert row.cp_high == pytest.approx(high)
    assert row.swing == pytest.approx(abs(high - low))
    assert row.delta_low == pytest.approx(low - row.base_cp)


@pytest.mark.parametrize("driver", DRIVERS, ids=lambda d: d.key)
def test_high_case_is_the_favourable_case(tornado, driver):
    row = tornado.set_index("driver").loc[driver.key]
    assert row.cp_high > row.base_cp > row.cp_low


def test_sorted_and_ranked(tornado):
    assert list(tornado["swing"]) == sorted(tornado["swing"], reverse=True)
    assert list(tornado["rank"]) == list(range(1, 7))


def test_pricing_swing_close_to_closed_form(tornado, base):
    """Without elasticity the pricing swing would be exactly 10% of 3-year revenue.

    The churn response to price makes it slightly smaller, never larger.
    """
    swing = tornado.set_index("driver").loc["pricing"].swing
    closed_form = 0.10 * base.total_revenue
    assert swing < closed_form
    assert swing == pytest.approx(closed_form, rel=0.03)


def test_apply_layers_on_existing_levers():
    combined = _apply(Levers(price_mult=0.97, txn_growth_add=-0.002), Levers(price_mult=1.05, txn_growth_add=0.001))
    assert combined.price_mult == pytest.approx(0.97 * 1.05)
    assert combined.txn_growth_add == pytest.approx(-0.001)
