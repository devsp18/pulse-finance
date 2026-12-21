"""Regression against the stated project targets, with a documented tolerance.

Targets (from the project brief):
    - Base-case revenue grows from $68.8M (FY1) to $76.0M (FY3)
    - Pricing is the largest profitability lever, with a $21.5M swing in
      36-month contribution profit

Tolerances:
    - Revenue: +/-1.0% of target. The drivers were calibrated to the
      trajectory, so a larger miss means a driver changed.
    - Pricing swing: +/-5.0% of target. The swing is not calibrated; it falls
      out of the model. The model currently computes ~$21.2M (-1.4%), and
      SPEC.md reports that gap.
These tests are allowed to fail. Do not widen a tolerance to make them pass;
update SPEC.md with the new actual figures instead.
"""

import pytest

REVENUE_TOLERANCE = 0.01
SWING_TOLERANCE = 0.05

FY1_REVENUE_TARGET = 68.8e6
FY3_REVENUE_TARGET = 76.0e6
PRICING_SWING_TARGET = 21.5e6


def test_fy1_revenue_within_tolerance(base):
    assert base.fiscal_year(1).revenue == pytest.approx(FY1_REVENUE_TARGET, rel=REVENUE_TOLERANCE)


def test_fy3_revenue_within_tolerance(base):
    assert base.fiscal_year(3).revenue == pytest.approx(FY3_REVENUE_TARGET, rel=REVENUE_TOLERANCE)


def test_pricing_is_largest_lever(tornado):
    assert tornado.iloc[0].driver == "pricing"


def test_pricing_swing_within_tolerance(tornado):
    swing = tornado.set_index("driver").loc["pricing"].swing
    assert swing == pytest.approx(PRICING_SWING_TARGET, rel=SWING_TOLERANCE)
