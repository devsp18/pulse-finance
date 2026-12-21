# Model methodology

This document lists every driver in PULSE, its base-case value, why that value
was chosen, and the formulas that turn drivers into revenue, cost, contribution
profit and operating profit. The code is the source of truth:
[`model/drivers.py`](model/drivers.py) holds the values,
[`model/formulas.py`](model/formulas.py) the roll-up formulas and
[`model/engine.py`](model/engine.py) the monthly loop. If this document and the
code disagree, the code is right and this document has a bug.

> **PULSE models a simulated business.** The merchants, volumes, prices and
> costs are synthetic assumptions shaped like a card-acquiring business. None
> of it is data from a real company. Rates are set at levels that are plausible
> for the industry, but they are not sourced from any company's filings.

## 1. Structure

- **Horizon:** 36 monthly periods, January 2027 to December 2029, grouped
  into fiscal years FY2027, FY2028 and FY2029 (FY1 to FY3 in code).
- **Segments:** four merchant segments, each with its own full driver set:
  Small Business, Mid-Market, Enterprise, and Platforms & Marketplaces.
- **Consolidation:** segment lines are summed month by month. Fixed corporate
  opex is applied only at the consolidated level.

## 2. Formulas

For each segment *s* and month *t* (t = 1..36):

```
churn_eff        = monthly_churn x churn_mult x (1 + elasticity x (price_mult - 1))      floored at 0
merchants[t]     = merchants[t-1] x (1 - churn_eff) + gross_adds x gross_adds_mult        merchants[0] = starting_merchants
txn_per_merch[t] = txns_per_merchant x (1 + txn_growth_monthly + txn_growth_add)^(t-1)
transactions[t]  = merchants[t] x txn_per_merch[t] x seasonality[calendar month of t]
atv[t]           = avg_txn_value x atv_mult x (1 + atv_growth_annual)^((t-1)/12)
TPV[t]           = transactions[t] x atv[t]

revenue[t]       = TPV[t] x take_rate_pct x price_mult + transactions[t] x fee_per_txn x price_mult
processing[t]    = (TPV[t] x processing_cost_pct + transactions[t] x processing_cost_per_txn) x processing_cost_mult
fraud[t]         = TPV[t] x fraud_loss_rate x fraud_mult
servicing[t]     = merchants[t] x servicing_cost_per_merchant
contribution[t]  = revenue[t] - processing[t] - fraud[t] - servicing[t]
contribution_margin[t] = contribution[t] / revenue[t]
```

Consolidated, per month:

```
revenue, processing, fraud, servicing, contribution  = sum over the 4 segments
fixed_opex[t]       = fixed_opex_monthly x (1 + fixed_opex_growth_annual)^(fiscal_year - 1)
operating_profit[t] = contribution[t] - fixed_opex[t]
```

Fiscal-year figures are sums of the 12 months in that year. Merchant counts in
annual tables are the year-end value.

The levers (`price_mult`, `txn_growth_add`, `processing_cost_mult`,
`churn_mult`, `atv_mult`, `fraud_mult`, `gross_adds_mult`) are all neutral
(1.0 or 0) in the base case. Scenarios, the sensitivity analysis and the
dashboard sliders only ever change levers, never the segment drivers
themselves. That keeps one base case and makes every other case an explicit,
documented delta from it.

### Definitions

- **Revenue** is net revenue: what PULSE bills merchants. Interchange and
  network fees are treated as a cost (processing cost), not netted out of
  revenue. This "gross" presentation is why the blended take rate (2.70%) is
  well above what a net-revenue presentation would show.
- **Contribution profit** is revenue less all costs that scale with volume or
  merchant count. It is the profit measure the sensitivity analysis uses.
- **Operating profit** is contribution profit less fixed corporate opex. It
  excludes D&A, interest and tax, so it is closest to EBITDA.

## 3. Segment drivers (base case)

