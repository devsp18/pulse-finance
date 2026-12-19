# PULSE — Payments Revenue Forecasting & Strategic Profitability Model

PULSE is a working, end-to-end driver-based financial model of a synthetic
payments business: a 3-year, segment-level projection of payment volume,
transaction-fee revenue, processing cost, contribution margin, and opex,
with named scenarios (base/upside/downside), a tornado-chart sensitivity
sweep across six key drivers, and a backtest of the forecasting method
itself. It is a companion portfolio project to **[FUSE](https://github.com/devsp18/fuseai)**
(an AI-finance-insight verification platform), built for a Stripe Finance &
Strategy Analyst Rotational Program application — specifically to
demonstrate *"complex financial modeling," "scenario analysis,"* and
*"presentation of strategic materials for key management meetings,"*
language taken directly from Stripe's own FP&A rotational program posting.

**All data in this project is synthetic and illustrative.** `model/business_assumptions.py`
defines a fictional payments business loosely shaped like a payments
processor's own economics (take rate on processed volume, variable
processing cost, segment-level merchant churn) — chosen to be
directionally realistic, not fitted to any real company's reported
financials. **Nothing here is Stripe's real data, or any real company's
financials.** The dashboard and Streamlit app say so in a banner on every
page.

## The business problem

A payments business has to plan growth, pricing, and profitability across
customer segments at the same time — a small merchant and an enterprise
platform do not respond to a pricing change, a processing-cost shock, or a
churn increase the same way, and the segment mix shifts the company-level
number in ways a single blended model hides. Putting a credible plan in
front of leadership means: a real driver-based model (not a single
spreadsheet row scaled up), a named scenario set with documented
assumption deltas (not "base case × 1.2"), a sensitivity read on which
drivers actually move the number enough to matter, and evidence that the
forecasting approach itself has been checked against held-out data rather
than asserted. PULSE builds all four.

## Architecture / data flow

```
model/business_assumptions.py  →  model/build_model.py       →  model/scenarios.py
(synthetic segment, seasonality,   (3-year, 36-month driver-     model/sensitivity.py
 scenario & sensitivity inputs)     based model; CAC/LTV)         model/backtest.py
                                                                   (scenario, sensitivity &
                                                                    backtest computation)
                                           ↓
                                 model/build_dashboard_data.py
                                 (bundles the JSON outputs into
                                  dashboard/data.js)
                                           ↓
                        dashboard/ (static HTML/CSS/SVG)   +   streamlit_app.py
                        (GitHub Pages-deployable)              (Streamlit Cloud-deployable,
                                                                 reads the same data/*.json)
```

Run the whole thing with:

```bash
./run_pipeline.sh
```

which regenerates every file under `data/` and `dashboard/data.js` from
scratch (model build → scenarios → sensitivity → backtest → dashboard data
bundle), in order, so every number on the dashboard and in the Streamlit
app traces back to a script that was actually executed. Then open
`dashboard/index.html` directly in a browser (no server needed — all data
is inlined at build time), or run `streamlit run streamlit_app.py`.

### 1. Business assumptions (`model/business_assumptions.py`)

Defines, for 4 customer segments (Small Business, Mid-Market, Enterprise,
Marketplace/Platform): a starting monthly payment volume, an effective
blended take rate, a variable processing cost rate, a monthly volume
growth rate, a monthly merchant churn rate, average volume per merchant,
and CAC. Also defines a shared monthly seasonality index (mild Q4 lift,
mild January dip), a corporate opex base and growth rate, the
base/upside/downside scenario assumption deltas, and the sensitivity
sweep ranges. **Every number in this file is a stated modeling assumption**
about a hypothetical business — see the assumptions table below for the
full list and the rationale behind each.

### 2. Three-year driver-based model (`model/build_model.py`)

For each segment, projects volume month-by-month across 36 months:
volume compounds at the segment's growth rate, then a fraction churns out
each month, then seasonality is applied; revenue = seasonal volume × take
rate; processing cost = seasonal volume × processing cost rate;
contribution margin = revenue − processing cost. Company-level opex is a
growing fixed corporate base plus each segment's own opex share of its
contribution margin. **CAC/LTV** is computed per segment using the
standard SaaS/payments approximation `LTV = (avg. monthly contribution
margin per merchant) ÷ (monthly churn rate)`, compared against each
segment's CAC to get an LTV:CAC ratio and a CAC payback period in months —
explicitly labeled as an approximation, not a discounted cash-flow
calculation. Output is written to `data/model_base.json`.

