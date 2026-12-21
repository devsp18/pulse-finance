# PULSE specification

## Purpose

A driver-based financial model of a **simulated** payments business: four
merchant segments over 36 months, three market scenarios, a six-driver
sensitivity analysis and an interactive executive dashboard. The business,
its merchants and every rate are synthetic assumptions, documented in
[MODEL_METHODOLOGY.md](MODEL_METHODOLOGY.md). No real company's data is used.

## Acceptance criteria

The project backs these two statements, and each is tested:

1. *Built a 36-month driver-based financial model across 4 merchant segments,
   forecasting revenue growth from $68.8M to $76.0M and evaluating processing
   costs, contribution margins, and profitability under 3 market scenarios.*
2. *Conducted sensitivity analysis across 6 financial and operational drivers,
   identifying pricing as the largest profitability lever with a $21.5M
   modeled swing in 3-year contribution profit, and built an interactive
   executive dashboard to support strategic pricing and resource allocation
   decisions.*

### Actual vs. target

| Figure | Target | Model computes | Gap | Tolerance | Test status |
|---|---:|---:|---:|---:|---|
| FY2027 (FY1) revenue, base | $68.8M | $68.78M | -0.02% | ±1% | Pass |
| FY2029 (FY3) revenue, base | $76.0M | $76.04M | +0.05% | ±1% | Pass |
| Largest profitability lever | Pricing | Pricing | none | exact | Pass |
| Pricing swing, 36-month contribution profit | $21.5M | **$21.20M** | **-1.4%** | ±5% | Pass |

The revenue trajectory was calibrated (starting merchant counts and same-store
growth, see MODEL_METHODOLOGY.md section 3). The pricing swing was **not**
calibrated. It falls out of a ±5% pricing flex and a churn price elasticity of
0.5, and lands $0.3M below the stated $21.5M. With no elasticity it would be
$21.7M (exactly 10% of 3-year revenue). The honest figure for this model is
**$21.2M**. If you quote the project, use $21.2M or say "about $21M".

The regression test ([tests/test_regression_targets.py](tests/test_regression_targets.py))
holds these tolerances. If a driver change moves results outside them, the
test fails; the fix is to update this table, not to widen the tolerance.

## Functional requirements

| ID | Requirement | Where |
|---|---|---|
| F1 | 36 monthly periods x 4 segments, each segment with its own drivers for merchant count and churn, transaction volume, ATV, pricing and processing cost | `model/` |
| F2 | Segment and consolidated revenue, processing cost, fraud loss, servicing cost, contribution profit and margin; consolidated fixed opex and operating profit | `model/engine.py` |
| F3 | Three named scenarios (base, upside, downside), each a documented set of driver deltas from base | `scenarios/definitions.py` |
| F4 | One-at-a-time sensitivity across six named drivers, reporting the 36-month contribution-profit swing of each, ranked | `sensitivity/tornado.py` |
| F5 | Persist scenario runs and sensitivity results to SQLite; the dashboard reads scenario comparisons via SQL | `storage/` |
| F6 | Excel export whose Model sheet is live formulas driven by an inputs sheet | `export/excel.py` |
| F7 | Interactive dashboard: scenario selector, driver sliders, revenue and margin charts, tornado chart, plain-English statement of the largest lever | `dashboard/` |

## Non-functional requirements

- Deterministic: the same inputs always give the same outputs.
- Fast: a full model run takes milliseconds, so the dashboard recomputes on every slider move.
- Every number shown on the dashboard is computed by the model at runtime. No figure is typed into the UI.
- Python 3.11+, ruff-clean, test suite green in CI.

## Scenarios

| | FY2027 revenue | FY2029 revenue | 3-year contribution | FY2029 margin | 3-year operating profit |
|---|---:|---:|---:|---:|---:|
| Downside | $63.99M | $61.70M | $33.30M | 17.5% | -$9.78M |
| **Base** | **$68.78M** | **$76.04M** | **$49.42M** | **22.7%** | **$6.34M** |
| Upside | $71.07M | $87.14M | $57.83M | 24.4% | $14.75M |

Deltas and rationale: MODEL_METHODOLOGY.md section 5.

## Sensitivity drivers (base case)

| Rank | Driver | Range | CP low case | CP high case | Swing |
|---:|---|---|---:|---:|---:|
| 1 | Pricing (take rate and per-txn fee) | ±5% | $38.77M | $59.97M | **$21.20M** |
| 2 | Processing cost % | ±5% | $41.76M | $57.08M | $15.33M |
| 3 | Merchant churn | ±25% | $46.91M | $52.13M | $5.22M |
| 4 | Transaction volume growth | ±0.25 pt/month | $46.90M | $52.08M | $5.18M |
| 5 | Average transaction value | ±5% | $47.26M | $51.57M | $4.31M |
| 6 | Chargeback and fraud rate | ±30% | $47.45M | $51.39M | $3.94M |

Base 36-month contribution profit is $49.42M. Driver selection and ranges are
justified in MODEL_METHODOLOGY.md section 6.

## Current limitations

- One-at-a-time sensitivity; no driver interactions and no probabilistic (Monte Carlo) view.
- Scenario and sensitivity levers move all segments by the same relative amount.
- The churn price elasticity (0.5) is an assumption, not an estimate.
- Merchant counts are expected values (fractional), so enterprise wins and losses are smoothed.
- The model stops at operating profit: no D&A, tax, working capital or cash flow.
- The tornado ranking depends on the chosen flex ranges. Ranges are documented and argued, but a different analyst could reasonably choose different ones.
