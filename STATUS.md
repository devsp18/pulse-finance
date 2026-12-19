# PULSE — build status

Written at the end of the build session. Honest account of what was built,
run, and verified — not a sales pitch.

## What was built and verified to work

Everything in the spec was built and actually executed in this session via
`./run_pipeline.sh`, with real output (not estimated):

- **Business assumptions**: `model/business_assumptions.py` defines 4
  segments, seasonality, corporate opex, 3 scenario deltas, and 6
  sensitivity ranges — all stated modeling assumptions for a synthetic
  payments business, documented inline and in README's assumptions table.
- **3-year driver-based model**: `model/build_model.py` ran and produced
  `data/model_base.json` — a real 36-month, 4-segment computation (not
  hardcoded), including CAC/LTV per segment. On this run: Year-1 revenue
  **$68.8M**, Year-3 revenue **$76.0M**, Year-1 contribution profit
  **+$1.8M**, Year-3 contribution profit **+$2.0M**. LTV:CAC ratios landed
  in a defensible 4.2×–5.3× range across all 4 segments after calibration
  (the first-pass CAC assumptions produced unrealistic 45×–138× ratios and
  were revised during this session — noted here deliberately as an example
  of catching an implausible modeling output before it reached the
  dashboard, not hiding it).
- **Scenario analysis**: `model/scenarios.py` ran and produced
  `data/scenarios.json` — base, upside, and downside each computed
  independently through the full model with their own documented
  assumption deltas. On this run: Year-3 contribution profit ranges from
  **+$15.2M (upside)** to **+$2.0M (base)** to **−$10.7M (downside)**, a
  believable spread driven by genuinely different per-scenario assumptions.
- **Sensitivity analysis**: `model/sensitivity.py` ran a real one-at-a-time
  sweep across 6 drivers and produced `data/sensitivity.json`. On this run,
  ranked by swing in 3-year contribution profit: take rate (largest, ~$21.5M
  swing) > processing cost rate (~$14.3M) > volume growth (~$11.0M) > churn
  (~$9.1M) > corporate opex growth (~$8.0M) > CAC, reported separately as
  3yr cash spend (~$2.3M) — a sensible ordering (pricing and variable cost
  dominate; CAC is comparatively small relative to in-period contribution
  profit for this model's segment mix).
- **Backtest**: `model/backtest.py` ran a real OLS trend+seasonal fit on
  months 1–24 only, projected to months 25–36, and compared against the
  fully-specified model's actual output for those months. **MAPE: 0.53%**
  on this run — low, which is expected and was checked rather than assumed:
  the underlying 3-year model's growth curves are smooth (compounding
  growth/churn plus a fixed seasonality index, no injected noise), so a
  linear trend approximates them closely over a 12-month horizon. This is
  disclosed here rather than presented as proof of a universally accurate
  method.
- **Dashboard**: `model/build_dashboard_data.py` ran and bundled all four
  JSON outputs into `dashboard/data.js`. The HTML/CSS/JS was written,
  checked for JS syntax validity (`node --check`), and every data access
  path in `app.js` was traced against the actual bundled JSON structure.
  **Not independently confirmed by rendering in a browser this session**
  (no local browser tool was available against a `file://` or
  `localhost` URL in this environment) — see "what to check before a live
  demo" below.
- **Streamlit app**: `streamlit_app.py` was run through
  `streamlit.testing.v1.AppTest` (zero exceptions, 5 `st.metric` widgets
  and 2 `st.dataframe` widgets rendered from real data) and separately
  started as a live server, which answered **HTTP 200** — both checks
  passed in this session.
- **Incremental commits**: pushed to `origin/main` at 4 points across the
  build (model + scenarios + sensitivity + backtest; dashboard; Streamlit
  app; this file), so no completed work depends on this session continuing
  uninterrupted.

## What was simplified or left incomplete

- **The static dashboard was not visually rendered in this session.** The
  JSON data shapes, SVG construction, and event wiring in `app.js` were
  checked line-by-line against the bundled `data.js`, and the file parses
  as valid JavaScript, but no screenshot or live DOM render confirmed the
  charts draw correctly pixel-for-pixel (e.g. tornado bar widths staying
  within their track, axis labels not overlapping at small widths).
  **Before a live demo**, open `dashboard/index.html` directly in a browser
  once and sanity-check the scenario toggle, the tornado chart, and the
  backtest chart render as expected.
- **Opex and CAC figures are the least-constrained assumptions.**
  Corporate opex ($1.45M/mo base) was tuned specifically to produce a
  modestly profitable, slowly improving base case rather than derived from
  any external benchmark — defensible as "chosen so the model tells a
  coherent growth-with-operating-leverage story," not as a researched
  figure. Flagged here rather than presented as empirically grounded.
- **No real macroeconomic or competitive data informs the scenario
  deltas** (e.g. the downside case's take-rate and churn deltas are
  illustrative magnitudes, not calibrated to a specific historical
  downturn). This is consistent with the project's stated scope (an
  illustrative model), but worth saying plainly if asked "where did these
  numbers come from."
- **Segment attributable opex** is modeled as a fixed percentage of each
  segment's own contribution margin rather than from any activity-based
  costing — a simplification stated in the model code's comments.
- **No Monte Carlo / probabilistic simulation** was built — the sensitivity
  analysis is a deterministic one-at-a-time sweep, not a full joint
  distribution over all drivers. This matches the spec (tornado-chart-style
  sensitivity), but is worth naming as a possible extension.

## Suggested next steps

1. Open `dashboard/index.html` in a browser once before presenting it, to
   visually confirm the scenario toggle, tornado chart, and backtest chart
   render as intended (see above — this is the one verification step this
   session could not complete).
2. Deploy `streamlit_app.py` to Streamlit Community Cloud pointed at this
   repo (`devsp18/pulse-finance`), matching FUSE's deployment.
3. If challenged on the opex/CAC assumptions in an interview, lead with the
   calibration story already in this file (the first-pass CAC assumptions
   produced implausible 45×–138× LTV:CAC ratios and were revised down to a
   4–5× range) — it's a stronger answer than claiming the numbers were
   right the first time.
4. Consider adding a probabilistic (Monte Carlo) sensitivity pass as a
   stretch extension if time allows before the interview.
