"""
PULSE — Payments Revenue Forecasting & Strategic Profitability Model
(Streamlit deployment)

Reads the committed, already-computed pipeline outputs under data/
(model_base.json, scenarios.json, sensitivity.json, backtest.json) — the
same artifacts the static dashboard/ reads. Nothing here is recomputed
live or invented; every number shown came from an actual run of
run_pipeline.sh. All data is a synthetic, illustrative model of a
hypothetical payments business — see README.md.
"""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(
    page_title="PULSE — Payments Revenue Forecasting & Profitability Model",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_json(name: str):
    with open(DATA_DIR / name) as f:
        return json.load(f)


model_base = load_json("model_base.json")
scenarios = load_json("scenarios.json")
sensitivity = load_json("sensitivity.json")
backtest = load_json("backtest.json")

SEGMENT_ORDER = ["small_business", "mid_market", "enterprise", "marketplace_platform"]
SEGMENT_LABELS = {k: model_base["segments"][k]["label"] for k in SEGMENT_ORDER}
SCENARIO_COLORS = {"base": "#1b2a4a", "upside": "#0aac23", "downside": "#b23030"}

# ---------------------------------------------------------------- styling --

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

    html, body, [class*="css"]  { font-family: 'Inter', sans-serif; }
    .pulse-mono { font-family: 'IBM Plex Mono', monospace; }

    :root {
        --ink: #11161f;
        --slate: #4a5568;
        --slate-light: #8a94a6;
        --line: #e4e7ec;
        --blue: #1b2a4a;
        --blue-soft: #eef2fd;
        --amber: #b7791f;
        --amber-soft: #fbf3e4;
        --green: #1a7f52;
        --green-soft: #e8f6ee;
        --red: #b23030;
        --red-soft: #fbe9e9;
    }

    .main .block-container { padding-top: 1.5rem; max-width: 1200px; }

    .pulse-banner {
        background: var(--blue-soft);
        border: 1px solid #cfdcf7;
        color: var(--ink);
        border-radius: 6px;
        padding: 10px 16px;
        font-size: 13.5px;
        margin-bottom: 1.4rem;
    }

    .pulse-title { font-size: 28px; font-weight: 700; letter-spacing: -0.02em; color: var(--ink); margin-bottom: 0; }
    .pulse-subtitle { font-size: 15px; color: var(--slate); margin-top: 2px; margin-bottom: 1.6rem; max-width: 780px; line-height: 1.5; }

    div[data-testid="stMetric"] {
        background: #fff;
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 14px 16px 10px 16px;
    }
    div[data-testid="stMetricLabel"] { font-size: 12.5px; color: var(--slate); font-weight: 500; }
    div[data-testid="stMetricValue"] { font-size: 22px; color: var(--ink); font-weight: 700; }

    .pulse-section-label {
        font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em;
        color: var(--slate-light); margin-top: 2.2rem; margin-bottom: 0.4rem;
    }

    .pulse-assumption-note {
        font-size: 12.5px; color: var(--slate-light); margin-top: 0.3rem; font-style: italic;
    }
    .pulse-scenario-note {
        font-size: 13px; color: var(--slate); background: #f8f7f4; border-left: 3px solid var(--line);
        padding: 10px 14px; margin: 0.6rem 0 1.2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ header --

st.markdown(
    '<div class="pulse-banner">◆ All figures on this page are computed from a '
    "synthetic, illustrative model of a hypothetical payments business — not "
    "real Stripe data or any real company's financials.</div>",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="pulse-title">PULSE — Payments Revenue Forecasting &amp; '
    "Strategic Profitability Model</div>",
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="pulse-subtitle">A driver-based 3-year model of a payments '
    "business across four customer segments — base/upside/downside scenarios, "
    "a tornado sensitivity sweep across six key drivers, and a backtest of "
    "the forecasting method itself, all computed from documented "
    "assumptions.</div>",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------- top KPIs --

annual = model_base["annual_summary"]
y1, y3 = annual[0], annual[2]
growth_pct = (y3["total_revenue"] - y1["total_revenue"]) / y1["total_revenue"] * 100
cm_pct_y3 = y3["total_contribution_margin"] / y3["total_revenue"] * 100

c1, c2, c3, c4 = st.columns(4)
c1.metric("Year-1 payment volume", f"${y1['total_volume']/1e9:.2f}B")
c2.metric("Year-1 net revenue", f"${y1['total_revenue']/1e6:.1f}M")
c3.metric("Year-3 contribution margin %", f"{cm_pct_y3:.1f}%")
c4.metric("Revenue growth, Y1→Y3", f"{growth_pct:+.1f}%")
st.markdown(
    '<div class="pulse-assumption-note">All four figures are base-case, '
    "computed from the 36-month driver-based model in model/build_model.py "
    "— see README.md for every underlying assumption.</div>",
    unsafe_allow_html=True,
)

# --------------------------------------------------------- scenario picker --

st.markdown('<div class="pulse-section-label">Revenue &amp; contribution-profit forecast, by scenario</div>', unsafe_allow_html=True)

scenario_choice = st.radio(
    "Scenario:", ["base", "upside", "downside"], horizontal=True,
    format_func=lambda s: s.capitalize(), label_visibility="collapsed",
)
scen = scenarios[scenario_choice]
st.markdown(
    f'<div class="pulse-scenario-note"><b style="color:{SCENARIO_COLORS[scenario_choice]}">'
    f'{scenario_choice.upper()}</b> — {scen["description"]}</div>',
    unsafe_allow_html=True,
)

months_df = pd.DataFrame(scen["company_months"])
left, right = st.columns([3, 2])

with left:
    chart_df = months_df.set_index("month")[["total_revenue"]]
    chart_df.columns = ["Revenue"]
    st.line_chart(chart_df, color=[SCENARIO_COLORS[scenario_choice]], height=320)
    st.caption("Monthly revenue, 36 months (model month 1–36).")

with right:
    annual_df = pd.DataFrame(scen["annual_summary"])
    show_df = annual_df.copy()
    for col in ["total_revenue", "total_contribution_margin", "total_opex", "contribution_profit"]:
        show_df[col] = show_df[col].map(lambda v: f"${v:,.0f}")
    st.dataframe(
        show_df.rename(columns={
            "year": "Year", "total_revenue": "Revenue",
            "total_contribution_margin": "Contribution margin",
            "total_opex": "Opex", "contribution_profit": "Contribution profit",
        }),
        hide_index=True, width="stretch",
    )

# --------------------------------------------------- scenario comparison ---

st.markdown('<div class="pulse-section-label">Scenario comparison — Year 3</div>', unsafe_allow_html=True)
compare_rows = []
for name in ("base", "upside", "downside"):
    y3s = scenarios[name]["annual_summary"][2]
    compare_rows.append({
        "Scenario": name.capitalize(),
        "Revenue": y3s["total_revenue"],
        "Contribution margin": y3s["total_contribution_margin"],
        "Contribution profit": y3s["contribution_profit"],
    })
compare_df = pd.DataFrame(compare_rows).set_index("Scenario")
st.bar_chart(compare_df, color=["#1b2a4a", "#5b7bbf", "#0aac23"], height=300)

# ------------------------------------------------------------- sensitivity --

st.markdown('<div class="pulse-section-label">Sensitivity analysis — 3-year contribution profit</div>', unsafe_allow_html=True)
st.caption(
    f"Each of 6 drivers varied one at a time, holding all others at base "
    f"case; full model recomputed each time. Base case 3-year contribution "
    f"profit: ${sensitivity['base_case_3yr_contribution_profit']:,.0f}."
)

sens_rows = []
for d in sensitivity["drivers"]:
    sens_rows.append({
        "Driver": d["label"],
        "Low case swing": d["low_case_swing"],
        "High case swing": d["high_case_swing"],
    })
sens_df = pd.DataFrame(sens_rows).set_index("Driver")
sens_df = sens_df.reindex(sens_df.abs().max(axis=1).sort_values(ascending=True).index)
st.bar_chart(sens_df, color=["#b23030", "#0aac23"], height=320, stack=False)

# ------------------------------------------------------- segment economics --

st.markdown('<div class="pulse-section-label">Segment-level economics (Year 3, base case)</div>', unsafe_allow_html=True)

seg_rows = []
for seg_key in SEGMENT_ORDER:
    seg = model_base["segments"][seg_key]
    ltv = model_base["ltv"][seg_key]
    y3_months = seg["months"][24:36]
    y3_revenue = sum(m["revenue"] for m in y3_months)
    y3_volume = sum(m["volume"] for m in y3_months)
    y3_cm = sum(m["contribution_margin"] for m in y3_months)
    seg_rows.append({
        "Segment": seg["label"],
        "Take rate": f"{seg['take_rate']*100:.2f}%",
        "Churn / mo": f"{ltv['monthly_churn_rate']*100:.2f}%",
        "Y3 volume": f"${y3_volume:,.0f}",
        "Y3 revenue": f"${y3_revenue:,.0f}",
        "Y3 contribution margin": f"${y3_cm:,.0f}",
        "CAC": f"${ltv['cac']:,.0f}",
        "LTV": f"${ltv['ltv']:,.0f}",
        "LTV:CAC": f"{ltv['ltv_to_cac_ratio']:.1f}×",
        "CAC payback (mo)": f"{ltv['cac_payback_months']:.1f}",
    })
st.dataframe(pd.DataFrame(seg_rows), hide_index=True, width="stretch")
st.markdown(
    '<div class="pulse-assumption-note">LTV = avg. monthly contribution '
    "margin per merchant ÷ monthly churn rate — a standard SaaS/payments "
    "approximation, not an exact discounted-cash-flow calculation.</div>",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------- backtest --

st.markdown('<div class="pulse-section-label">Backtest — forecast error check</div>', unsafe_allow_html=True)
bc1, bc2 = st.columns([1, 3])
bc1.metric("MAPE (held-out 12 months)", f"{backtest['mape_pct']:.2f}%")
bc2.write(backtest["method"])

bt_df = pd.DataFrame(backtest["forecast_rows"]).set_index("month")[["actual_revenue", "forecast_revenue"]]
bt_df.columns = ["Actual (full model)", "Forecast (trend+seasonal)"]
st.line_chart(bt_df, color=["#1b2a4a", "#f47230"], height=280)
st.caption(
    "Forecast fit on months 1–24 only (linear trend on de-seasonalized "
    "revenue, re-seasonalized), then compared to the fully-specified "
    "model's actual output for months 25–36 — a real computed comparison, "
    "not an asserted accuracy figure."
)

# ------------------------------------------------------------------ sidebar --

with st.sidebar:
    st.markdown("### About PULSE")
    st.write(
        "A payments business has to plan growth, pricing, and profitability "
        "across customer segments with very different unit economics at the "
        "same time. PULSE builds a driver-based 3-year model of that "
        "business, with named scenarios, a sensitivity read on what "
        "actually moves the number, and a backtest of the forecasting "
        "method — the kind of model a strategic-finance team would put in "
        "front of leadership."
    )
    st.markdown("### Methodology")
    st.markdown(
        """
- **Segments:** Small Business, Mid-Market, Enterprise, Marketplace/Platform
  — each with its own take rate, processing cost rate, growth rate, churn
  rate, and CAC.
- **Scenarios:** base / upside / downside, each an explicit, documented
  delta to pricing, growth, churn, processing cost, and opex growth — not
  the base case scaled by a multiplier.
- **Sensitivity:** 6 drivers varied one at a time around base case.
- **Backtest:** linear trend fit on months 1–24, projected to months
  25–36, compared to the fully-specified model.
        """
    )
    st.markdown("### Links")
    st.markdown("[Source on GitHub](https://github.com/devsp18/pulse-finance)")
    st.markdown("[Sibling project: FUSE](https://github.com/devsp18/fuseai)")
    st.caption("Full architecture writeup, assumptions table, and honest limitations: see README.md and STATUS.md in the repo.")