| Driver | Small Business | Mid-Market | Enterprise | Platforms & Marketplaces |
|---|---:|---:|---:|---:|
| Starting merchants | 2,740 | 242 | 19 | 93 |
| Gross adds per month | 52 | 2.8 | 0.12 | 1.4 |
| Monthly churn | 1.80% | 1.00% | 0.50% | 1.20% |
| Transactions per merchant per month | 420 | 2,600 | 26,000 | 6,500 |
| Same-store transaction growth per month | 0.10% | 0.13% | 0.13% | 0.28% |
| Average transaction value (ATV) | $48 | $85 | $120 | $62 |
| ATV growth per year | 2.0% | 2.0% | 2.0% | 2.0% |
| Take rate | 2.90% | 2.45% | 2.05% | 2.25% |
| Fee per transaction | $0.30 | $0.20 | $0.10 | $0.15 |
| Processing cost, % of volume | 1.95% | 1.80% | 1.62% | 1.85% |
| Processing cost per transaction | $0.10 | $0.08 | $0.05 | $0.07 |
| Fraud and chargeback loss rate | 0.10% | 0.07% | 0.05% | 0.12% |
| Servicing cost per merchant per month | $25 | $180 | $2,500 | $600 |

### Rationale

**Pricing (take rate and fee per transaction).** Small Business sits on the
2.9% + $0.30 structure that is a common published list price for self-serve
online card processing in the US. Each step up in merchant size buys a lower
rate through negotiation: Mid-Market 2.45% + $0.20, Enterprise 2.05% + $0.10
(custom contracts). Platforms & Marketplaces get 2.25% + $0.15: they bring
large aggregated volume but also negotiate hard, and their sub-merchant mix
skews toward smaller tickets.

**Processing cost.** Interchange plus card-network assessments typically run
somewhere around 1.6% to 2.0% of volume for a US card mix, depending on card
type and channel. Small Business carries the highest rate (more card-not-present
and premium-card mix), Enterprise the lowest (more debit and card-present
volume, and better network incentives at scale). The per-transaction component
covers gateway, acquiring-bank and infrastructure cost and falls with scale.
Together these give contribution margins that fall as segments get larger and
more negotiated: Small Business 32%, Mid-Market 24%, Enterprise 16% and
Platforms 11%. That ordering is the point: bigger merchants pay less and leave
a thinner spread.

**Fraud and chargeback losses.** 0.05% to 0.12% of volume. Platforms run the
highest because the platform absorbs losses from many small onboarded
sub-merchants it did not underwrite one by one. Enterprise runs the lowest
because those merchants carry their own fraud tooling.

**Servicing cost.** Support and account management per active merchant: $25 a
month for self-serve, rising to $2,500 for an Enterprise account with a named
account team.

**Churn.** Monthly churn falls with merchant size: 1.8% for Small Business
(about 20% a year, in line with the high failure and switching rate of very
small businesses), 0.5% for Enterprise (multi-year contracts and high switching
cost).

**ATV.** Basket sizes rise with merchant size. ATV grows 2% a year in every
segment as a general price-level assumption.

**Gross adds.** Set so each segment's merchant base grows slowly toward a
steady state (gross adds / churn). Enterprise adds 0.12 merchants a month,
about one new logo every eight months. The model works with expected values,
so fractional merchants are intentional.

### Calibration to the revenue targets

The project brief set a base-case revenue trajectory of **$68.8M in FY1 to
$76.0M in FY3**. Two driver groups were tuned to hit it, and only these two:

1. **Starting merchants** set the revenue level. They were adjusted in a few
   iterations until FY1 revenue landed on $68.8M.
2. **Same-store transaction growth** sets the slope. It was adjusted until FY3
   landed on $76.0M, about 5.1% CAGR, roughly 2% from ATV, 1 to 2% from
   same-store volume and 1% from net merchant growth.

Pricing, cost rates, churn, fraud, servicing, seasonality, opex and the churn
price elasticity were set on the rationale above first and **were not tuned**
to any target. In particular, the $21.5M pricing swing in the brief was not
calibrated. It comes out of the model at $21.2M (see SPEC.md).

## 4. Company-wide drivers

