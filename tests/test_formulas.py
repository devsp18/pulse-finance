"""Every roll-up formula checked against hand-computed values."""

import numpy as np
import pytest

from model import formulas as f


def test_merchants_path_applies_churn_then_adds():
    path = f.merchants_path(starting=1000, gross_adds=10, churn=0.02, months=2)
    assert path[0] == pytest.approx(1000 * 0.98 + 10)  # 990
    assert path[1] == pytest.approx(990 * 0.98 + 10)  # 980.2


def test_merchants_path_converges_to_steady_state():
    path = f.merchants_path(starting=0, gross_adds=20, churn=0.04, months=600)
    assert path[-1] == pytest.approx(20 / 0.04, rel=1e-6)


def test_compound_path_starts_at_base():
    path = f.compound_path(100, 0.01, 3)
    np.testing.assert_allclose(path, [100, 101, 102.01])


def test_annual_to_monthly_round_trips():
    assert (1 + f.annual_to_monthly(0.12)) ** 12 == pytest.approx(1.12)


def test_payment_volume():
    assert f.payment_volume(1_000, 48.0) == 48_000


def test_revenue_is_ad_valorem_plus_fixed_fee():
    # 2.9% of $48,000 + 1,000 x $0.30 = 1,392 + 300
    assert f.revenue(48_000, 1_000, 0.029, 0.30) == pytest.approx(1_692)


def test_processing_cost():
    # 1.95% of $48,000 + 1,000 x $0.10 = 936 + 100
    assert f.processing_cost(48_000, 1_000, 0.0195, 0.10) == pytest.approx(1_036)


def test_fraud_and_servicing():
    assert f.fraud_loss(48_000, 0.001) == pytest.approx(48)
    assert f.servicing_cost(4, 25.0) == 100


def test_contribution_profit_identity():
    assert f.contribution_profit(1_692, 1_036, 48, 100) == pytest.approx(508)


def test_margin_handles_zero_denominator():
    assert f.margin(5.0, 0.0) == 0.0
    np.testing.assert_allclose(f.margin(np.array([1.0, 2.0]), np.array([4.0, 0.0])), [0.25, 0.0])


@pytest.mark.parametrize(
    ("price_mult", "expected"),
    [(1.0, 0.02), (1.10, 0.02 * 1.05), (0.90, 0.02 * 0.95)],
)
def test_effective_churn_price_elasticity(price_mult, expected):
    assert f.effective_churn(0.02, 1.0, price_mult, 0.5) == pytest.approx(expected)


def test_effective_churn_never_negative():
    assert f.effective_churn(0.02, 1.0, -5.0, 0.5) == 0.0
