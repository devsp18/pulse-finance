"""Driver definitions and base-case values for the simulated PULSE payments business.

Every number in this file is a modeling assumption for a synthetic business.
None of it is observed data from a real company. The rationale for each value
is documented in MODEL_METHODOLOGY.md, and the two must stay in sync.

Units:
    - Rates such as take_rate_pct are fractions of payment volume (0.029 = 2.9%).
    - Growth and churn rates are monthly unless the name says otherwise.
    - Money is USD.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date

HORIZON_MONTHS = 36
START_DATE = date(2027, 1, 1)  # first forecast month: Jan FY2027


@dataclass(frozen=True)
class SegmentDrivers:
    """Operational and pricing drivers for one merchant segment."""

    key: str
    label: str
    description: str

    # Merchant base
    starting_merchants: float
    gross_adds_per_month: float
    monthly_churn: float

    # Volume
    txns_per_merchant: float  # transactions per active merchant per month (pre-seasonality)
    txn_growth_monthly: float  # same-store growth in transactions per merchant
    avg_txn_value: float  # USD
    atv_growth_annual: float  # price-level drift in basket size

    # Pricing (what PULSE charges merchants)
    take_rate_pct: float  # ad valorem fee, fraction of payment volume
    fee_per_txn: float  # fixed fee per transaction, USD

    # Variable cost
    processing_cost_pct: float  # interchange + card-network assessments, fraction of volume
    processing_cost_per_txn: float  # gateway, acquiring and infrastructure cost per transaction
    fraud_loss_rate: float  # chargeback and fraud write-offs, fraction of volume
    servicing_cost_per_merchant: float  # support and account management, USD per active merchant per month


@dataclass(frozen=True)
class GlobalDrivers:
    """Company-wide assumptions shared by all segments."""

    # Multiplicative index by calendar month (Jan..Dec). Mean is exactly 1.0.
    seasonality: tuple[float, ...] = (
        0.93,
        0.92,
        0.98,
        0.99,
        1.00,
        0.99,
        0.98,
        0.99,
        0.98,
        1.02,
        1.07,
        1.15,
    )
    # Relative churn response to a relative price change: churn multiplier is
    # 1 + elasticity * (price_multiplier - 1). 0.5 means a 5% price rise lifts churn 2.5%.
    churn_price_elasticity: float = 0.5
    # Fixed corporate operating expense below contribution profit.
    fixed_opex_monthly: float = 1_150_000.0
    fixed_opex_growth_annual: float = 0.04


@dataclass(frozen=True)
class Levers:
    """Uniform adjustments applied on top of every segment's drivers.

    These are the handles that scenarios, the sensitivity analysis and the
    dashboard sliders turn. The neutral value of every lever leaves the base
    case unchanged.
    """

    price_mult: float = 1.0  # scales take_rate_pct and fee_per_txn
    txn_growth_add: float = 0.0  # added to txn_growth_monthly (fraction per month)
    processing_cost_mult: float = 1.0  # scales processing_cost_pct and processing_cost_per_txn
    churn_mult: float = 1.0  # scales monthly_churn (before price elasticity)
    atv_mult: float = 1.0  # scales avg_txn_value
    fraud_mult: float = 1.0  # scales fraud_loss_rate
    gross_adds_mult: float = 1.0  # scales gross_adds_per_month

    def combine(self, other: Levers) -> Levers:
        """Layer another set of levers on top of this one (multipliers multiply, additions add)."""
        return Levers(
            price_mult=self.price_mult * other.price_mult,
            txn_growth_add=self.txn_growth_add + other.txn_growth_add,
            processing_cost_mult=self.processing_cost_mult * other.processing_cost_mult,
            churn_mult=self.churn_mult * other.churn_mult,
            atv_mult=self.atv_mult * other.atv_mult,
            fraud_mult=self.fraud_mult * other.fraud_mult,
            gross_adds_mult=self.gross_adds_mult * other.gross_adds_mult,
        )


SEGMENTS: tuple[SegmentDrivers, ...] = (
    SegmentDrivers(
        key="smb",
        label="Small Business",
        description="Self-serve merchants on standard published pricing.",
        starting_merchants=2_740,
        gross_adds_per_month=52,
        monthly_churn=0.018,
        txns_per_merchant=420,
        txn_growth_monthly=0.0010,
        avg_txn_value=48.0,
        atv_growth_annual=0.020,
        take_rate_pct=0.0290,
        fee_per_txn=0.30,
        processing_cost_pct=0.0195,
        processing_cost_per_txn=0.10,
        fraud_loss_rate=0.0010,
        servicing_cost_per_merchant=25.0,
    ),
    SegmentDrivers(
        key="mid_market",
        label="Mid-Market",
        description="Sales-assisted merchants on lightly negotiated rates.",
        starting_merchants=242,
        gross_adds_per_month=2.8,
        monthly_churn=0.010,
        txns_per_merchant=2_600,
        txn_growth_monthly=0.0013,
        avg_txn_value=85.0,
        atv_growth_annual=0.020,
        take_rate_pct=0.0245,
        fee_per_txn=0.20,
        processing_cost_pct=0.0180,
        processing_cost_per_txn=0.08,
        fraud_loss_rate=0.0007,
        servicing_cost_per_merchant=180.0,
    ),
    SegmentDrivers(
        key="enterprise",
        label="Enterprise",
        description="Large merchants on custom interchange-plus contracts.",
        starting_merchants=19,
        gross_adds_per_month=0.12,
        monthly_churn=0.005,
        txns_per_merchant=26_000,
        txn_growth_monthly=0.0013,
        avg_txn_value=120.0,
        atv_growth_annual=0.020,
        take_rate_pct=0.0205,
        fee_per_txn=0.10,
        processing_cost_pct=0.0162,
        processing_cost_per_txn=0.05,
        fraud_loss_rate=0.0005,
        servicing_cost_per_merchant=2_500.0,
    ),
    SegmentDrivers(
        key="platforms",
        label="Platforms & Marketplaces",
        description="Software platforms and marketplaces paying out to sub-merchants.",
        starting_merchants=93,
        gross_adds_per_month=1.4,
        monthly_churn=0.012,
        txns_per_merchant=6_500,
        txn_growth_monthly=0.0028,
        avg_txn_value=62.0,
        atv_growth_annual=0.020,
        take_rate_pct=0.0225,
        fee_per_txn=0.15,
        processing_cost_pct=0.0185,
        processing_cost_per_txn=0.07,
        fraud_loss_rate=0.0012,
        servicing_cost_per_merchant=600.0,
    ),
)

SEGMENT_KEYS: tuple[str, ...] = tuple(s.key for s in SEGMENTS)
SEGMENT_LABELS: dict[str, str] = {s.key: s.label for s in SEGMENTS}


@dataclass(frozen=True)
class ModelInputs:
    """Everything the engine needs for one run."""

    segments: tuple[SegmentDrivers, ...] = SEGMENTS
    globals: GlobalDrivers = field(default_factory=GlobalDrivers)
    levers: Levers = field(default_factory=Levers)
    horizon_months: int = HORIZON_MONTHS
    start_date: date = START_DATE

    def with_levers(self, levers: Levers) -> ModelInputs:
        return replace(self, levers=levers)