| Driver | Value | Rationale |
|---|---:|---|
| Seasonality (Jan..Dec) | 0.93, 0.92, 0.98, 0.99, 1.00, 0.99, 0.98, 0.99, 0.98, 1.02, 1.07, 1.15 | Holiday lift in Nov and Dec, post-holiday dip in Jan and Feb. Averages exactly 1.0, so it shapes months without changing annual volume. |
| Churn price elasticity | 0.5 | A 5% price rise increases churn by 2.5%. This is an illustrative assumption, not an estimate: it makes price rises cost some merchants instead of being free money. |
| Fixed opex | $1.15M per month | Engineering, compliance, G&A and other costs that do not scale with volume. Leaves a thin but positive base-case operating margin (about 3%). |
| Fixed opex growth | 4% per year | Wage and vendor inflation, stepped up at each fiscal year. |

## 5. Scenarios

Each scenario is a set of lever changes from base, defined in
[`scenarios/definitions.py`](scenarios/definitions.py).

| Lever | Base | Upside | Downside | Why |
|---|---:|---:|---:|---|
| Pricing | 1.00x | 1.00x | 0.97x | Downside: competitors force repricing on renewals. Upside does not assume price rises, so upside is earned by volume and cost. |
| Same-store txn growth | +0 | +0.15 pt/mo | -0.20 pt/mo | Consumer spending stronger or weaker than plan. |
| Gross adds | 1.00x | 1.15x | 0.85x | Sales and marketing outperform or underperform. |
| Churn | 1.00x | 0.85x | 1.25x | Retention investment pays off, or competitors win merchants away. |
| Processing cost | 1.00x | 0.98x | 1.02x | Network-fee renegotiation, or network fee increases. |
| Fraud | 1.00x | 1.00x | 1.30x | Fraud attacks rise in a weaker economy. |

Downside is intentionally harsher than upside is generous: payments businesses
face asymmetric risk because pricing pressure and fraud spikes arrive together.

## 6. Sensitivity (tornado) analysis

[`sensitivity/tornado.py`](sensitivity/tornado.py) flexes one driver at a time
to a low and a high case, holding everything else at the selected case, and
measures **36-month contribution profit**. Swing = |CP(high) - CP(low)|.

| Driver | Range | Why this driver | Why this range |
|---|---|---|---|
| Pricing (take rate and fee) | ±5% | Required. The one lever management sets directly. | About ±13 bps on the 2.70% blended rate: a realistic repricing move in one renewal cycle. |
| Transaction volume growth | ±0.25 pt/month | Required. Captures end-demand at existing merchants. | About ±3 pt a year of same-store growth, a normal macro swing. |
| Processing cost % | ±5% | Required. The largest cost line. | About ±9 bps, the size of a typical network fee change or interchange mix shift. |
| Merchant churn | ±25% | Chosen: retention compounds, since every later month is built on the surviving base. | Churn is noisy. A quarter better or worse is a plausible three-year outcome. |
| Average transaction value | ±5% | Chosen: inflation and consumer mix move basket size, outside the company's control. | A few years of inflation surprise or mix shift. |
| Chargeback and fraud rate | ±30% | Chosen: the most volatile cost, and it moves fast when attack patterns change. | Fraud rates swing by large relative amounts from a small base. |

The three chosen drivers (churn, ATV, fraud) cover the main levers a payments
business does not set itself: who stays, how much they spend per transaction,
and what gets stolen. Gross adds were left out because, over three years, they
act through the same merchant-base channel as churn.

**Result (base case):** pricing $21.2M, processing cost $15.3M, churn $5.2M,
transaction growth $5.2M, ATV $4.3M, fraud $3.9M.

Pricing comes out largest for a structural reason, not because of the chosen
range: a pricing change hits every dollar of revenue directly ($217M over three
years), while processing cost touches $153M of cost and the other drivers move
only part of the business. Without the churn elasticity, the pricing swing
would be exactly 10% of 3-year revenue ($21.7M). The elasticity trims it to
$21.2M because higher prices lose some merchants.

## 7. Known simplifications

- **One-at-a-time sensitivity** ignores interactions between drivers (for
  example, a price rise during a fraud spike).
- **Deterministic.** No Monte Carlo and no distribution around any driver.
- **Expected-value merchants.** Fractional merchant counts, no lumpy
  enterprise wins or losses.
- **Uniform levers.** Scenarios and sensitivities move all four segments by the
  same relative amount.
- **No working capital, D&A, tax or FX.** The model stops at operating profit.
- **Elasticity is assumed, not estimated.** 0.5 is a judgment call. The
  dashboard lets you see how much results depend on it.