### 3. Scenario analysis (`model/scenarios.py`)

Base, upside, and downside cases, **each with its own explicit, documented
assumption deltas** (not the base case scaled by a multiplier):

| Scenario | Take rate | Volume growth | Churn | Processing cost | Opex growth | Story |
|---|---|---|---|---|---|---|
| Base | — | — | — | — | — | Assumptions in `business_assumptions.py`, unmodified. |
| Upside | +12 bps | +0.6 pt/mo | −0.3 pt/mo | −8 bps | — | A pricing increase sticks; go-to-market execution accelerates volume growth; retention investment lowers churn; scale discounts from card networks lower processing cost. |
| Downside | −15 bps | −0.8 pt/mo | +0.4 pt/mo | +10 bps | +0.3 pt/mo | Competitive pricing pressure; macro softness slows consumer/SMB spend; competitive losses raise churn; card-network fee hikes and higher fraud losses raise processing cost; efficiency initiatives slip. |

Each scenario's full 36-month trajectory (all segments, all months) is
computed independently through the same model code — not interpolated from
the base case. Output: `data/scenarios.json`.

### 4. Sensitivity analysis (`model/sensitivity.py`)

A real, computed one-at-a-time (OAT) sweep: each of 6 drivers is varied by
a stated amount in each direction, holding every other driver at its base
case value, and the full 3-year model is recomputed each time. The
resulting swing in cumulative 3-year contribution profit (or, for CAC,
cumulative 3-year CAC cash spend — a different P&L line, reported
separately and labeled) is what the tornado chart shows, sorted by total
impact. Computed swings in this run (base case 3-year contribution profit:
see `data/sensitivity.json`):

| Driver | Range swept | Total swing in 3yr contribution profit |
|---|---|---|
| Effective take rate | ±15 bps | largest |
| Processing cost rate | ±10 bps | 2nd |
| Payment volume growth rate | ±0.5 pt/mo | 3rd |
| Merchant churn rate | ±0.4 pt/mo | 4th |
| Corporate opex growth rate | ±0.4 pt/mo | 5th |
| CAC (reported as 3yr CAC cash spend) | ±15% relative | smallest |

(Exact dollar swings are in `data/sensitivity.json` / the dashboard —
not restated here as they regenerate with every pipeline run.)

### 5. Backtest / forecast-error check (`model/backtest.py`)

Fits a simple linear trend (OLS, on de-seasonalized monthly company
revenue) using **only the first 24 months** of the fully-specified base
case model, re-applies seasonality, projects it forward 12 months, and
compares that naive forecast against the **same fully-specified model's
actual output** for months 25–36. Reports MAPE (mean absolute percentage
error) over the 12 held-out months — a real computed comparison, not an
asserted accuracy claim. The forecasting method used for the backtest
(linear trend + seasonality) is deliberately simpler than the
driver-based model itself, so this is a genuine "simple method vs.
fully-specified model" check, not the model graded against its own output.

### 6. Dashboard (`dashboard/`)

A single static HTML/CSS/JS page — **deliberately not Power BI**, for the
same reason as FUSE: Power BI's authoring experience needs the paid
Desktop application (not available in this environment), and a finished
`.pbix` report isn't viewable via a public link the way a web page is,
which matters for a portfolio piece meant to be shared with a reviewer.
The substitution preserves the same deliverable (an interactive financial
model dashboard with scenario toggles, a sensitivity tornado chart, and
segment drill-down) without a licensing or distribution dependency.

- `model/build_dashboard_data.py` bundles the four pipeline JSON outputs
  into `dashboard/data.js` as a single `window.PULSE_DATA` object, for the
  same `file://`-compatibility reason as FUSE (browsers block `fetch()` of
  local JSON under `file://`).
- Charts (revenue trend, annual revenue-vs-profit bars, the sensitivity
  tornado chart, the backtest actual-vs-forecast line) are hand-rolled
  inline SVG with real hover tooltips — no charting library.
- Sections: a plain-English problem statement, a top-line KPI strip,
  revenue/contribution-margin forecast with a base/upside/downside toggle,
  the sensitivity tornado chart, a segment-level economics table
  (volume, take rate, CAC/LTV, churn), and the backtest result.
