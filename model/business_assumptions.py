"""
PULSE — business assumptions for a synthetic, illustrative payments business.

Everything in this file is a MODELING ASSUMPTION about a hypothetical
payments company, loosely shaped like a payments processor's own economics
(take rate on processed volume, variable processing cost, segment-level
merchant churn). None of it is real Stripe data, a real company's figures,
or anything claimed to be observed — it is the deliberately-labeled input
to a driver-based model built in build_model.py. Every number downstream
(revenue, contribution margin, CAC/LTV, scenario and sensitivity results)
is *computed* from these inputs by code that actually runs; only the
inputs below are chosen by hand, and they are chosen to be directionally
realistic for a payments business, not fitted to any real company.

Units: payment volume and dollar figures are in USD. Rates are fractions
(0.029 = 2.9%). Growth/churn rates are *monthly*, not annualized.
"""

from __future__ import annotations

MONTHS_PER_YEAR = 12
HORIZON_MONTHS = 36  # 3-year model

# ---------------------------------------------------------------------------
# Segment assumptions (BASE CASE)
#
# Each segment is a cohort of merchants with a distinct take rate, a starting
# aggregate monthly payment volume, a monthly volume growth rate (net of
# existing-merchant expansion and new-merchant acquisition), a monthly gross
# merchant churn rate (fraction of volume lost to attrition each month,
# separate from growth), a processing cost rate specific to that segment's
# transaction mix, and the economics needed for CAC/LTV.
# ---------------------------------------------------------------------------

SEGMENTS = {
    "small_business": {
        "label": "Small Business",
        "starting_monthly_volume": 42_000_000,       # USD processed/month at t=0
        "take_rate": 0.0290,                          # effective blended fee, % of volume
        "processing_cost_rate": 0.0150,               # variable cost, % of volume (card network + interchange + fraud/infra)
        "monthly_volume_growth_rate": 0.018,           # new volume growth, net of upsell, before churn
        "monthly_merchant_churn_rate": 0.020,          # fraction of volume lost to attrition / month
        "avg_monthly_volume_per_merchant": 18_000,     # USD, used to size cohorts for CAC/LTV
        "cac_per_merchant": 3_000,                      # USD, fully loaded acquisition cost
        "opex_share_of_segment_contribution": 0.42,    # segment-attributable opex as % of its contribution margin
    },
    "mid_market": {
        "label": "Mid-Market",
        "starting_monthly_volume": 68_000_000,
        "take_rate": 0.0235,
        "processing_cost_rate": 0.0128,
        "monthly_volume_growth_rate": 0.014,
        "monthly_merchant_churn_rate": 0.012,
        "avg_monthly_volume_per_merchant": 210_000,
        "cac_per_merchant": 35_000,
        "opex_share_of_segment_contribution": 0.33,
    },
    "enterprise": {
        "label": "Enterprise",
        "starting_monthly_volume": 95_000_000,
        "take_rate": 0.0168,
        "processing_cost_rate": 0.0109,
        "monthly_volume_growth_rate": 0.011,
        "monthly_merchant_churn_rate": 0.006,
        "avg_monthly_volume_per_merchant": 2_600_000,
        "cac_per_merchant": 500_000,
        "opex_share_of_segment_contribution": 0.24,
    },
    "marketplace_platform": {
        "label": "Marketplace / Platform",
        "starting_monthly_volume": 54_000_000,
        "take_rate": 0.0205,
        "processing_cost_rate": 0.0121,
        "monthly_volume_growth_rate": 0.028,
        "monthly_merchant_churn_rate": 0.016,
        "avg_monthly_volume_per_merchant": 95_000,
        "cac_per_merchant": 12_000,
        "opex_share_of_segment_contribution": 0.30,
    },
}

SEGMENT_ORDER = ["small_business", "mid_market", "enterprise", "marketplace_platform"]

# ---------------------------------------------------------------------------
# Seasonality: multiplicative index applied to each segment's volume by
# calendar month position (1=Jan ... 12=Dec), same pattern repeated each
# of the 3 years. Modest Q4 lift (holiday commerce), modest Jan dip
# (post-holiday pull-back), broadly flat otherwise. Assumption, not derived
# from any observed data.
# ---------------------------------------------------------------------------

SEASONALITY_INDEX = {
    1: 0.94, 2: 0.96, 3: 0.99, 4: 1.00, 5: 1.01, 6: 1.01,
    7: 1.00, 8: 1.00, 9: 1.01, 10: 1.04, 11: 1.10, 12: 1.14,
}

