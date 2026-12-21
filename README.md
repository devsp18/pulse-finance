# PULSE: Payments Revenue Forecasting & Strategic Profitability Model

A 36-month, driver-based financial model of a payments business across four
merchant segments. It includes three market scenarios, a six-driver
sensitivity analysis and an interactive executive dashboard. Every figure on
the dashboard is computed from documented driver assumptions at runtime;
nothing is typed into a chart.

> **Simulated business, synthetic data.** PULSE models a fictional payments
> company. The merchants, transaction volumes, prices and costs are modeling
> assumptions at industry-plausible levels, not data from any real company.
> Every assumption and its rationale is in [MODEL_METHODOLOGY.md](MODEL_METHODOLOGY.md).

![PULSE dashboard overview](docs/screenshots/overview.png)

## The problem

A payments company's profit sits in a thin spread: it charges merchants a take
rate and pays most of that away in interchange and network fees. Leadership
needs to know which assumptions actually move profit, so pricing, cost
negotiations and go-to-market spend go where they matter. A spreadsheet with
hardcoded totals can't answer "what if pricing slips 3% while fraud rises?"

## What PULSE does

- **Driver-based forecast.** Four segments (Small Business, Mid-Market,
  Enterprise, Platforms & Marketplaces), each with 13 drivers: merchant base
  and churn, transactions per merchant, average transaction value, take rate
  and per-transaction fee, processing cost, fraud loss and servicing cost.
  These roll up month by month to revenue, contribution profit and operating
  profit.
- **Three scenarios.** Base, upside and downside, each a documented set of
  driver deltas from base.
- **Sensitivity analysis.** A tornado analysis across six drivers measures
  each one's effect on 36-month contribution profit.
- **Executive dashboard.** Switch scenarios, override drivers with sliders and
  see every KPI, chart and written takeaway update.
- **SQLite store.** Scenario runs are persisted, and the dashboard's scenario
  comparison is read back with SQL.
- **Excel export.** A workbook whose model sheet is live Excel formulas over an
  inputs sheet, tested to reproduce the Python engine exactly.

## Results (base case)

| | FY2027 | FY2028 | FY2029 | 3-year |
|---|---:|---:|---:|---:|
| Revenue | $68.78M | $72.39M | $76.04M | $217.22M |
| Contribution profit | $15.68M | $16.47M | $17.27M | $49.42M |
| Contribution margin | 22.8% | 22.8% | 22.7% | 22.8% |
| Operating profit | $1.88M | $2.12M | $2.35M | $6.34M |

**Pricing is the largest profitability lever.** A ±5% pricing move swings
3-year contribution profit by **$21.2M**, 1.4x the next driver (processing
cost, $15.3M). Pricing touches every dollar of revenue directly, while cost and
volume drivers touch only part of it.

| Scenario | FY2029 revenue | 3-year contribution | 3-year operating profit |
|---|---:|---:|---:|
| Downside | $61.70M | $33.30M | -$9.78M |
| Base | $76.04M | $49.42M | $6.34M |
| Upside | $87.14M | $57.83M | $14.75M |

[SPEC.md](SPEC.md) compares these figures with the project's stated targets
($68.8M to $76.0M revenue, $21.5M pricing swing). The revenue trajectory
matches within 0.1%. The pricing swing computes to $21.2M, 1.4% below the
stated figure, and SPEC.md explains why.

## Architecture

```mermaid
flowchart LR
    D["Drivers<br/>model/drivers.py"] --> E["Engine<br/>36 months x 4 segments"]
    E --> S["Scenarios<br/>base / upside / downside"]
    E --> T["Sensitivity<br/>6-driver tornado"]
    S --> DB[("SQLite<br/>data/pulse.db")]
    T --> DB
    D --> X["Excel export<br/>live formulas"]
    DB -- SQL --> UI["Streamlit dashboard"]
    E -- live reruns --> UI
```

More detail, including the SQLite schema: [ARCHITECTURE.md](ARCHITECTURE.md).

## Run it

Requires Python 3.11 or newer.

```bash
git clone https://github.com/devsp18/pulse-finance.git
cd pulse-finance
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

streamlit run dashboard/app.py          # dashboard at http://localhost:8501
```

The dashboard builds `data/pulse.db` on first launch. Other commands:

```bash
python -m storage.build --excel   # run all scenarios + sensitivity, write data/pulse.db and output/pulse_model.xlsx
pytest -q                         # 77 tests
ruff check . && ruff format --check .
```

A `Makefile` wraps the same commands (`make setup`, `make dashboard`, `make test`, `make excel`).

## Dashboard

| Segments | Sensitivity |
|---|---|
| ![Segments](docs/screenshots/segments.png) | ![Sensitivity](docs/screenshots/sensitivity.png) |

- **Overview:** revenue by segment, a revenue-to-operating-profit waterfall,
  computed takeaways and a recommendation.
- **Segments:** each segment's pricing, unit economics and margin.
- **Sensitivity:** the tornado chart and the reasoning behind each driver and range.
- **Scenarios:** the three stored scenarios side by side, read from SQLite.
- **Methodology:** formulas, the driver table and an Excel download.

## Project layout

```
model/          drivers, formulas, 36 x 4 engine
scenarios/      base / upside / downside definitions
sensitivity/    6-driver tornado analysis
storage/        SQLite schema, writers, SQL roll-ups, build CLI
export/         formula-driven Excel workbook
dashboard/      Streamlit app, Plotly charts, theme
tests/          77 tests (formulas, scenarios, sensitivity, SQL, Excel, targets, dashboard)
```

## Known limitations

- **Simulated business.** Results describe this model's assumptions, not a real company.
- **One-at-a-time sensitivity.** No interactions between drivers and no Monte Carlo distribution.
- **Uniform levers.** Scenarios and sensitivities move all segments by the same relative amount.
- **Assumed elasticity.** The churn response to price (0.5) is an assumption, not an estimate.
- **Stops at operating profit.** No D&A, tax, working capital or cash flow.

## License

MIT, see [LICENSE](LICENSE).
