# Architecture

PULSE is a small Python package with one engine and several consumers. The
engine is pure (inputs in, DataFrames out), so scenarios, the sensitivity
analysis, the SQLite store, the Excel export and the dashboard all call the
same code path. No figure is computed twice in two different ways, except the
Excel formulas, which the test suite checks against the engine.

```mermaid
flowchart LR
    subgraph inputs["Inputs"]
        D["model/drivers.py<br/>segment drivers,<br/>global drivers, levers"]
    end

    subgraph core["Engine"]
        F["model/formulas.py<br/>pure roll-up formulas"]
        E["model/engine.py<br/>36 months x 4 segments<br/>-> segment, consolidated,<br/>annual frames"]
    end

    subgraph analysis["Analysis"]
        S["scenarios/definitions.py<br/>base, upside, downside<br/>(lever deltas)"]
        T["sensitivity/tornado.py<br/>6 drivers, low/high,<br/>36-month CP swing"]
    end

    subgraph outputs["Outputs"]
        B["storage/build.py"]
        Q[("data/pulse.db<br/>SQLite")]
        X["export/excel.py<br/>output/pulse_model.xlsx<br/>(live formulas)"]
        UI["dashboard/app.py<br/>Streamlit + Plotly"]
    end

    D --> E
    F --> E
    E --> S
    E --> T
    S --> B
    T --> B
    B --> Q
    D --> X
    S --> X
    T --> X
    Q -- "SQL roll-ups" --> UI
    E -- "live reruns for sliders" --> UI
    T --> UI
```

## Modules

| Path | Responsibility |
|---|---|
| `model/drivers.py` | Frozen dataclasses: `SegmentDrivers` (13 drivers per segment), `GlobalDrivers` (seasonality, elasticity, fixed opex), `Levers` (uniform adjustments), `ModelInputs`. The only place base-case numbers live. |
| `model/formulas.py` | Pure functions for each roll-up step (merchants, TPV, revenue, processing cost, fraud, servicing, contribution, margin, effective churn). Unit-tested against hand calculations. |
| `model/engine.py` | `run_model(inputs) -> ModelResult` with `segment_monthly` (144 rows), `consolidated_monthly` (36 rows) and `annual` (fiscal-year totals by segment and total). |
| `scenarios/definitions.py` | Three `Scenario` objects, each a narrative plus a `Levers` delta. `run_scenario`, `run_all_scenarios`. |
| `sensitivity/tornado.py` | Six `SensitivityDriver` definitions (low/high levers, range label, rationale) and `run_tornado(inputs)`, which layers each flex on top of the given case via `Levers.combine`. |
| `storage/db.py` | SQLite schema (`scenario_run`, `segment_month`, `company_month`, `sensitivity_result`), writers and the SQL roll-up queries the dashboard reads. |
| `storage/build.py` | CLI: run all scenarios and the tornado, write `data/pulse.db`, optionally the Excel workbook. |
| `export/excel.py` | Writes a workbook: `Drivers` (inputs), `Model` (every month and segment as Excel formulas), `Summary` (SUMIF fiscal-year roll-up), plus `Scenarios` and `Sensitivity` value sheets. |
| `dashboard/` | `app.py` (page), `data.py` (cached model and SQL access), `charts.py` (Plotly figures), `components.py` (HTML cards), `theme.py` (design tokens, Plotly template, CSS for the app's own components). Native widget theming is in `.streamlit/config.toml`. |

## Data flow for one dashboard interaction

1. The user picks a scenario and moves a slider.
2. `app.py` combines the scenario's levers with the slider overrides (`Levers.combine`).
3. `data.model(levers)` runs the engine (cached per lever set), and `data.tornado(levers)` reruns the six flexes around that case.
4. KPIs, charts and the plain-English summary are computed from those results.
5. The Scenarios tab reads the three stored scenarios from SQLite with SQL, so stored outputs, not just in-memory frames, are what get compared.

## SQLite schema

```mermaid
erDiagram
    scenario_run ||--o{ segment_month : has
    scenario_run ||--o{ company_month : has
    scenario_run {
        TEXT scenario_key PK
        TEXT scenario_name
        TEXT narrative
        TEXT levers_json
        TEXT created_at
    }
    segment_month {
        TEXT scenario_key FK
        INTEGER month_index
        TEXT segment
        TEXT period
        INTEGER fiscal_year
        REAL merchants
        REAL transactions
        REAL tpv
        REAL revenue
        REAL processing_cost
        REAL fraud_loss
        REAL servicing_cost
        REAL contribution_profit
    }
    company_month {
        TEXT scenario_key FK
        INTEGER month_index
        REAL fixed_opex
    }
    sensitivity_result {
        TEXT driver PK
        TEXT label
        TEXT range_label
        REAL base_cp
        REAL cp_low
        REAL cp_high
        REAL swing
        INTEGER rank
    }
```

## Testing strategy

| Test file | What it proves |
|---|---|
| `test_formulas.py` | Each formula against hand-computed values |
| `test_engine.py` | Shape (36 x 4), month-1 recomputation from raw drivers, contribution identity on every row, segment sums equal consolidated, opex step-up, lever behaviour |
| `test_scenarios.py` | Each scenario's deltas apply exactly (for example downside revenue is 97% of list-price revenue row by row), ordering downside < base < upside, internal consistency |
| `test_sensitivity.py` | Every swing equals two independent model runs, favourable case is above base, ranking, closed-form check on the pricing swing |
| `test_storage.py` | SQL roll-up equals the engine for all scenarios, rebuild is idempotent |
| `test_excel.py` | Workbook formulas, evaluated with `pycel`, reproduce engine revenue, contribution and operating profit to 1e-9 |
| `test_regression_targets.py` | Base case against the stated targets with documented tolerances |
| `test_dashboard.py` | Streamlit `AppTest`: page renders for every scenario, sliders and reset work, no exceptions |