- Shares FUSE's visual language deliberately (same restrained ink/slate
  palette plus one accent, same typographic scale, same component
  patterns for metric tiles, panels, and tables) so the two read as one
  portfolio, not unrelated one-offs.

### 7. Streamlit deployment companion (`streamlit_app.py`)

Reads the same committed `data/*.json` outputs and renders an equivalent
interactive view with `st.metric`, `st.line_chart`/`st.bar_chart`, and
`st.dataframe`, plus a scenario radio selector — same pattern as FUSE's
`streamlit_app.py`, for deployment to Streamlit Community Cloud. Verified
in this session with `streamlit.testing.v1.AppTest` (no exceptions, 5
metrics and 2 dataframes rendered) and by running the server directly and
confirming it serves HTTP 200.

## Repository layout

```
model/business_assumptions.py   synthetic segment, seasonality, scenario & sensitivity assumptions
model/build_model.py            3-year driver-based model (volume, revenue, cost, margin, CAC/LTV)
model/scenarios.py              base/upside/downside scenario computation
model/sensitivity.py            one-at-a-time sensitivity sweep (tornado chart inputs)
model/backtest.py               trend+seasonal backtest / MAPE computation
model/build_dashboard_data.py   bundles data/*.json into dashboard/data.js
dashboard/                      static HTML/CSS/SVG dashboard
data/                           generated JSON artifacts (committed — see Requirements)
streamlit_app.py                Streamlit Cloud deployment companion
run_pipeline.sh                 runs all of the above, in order
STATUS.md                       honest build status: what works, what's simplified, what's next
```

## Assumptions (for interview defensibility)

| Assumption | Value | Where |
|---|---|---|
| Segments | Small Business, Mid-Market, Enterprise, Marketplace/Platform | `model/business_assumptions.py` |
| Take rate (base case) | 2.90% / 2.35% / 1.68% / 2.05% respectively | `model/business_assumptions.py` |
| Processing cost rate (base case) | 1.50% / 1.28% / 1.09% / 1.21% respectively | `model/business_assumptions.py` |
| Monthly volume growth (base case) | 1.8% / 1.4% / 1.1% / 2.8% respectively | `model/business_assumptions.py` |
| Monthly merchant churn (base case) | 2.0% / 1.2% / 0.6% / 1.6% respectively | `model/business_assumptions.py` |
| CAC per merchant | $3,000 / $35,000 / $500,000 / $12,000 respectively | `model/business_assumptions.py` |
| Seasonality | Shared index, 0.94× (Jan) to 1.14× (Dec) | `model/business_assumptions.py` |
| Corporate opex | $1.45M/mo base, 0.4%/mo growth | `model/business_assumptions.py` |
| LTV methodology | avg. monthly contribution margin per merchant ÷ monthly churn rate | `model/build_model.py` |
| Scenario deltas | See scenario table above | `model/business_assumptions.py` |
| Sensitivity ranges | See sensitivity table above | `model/business_assumptions.py` |
| Backtest split | Train on months 1–24, test on months 25–36 | `model/business_assumptions.py` |
| Backtest method | OLS linear trend on de-seasonalized revenue | `model/backtest.py` |

Every assumption above was chosen by hand to be directionally realistic
for a payments business (e.g. lower take rate and processing cost at
larger merchant sizes, higher CAC and longer payback at larger segments,
lower churn for stickier enterprise relationships) — not derived from, or
claimed to represent, any real company's actual figures.

## Requirements

Pure standard library for the model-build pipeline (`json`, `pathlib`).
`requirements.txt` additionally lists `streamlit` and `pandas`, needed only
for the Streamlit Cloud deployment (`streamlit_app.py`); the core pipeline
does not depend on them. `data/*.json` outputs are committed (not
gitignored) so the dashboard and Streamlit app can be deployed without
re-running the pipeline — re-run `./run_pipeline.sh` any time to regenerate
them from the assumptions in `model/business_assumptions.py`.

## Relationship to FUSE

PULSE and [FUSE](https://github.com/devsp18/fuseai) are a two-project
portfolio for the same application: FUSE demonstrates AI-output
verification discipline on a budget-variance workflow; PULSE demonstrates
driver-based financial modeling, scenario/sensitivity analysis, and
forecast validation on a payments-revenue workflow. Both share the same
"no fabricated numbers, everything computed and labeled" discipline, the
same static-dashboard-over-Power-BI substitution and rationale, and the
same visual design language.