# ---------------------------------------------------------------------------
# Opex: beyond the segment-attributable opex share above, a fixed corporate
# opex base (engineering, G&A, compliance) that grows slowly with scale.
# ---------------------------------------------------------------------------

CORPORATE_OPEX_BASE_MONTHLY = 1_450_000      # USD/month at t=0, company-wide fixed cost
CORPORATE_OPEX_MONTHLY_GROWTH = 0.004        # modest scale-driven growth, independent of segment growth

# ---------------------------------------------------------------------------
# Scenario deltas — BASE / UPSIDE / DOWNSIDE.
#
# Applied multiplicatively/additively to the base-case segment assumptions
# above. Each scenario is a distinct, documented story, not a blanket
# multiplier on the base-case output:
#   UPSIDE:   a pricing increase sticks (take rate up), volume growth
#             accelerates on stronger go-to-market execution, churn improves
#             slightly as product/support investments land, processing costs
#             ease slightly (scale discounts from card networks).
#   DOWNSIDE: competitive pricing pressure (take rate down), volume growth
#             slows (macro softness in consumer/SMB spend), churn worsens
#             (competitive losses), processing costs rise (card network fee
#             increases / higher fraud losses).
# ---------------------------------------------------------------------------

SCENARIO_DELTAS = {
    "base": {
        "take_rate_delta": 0.0,
        "volume_growth_delta": 0.0,
        "churn_delta": 0.0,
        "processing_cost_rate_delta": 0.0,
        "opex_growth_delta": 0.0,
        "description": "Base case: assumptions above, unmodified.",
    },
    "upside": {
        "take_rate_delta": 0.0012,          # +12 bps blended pricing improvement
        "volume_growth_delta": 0.006,        # +0.6 pts/month faster volume growth
        "churn_delta": -0.003,               # 0.3 pts/month lower churn
        "processing_cost_rate_delta": -0.0008,  # 8 bps lower processing cost (scale discounts)
        "opex_growth_delta": 0.0,
        "description": (
            "Pricing increase sticks (+12bps take rate), go-to-market execution "
            "accelerates volume growth (+0.6pt/mo), retention investments reduce "
            "churn (-0.3pt/mo), and scale discounts from card networks lower "
            "processing cost (-8bps)."
        ),
    },
    "downside": {
        "take_rate_delta": -0.0015,          # -15 bps competitive pricing pressure
        "volume_growth_delta": -0.008,        # -0.8 pts/month slower growth
        "churn_delta": 0.004,                 # +0.4 pts/month higher churn
        "processing_cost_rate_delta": 0.0010, # +10 bps higher processing cost (network fee hikes, fraud)
        "opex_growth_delta": 0.003,
        "description": (
            "Competitive pricing pressure (-15bps take rate), macro softness in "
            "consumer/SMB spend slows volume growth (-0.8pt/mo), competitive "
            "losses raise churn (+0.4pt/mo), card-network fee increases and "
            "higher fraud losses raise processing cost (+10bps), and fixed opex "
            "growth ticks up (+0.3pt/mo) as efficiency initiatives slip."
        ),
    },
}

# ---------------------------------------------------------------------------
# Sensitivity analysis ranges — each driver is varied +/- this amount
# (one at a time, holding all others at base case) to build the tornado
# chart. Deltas are expressed in the same units as the base-case rate.
# ---------------------------------------------------------------------------

SENSITIVITY_RANGES = {
    "blended_volume_growth_rate": {"delta": 0.005, "label": "Payment volume growth rate (±0.5pt/mo)"},
    "blended_take_rate": {"delta": 0.0015, "label": "Effective take rate (±15bps)"},
    "blended_processing_cost_rate": {"delta": 0.0010, "label": "Processing cost rate (±10bps)"},
    "blended_churn_rate": {"delta": 0.004, "label": "Merchant churn rate (±0.4pt/mo)"},
    "blended_cac": {"delta": 0.15, "label": "CAC (±15%, relative)"},
    "corporate_opex_growth": {"delta": 0.004, "label": "Corporate opex growth rate (±0.4pt/mo)"},
}

# ---------------------------------------------------------------------------
# Backtest configuration
# ---------------------------------------------------------------------------

BACKTEST_TRAIN_MONTHS = 24   # months 1-24 used to fit a trend
BACKTEST_TEST_MONTHS = 12    # months 25-36 forecast and compared to the full model
