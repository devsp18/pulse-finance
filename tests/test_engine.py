"""Engine structure and roll-up consistency, segment and consolidated."""

import numpy as np
import pytest

from model import formulas as f
from model.drivers import HORIZON_MONTHS, SEGMENT_KEYS, SEGMENTS, GlobalDrivers, Levers, ModelInputs
from model.engine import FLOW_COLUMNS, run_model


def test_shape_is_36_months_by_4_segments(base):
    assert len(SEGMENTS) == 4
    assert len(base.segment_monthly) == HORIZON_MONTHS * 4
    assert set(base.segment_monthly["segment"]) == set(SEGMENT_KEYS)
    assert len(base.consolidated_monthly) == HORIZON_MONTHS
    assert base.consolidated_monthly["period"].iloc[0].strftime("%Y-%m") == "2027-01"


def test_seasonality_index_averages_to_one():
    assert np.mean(GlobalDrivers().seasonality) == pytest.approx(1.0)


def test_segment_row_matches_formulas(base):
    """Recompute month 1 for SMB by hand from the drivers."""
    seg = SEGMENTS[0]
    row = base.segment_monthly.query("segment == @seg.key and month_index == 1").iloc[0]
    merchants = seg.starting_merchants * (1 - seg.monthly_churn) + seg.gross_adds_per_month
    txns = merchants * seg.txns_per_merchant * GlobalDrivers().seasonality[0]
    tpv = txns * seg.avg_txn_value
    rev = tpv * seg.take_rate_pct + txns * seg.fee_per_txn
    proc = tpv * seg.processing_cost_pct + txns * seg.processing_cost_per_txn
    fraud = tpv * seg.fraud_loss_rate
    serv = merchants * seg.servicing_cost_per_merchant
    assert row.merchants == pytest.approx(merchants)
    assert row.transactions == pytest.approx(txns)
    assert row.tpv == pytest.approx(tpv)
    assert row.revenue == pytest.approx(rev)
    assert row.processing_cost == pytest.approx(proc)
    assert row.contribution_profit == pytest.approx(rev - proc - fraud - serv)


def test_contribution_identity_every_row(base):
    s = base.segment_monthly
    expected = s.revenue - s.processing_cost - s.fraud_loss - s.servicing_cost
    np.testing.assert_allclose(s.contribution_profit, expected)


@pytest.mark.parametrize("col", FLOW_COLUMNS)
def test_consolidated_equals_sum_of_segments(base, col):
    by_month = base.segment_monthly.groupby("month_index")[col].sum().to_numpy()
    np.testing.assert_allclose(base.consolidated_monthly[col].to_numpy(), by_month)


def test_operating_profit_and_margins(base):
    c = base.consolidated_monthly
    np.testing.assert_allclose(c.operating_profit, c.contribution_profit - c.fixed_opex)
    np.testing.assert_allclose(c.contribution_margin, c.contribution_profit / c.revenue)
    assert ((c.take_rate_effective > 0.015) & (c.take_rate_effective < 0.035)).all()


def test_fixed_opex_steps_up_each_fiscal_year(base):
    g = GlobalDrivers()
    opex = base.consolidated_monthly.groupby("fiscal_year")["fixed_opex"].first().to_numpy()
    np.testing.assert_allclose(opex, [g.fixed_opex_monthly * (1 + g.fixed_opex_growth_annual) ** y for y in range(3)])


def test_annual_totals_match_monthly(base):
    a = base.annual
    for col in ("revenue", "contribution_profit", "processing_cost"):
        assert a.query("segment == 'total'")[col].sum() == pytest.approx(base.consolidated_monthly[col].sum())
        assert a.query("segment != 'total'")[col].sum() == pytest.approx(base.consolidated_monthly[col].sum())


def test_every_segment_profitable_in_base(base):
    seg_cp = base.segment_monthly.groupby("segment")["contribution_profit"].sum()
    assert (seg_cp > 0).all()


def test_neutral_levers_reproduce_base(base):
    again = run_model(ModelInputs(levers=Levers()))
    assert again.total_contribution_profit == pytest.approx(base.total_contribution_profit)


def _list_price_revenue(seg_rows):
    """Revenue each row would earn at base-case pricing."""
    drivers = {s.key: s for s in SEGMENTS}
    take = seg_rows.segment.map(lambda k: drivers[k].take_rate_pct)
    fee = seg_rows.segment.map(lambda k: drivers[k].fee_per_txn)
    return seg_rows.tpv * take + seg_rows.transactions * fee


def test_price_lever_scales_revenue_and_raises_churn(base):
    up = run_model(ModelInputs(levers=Levers(price_mult=1.05)))
    s = up.segment_monthly
    np.testing.assert_allclose(s.revenue / _list_price_revenue(s), 1.05)
    # Elasticity: higher price means fewer merchants by the end.
    assert up.consolidated_monthly.merchants.iloc[-1] < base.consolidated_monthly.merchants.iloc[-1]


def test_atv_growth_compounds_monthly(base):
    seg = SEGMENTS[0]
    atv = base.segment_monthly.query("segment == @seg.key").avg_txn_value.to_numpy()
    assert atv[12] / atv[0] == pytest.approx(1 + seg.atv_growth_annual)
    assert atv[1] / atv[0] == pytest.approx(1 + f.annual_to_monthly(seg.atv_growth_annual))
