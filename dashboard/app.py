"""PULSE executive dashboard.

streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from dashboard import charts, data
from dashboard import components as ui
from dashboard.theme import CHART_CONFIG, CSS
from model.drivers import SEGMENTS, START_DATE, Levers
from scenarios.definitions import SCENARIO_BY_KEY, SCENARIOS
from sensitivity.tornado import DRIVERS

st.set_page_config(page_title="PULSE | Payments revenue model", page_icon=":material/monitoring:", layout="wide")
st.html(CSS)

FY = {i: f"FY{START_DATE.year + i - 1}" for i in (1, 2, 3)}

# Slider definitions: session key, label, min, max, step, help. Values are percent or points.
SLIDERS = (
    ("adj_price", "Pricing (take rate and fees), %", -10.0, 10.0, 0.5, "Relative change to every segment's pricing."),
    ("adj_txn", "Transaction growth, pt per month", -0.5, 0.5, 0.05, "Added to same-store transaction growth."),
    ("adj_proc", "Processing cost, %", -10.0, 10.0, 0.5, "Relative change to interchange, network and gateway cost."),
    ("adj_churn", "Merchant churn, %", -50.0, 50.0, 5.0, "Relative change to monthly churn."),
    ("adj_atv", "Average transaction value, %", -10.0, 10.0, 0.5, "Relative change to basket size."),
    ("adj_fraud", "Chargeback and fraud rate, %", -50.0, 50.0, 5.0, "Relative change to fraud losses."),
)


def reset_drivers() -> None:
    for key, *_ in SLIDERS:
        st.session_state[key] = 0.0


def adj(key: str) -> float:
    return float(st.session_state.get(key, 0.0))


def overrides() -> Levers:
    return Levers(
        price_mult=1 + adj("adj_price") / 100,
        txn_growth_add=adj("adj_txn") / 100,
        processing_cost_mult=1 + adj("adj_proc") / 100,
        churn_mult=1 + adj("adj_churn") / 100,
        atv_mult=1 + adj("adj_atv") / 100,
        fraud_mult=1 + adj("adj_fraud") / 100,
    )


def direction(v: float, tol: float = 1e-9) -> int:
    return 0 if abs(v) < tol else (1 if v > 0 else -1)


# ---------------------------------------------------------------- header + controls
st.html(ui.nav())

c1, c2, c3 = st.columns([2.2, 1, 1], vertical_alignment="bottom")
with c1:
    scenario_key = st.segmented_control(
        "Market scenario",
        options=[s.key for s in SCENARIOS],
        format_func=lambda k: SCENARIO_BY_KEY[k].name,
        default="base",
        required=True,
        key="scenario",
    )
active = sum(adj(k) != 0 for k, *_ in SLIDERS)
with (
    c2,
    st.popover(
        f"Adjust drivers ({active})" if active else "Adjust drivers",
        icon=":material/tune:",
        width="stretch",
    ),
):
    st.caption("Changes layer on top of the selected scenario and update every view.")
    for key, label, lo, hi, step, help_ in SLIDERS:
        st.slider(
            label, lo, hi, value=0.0, step=step, key=key, help=help_, format="%+.2f" if key == "adj_txn" else "%+.1f"
        )
with c3:
    st.button(
        "Reset drivers", icon=":material/restart_alt:", on_click=reset_drivers, disabled=not active, width="stretch"
    )

scenario = SCENARIO_BY_KEY[scenario_key]
levers = scenario.levers.combine(overrides())
res = data.model(levers)
base = data.model(Levers())
torn = data.tornado(levers)

fy1, fy3 = res.fiscal_year(1), res.fiscal_year(3)
cagr = (fy3.revenue / fy1.revenue) ** 0.5 - 1
cp_total = res.total_contribution_profit
op_total = float(res.consolidated_monthly.operating_profit.sum())
cp_margin_3y = cp_total / res.total_revenue
top, second = torn.iloc[0], torn.iloc[1]
is_base = scenario_key == "base" and not active

# ---------------------------------------------------------------- hero
label = scenario.name + (" + custom drivers" if active else "")
verb = "grows" if fy3.revenue >= fy1.revenue else "declines"
st.html(
    ui.hero(
        f"36-month forecast  ·  {FY[1]} to {FY[3]}  ·  {label} case",
        f"Revenue {verb} from <em>{ui.money(fy1.revenue)}</em> to <em>{ui.money(fy3.revenue)}</em>",
        f"A driver-based model of four merchant segments. Contribution profit totals {ui.money(cp_total)} over "
        f"three years at a {cp_margin_3y:.1%} margin, and {top.label.split(' (')[0].lower()} "
        "is the largest lever on it.",
    )
)

# ---------------------------------------------------------------- KPI row
cp_vs_base = cp_total - base.total_contribution_profit
op_vs_base = op_total - float(base.consolidated_monthly.operating_profit.sum())
margin_change = (fy3.contribution_margin - fy1.contribution_margin) * 100
opex_total = float(res.consolidated_monthly.fixed_opex.sum())
st.html(
    ui.grid(
        [
            ui.kpi_card(
                f"{FY[3]} revenue",
                ui.money(fy3.revenue),
                ui.delta_pill(f"{cagr:+.1%} CAGR", direction(cagr)),
                f"from {ui.money(fy1.revenue)} in {FY[1]}",
            ),
            ui.kpi_card(
                "3-year contribution profit",
                ui.money(cp_total),
                ui.delta_pill("Base case", 0)
                if is_base
                else ui.delta_pill(f"{ui.signed_money(cp_vs_base)} vs base", direction(cp_vs_base, 1)),
                "after processing, fraud and servicing",
            ),
            ui.kpi_card(
                f"{FY[3]} contribution margin",
                f"{fy3.contribution_margin:.1%}",
                ui.delta_pill(f"{margin_change:+.1f} pt", direction(round(margin_change, 1))),
                f"vs {fy1.contribution_margin:.1%} in {FY[1]}",
            ),
            ui.kpi_card(
                "3-year operating profit",
                ui.money(op_total),
                ui.delta_pill("Base case", 0)
                if is_base
                else ui.delta_pill(f"{ui.signed_money(op_vs_base)} vs base", direction(op_vs_base, 1)),
                f"after {ui.money(opex_total)} fixed opex",
            ),
        ],
        4,
    )
)

st.write("")
tab_overview, tab_segments, tab_sens, tab_scen, tab_method = st.tabs(
    ["Overview", "Segments", "Sensitivity", "Scenarios", "Methodology"]
)


def chart_header(title: str, sub: str) -> None:
    st.html(f'<div class="pl-ctitle">{title}</div><div class="pl-csub">{sub}</div>')


# ---------------------------------------------------------------- overview
with tab_overview:
    left, right = st.columns([1.55, 1], gap="medium")
    with left, st.container(border=True):
        chart_header("Monthly revenue by segment", "Stacked, USD. Q4 lift reflects holiday seasonality.")
        st.plotly_chart(charts.revenue_trajectory(res), config=CHART_CONFIG, width="stretch")
    with right, st.container(border=True):
        chart_header("Where 3-year revenue goes", "Revenue to operating profit, USD.")
        st.plotly_chart(charts.profit_bridge(res), config=CHART_CONFIG, width="stretch")

    seg_cp = res.segment_monthly.groupby("segment").contribution_profit.sum()
    seg_rev = res.segment_monthly.groupby("segment").revenue.sum()
    lead_seg = seg_cp.idxmax()
    labels = {s.key: s.label for s in SEGMENTS}
    proc_share = res.consolidated_monthly.processing_cost.sum() / res.total_revenue
    takeaways = [
        f"<b>{top.label.split(' (')[0]} is the biggest lever.</b> A {top.range_label} move swings 3-year "
        f"contribution profit by {ui.money(top.swing)}, {top.swing / second.swing:.1f}x the next driver "
        f"({second.label.lower()}).",
        f"<b>Processing cost absorbs {proc_share:.0%} of revenue.</b> Interchange and network fees are the "
        "largest cost line, so small changes in network pricing reach the bottom line quickly.",
        f"<b>{labels[lead_seg]} is the largest profit pool</b> at {ui.money(seg_cp[lead_seg])} of contribution "
        f"({seg_cp[lead_seg] / seg_rev[lead_seg]:.0%} margin), on published pricing with less negotiation.",
        f"<b>Fixed opex of {ui.money(opex_total)} leaves {ui.money(op_total)} operating profit</b>, so the "
        "business is thin below contribution; that is why pricing discipline matters.",
    ]
    st.write("")
    a, b = st.columns([1.55, 1], gap="medium")
    with a:
        st.html(ui.card('<div class="pl-ctitle">Key takeaways</div>' + ui.numbered_list(takeaways)))
    with b:
        by_driver = torn.set_index("driver")
        pricing, growth = by_driver.loc["pricing"], by_driver.loc["txn_growth"]
        cut = 1 - next(d for d in DRIVERS if d.key == "pricing").low.price_mult
        st.html(
            ui.insight(
                "Recommendation",
                f"Protect price before chasing volume. A {cut:.0%} pricing concession costs "
                f"<b>{ui.money(abs(pricing.delta_low))}</b> of contribution over three years, about "
                f"{abs(pricing.delta_low) / growth.delta_high:.0f}x what 0.25 pt/month faster transaction growth "
                f"adds ({ui.money(growth.delta_high)}). Pricing and network-cost negotiations deserve the senior "
                "time; volume programs should be judged against that bar.",
            )
        )
        c = res.consolidated_monthly
        st.write("")
        st.html(
            ui.card(
                '<div class="pl-ctitle">Model at a glance</div>'
                '<div class="pl-stats" style="grid-template-columns:repeat(2,1fr);border:none;padding-top:14px">'
                + "".join(
                    f'<div><div class="pl-stat-label">{k}</div><div class="pl-stat-value">{v}</div></div>'
                    for k, v in (
                        ("3-year payment volume", f"${c.tpv.sum() / 1e9:,.2f}B"),
                        ("Blended take rate", f"{res.total_revenue / c.tpv.sum():.2%}"),
                        (f"Merchants, end {FY[3]}", f"{c.merchants.iloc[-1]:,.0f}"),
                        ("Transactions, 3 years", f"{c.transactions.sum() / 1e6:,.0f}M"),
                    )
                )
                + "</div>"
            )
        )

# ---------------------------------------------------------------- segments
with tab_segments:
    seg = res.segment_monthly
    seg_fy3 = res.annual.query("fiscal_year == 3 and segment != 'total'").set_index("segment")
    seg_fy1 = res.annual.query("fiscal_year == 1 and segment != 'total'").set_index("segment")
    seg_growth = (seg_fy3.revenue / seg_fy1.revenue) ** 0.5 - 1
    margins = seg_cp / seg_rev
    badges = {seg_cp.idxmax(): "Largest profit pool"}
    badges.setdefault(margins.idxmax(), "Highest margin")
    badges.setdefault(seg_growth.idxmax(), "Fastest growing")

    cards = []
    for s in SEGMENTS:
        start = seg[(seg.segment == s.key) & (seg.month_index == 1)].iloc[0]
        cards.append(
            ui.segment_card(
                s.key,
                s.label,
                s.description,
                [
                    f"{s.take_rate_pct * levers.price_mult:.2%} + ${s.fee_per_txn * levers.price_mult:.2f}",
                    f"ATV ${start.avg_txn_value:,.0f}",
                    f"Churn {s.monthly_churn * levers.churn_mult:.1%}/mo",
                    f"{start.merchants:,.0f} merchants",
                ],
                [
                    (f"{FY[3]} revenue", ui.money(seg_fy3.loc[s.key].revenue)),
                    ("Contribution margin", f"{margins[s.key]:.1%}"),
                    ("3-yr contribution", ui.money(seg_cp[s.key])),
                ],
                badges.get(s.key, ""),
            )
        )
    st.html(ui.grid(cards, 2))
    st.write("")
    a, b = st.columns(2, gap="medium")
    with a, st.container(border=True):
        chart_header("3-year contribution profit by segment", "USD, with contribution margin.")
        st.plotly_chart(charts.segment_contribution(res), config=CHART_CONFIG, width="stretch")
    with b, st.container(border=True):
        chart_header("Contribution margin over time", "Monthly, by segment.")
        st.plotly_chart(charts.margin_by_segment(res), config=CHART_CONFIG, width="stretch")

# ---------------------------------------------------------------- sensitivity
with tab_sens:
    st.html(
        ui.insight(
            "Largest profitability lever",
            f"<b>{top.label}</b> moves 3-year contribution profit by <b>{ui.money(top.swing)}</b> across a "
            f"{top.range_label} range, from {ui.money(top.cp_low)} to {ui.money(top.cp_high)}. That is "
            f"{top.swing / second.swing:.1f}x the swing from {second.label.lower()} "
            f"({ui.money(second.swing)}). Pricing touches every dollar of revenue; cost and volume drivers touch "
            "only part of it.",
        )
    )
    st.write("")
    with st.container(border=True):
        chart_header(
            "Tornado: 36-month contribution profit",
            f"One driver at a time around {ui.money(top.base_cp)} ({label.lower()} case). "
            "Bars show the change from that baseline.",
        )
        st.plotly_chart(charts.tornado(torn), config=CHART_CONFIG, width="stretch")
    st.html(
        ui.section("Why these six drivers", "Each is flexed across a range it could plausibly move in three years.")
    )
    why = {d.key: d.why for d in DRIVERS}
    st.html(
        ui.grid(
            [
                ui.card(
                    f'<div class="pl-card-head"><div class="pl-ctitle">{r.label.split(" (")[0]}</div>'
                    f'<span class="pl-badge">#{r.rank}</span></div>'
                    f'<div class="pl-stat-value" style="font-size:22px;margin:10px 0 2px">{ui.money(r.swing)}</div>'
                    f'<div class="pl-stat-label">swing across {r.range_label}</div>'
                    f'<div class="pl-card-text" style="margin-bottom:0">{why[r.driver]}</div>'
                )
                for r in torn.itertuples()
            ],
            3,
        )
    )

# ---------------------------------------------------------------- scenarios
with tab_scen:
    annual = data.stored_annual()
    totals = annual.groupby("scenario_key")[["revenue", "contribution_profit", "operating_profit"]].sum()
    cards = []
    for s in SCENARIOS:
        a3 = annual[(annual.scenario_key == s.key) & (annual.fiscal_year == 3)].iloc[0]
        stats = "".join(
            f'<div><div class="pl-stat-label">{k}</div><div class="pl-stat-value">{v}</div></div>'
            for k, v in (
                (f"{FY[3]} revenue", ui.money(a3.revenue)),
                ("Contribution", ui.money(totals.loc[s.key].contribution_profit)),
                ("Operating", ui.money(totals.loc[s.key].operating_profit)),
            )
        )
        badge = '<span class="pl-badge">Selected</span>' if s.key == scenario_key else ""
        cards.append(
            f'<div class="pl-card pl-card-flex"><div class="pl-card-head"><div class="pl-card-title">{s.name}</div>'
            f'{badge}</div><div class="pl-card-text">{s.narrative}</div><div class="pl-stats">{stats}</div></div>'
        )
    st.html(ui.grid(cards, 3))
    st.html('<div class="pl-csub" style="margin-top:10px">Contribution and operating profit are 3-year totals.</div>')
    st.write("")
    with st.container(border=True):
        chart_header(
            "Monthly revenue by scenario",
            "Read from the SQLite scenario store." + (" Dotted line shows your adjusted drivers." if active else ""),
        )
        st.plotly_chart(
            charts.scenario_revenue(data.stored_monthly(), res if active else None),
            config=CHART_CONFIG,
            width="stretch",
        )
    with st.container(border=True):
        chart_header("Fiscal-year summary", "SQL roll-up of the stored scenario runs. USD millions.")
        table = pd.DataFrame(
            {
                "Scenario": annual.scenario_name,
                "Year": annual.fiscal_year.map(FY),
                "Revenue": annual.revenue / 1e6,
                "Processing cost": annual.processing_cost / 1e6,
                "Contribution": annual.contribution_profit / 1e6,
                "Margin": annual.contribution_margin * 100,
                "Fixed opex": annual.fixed_opex / 1e6,
                "Operating profit": annual.operating_profit / 1e6,
            }
        )
        m = st.column_config.NumberColumn(format="%.2f")
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            row_height=36,
            column_config={
                "Revenue": m,
                "Processing cost": m,
                "Contribution": m,
                "Fixed opex": m,
                "Operating profit": m,
                "Margin": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

# ---------------------------------------------------------------- methodology
with tab_method:
    a, b = st.columns([1.3, 1], gap="medium")
    with a:
        st.html(
            ui.card(
                '<div class="pl-ctitle">How each month is built</div>'
                '<div class="pl-csub">Per segment, then summed. Full rationale in MODEL_METHODOLOGY.md.</div>'
                + ui.formula(
                    "merchants    = merchants[t-1] x (1 - churn) + gross_adds\n"
                    "transactions = merchants x txns_per_merchant x seasonality\n"
                    "TPV          = transactions x avg_txn_value\n"
                    "revenue      = TPV x take_rate + transactions x fee_per_txn\n"
                    "processing   = TPV x cost_pct + transactions x cost_per_txn\n"
                    "fraud        = TPV x fraud_loss_rate\n"
                    "servicing    = merchants x servicing_cost_per_merchant\n"
                    "contribution = revenue - processing - fraud - servicing\n"
                    "operating    = sum of segment contribution - fixed_opex"
                )
            )
        )
    with b:
        st.html(
            ui.card(
                '<div class="pl-ctitle">What this model is, and is not</div>'
                + ui.numbered_list(
                    [
                        "<b>A simulated business.</b> Merchants, volumes, rates and costs are synthetic "
                        "assumptions shaped like a card-acquiring business, not any company's data.",
                        "<b>Calibrated, not hardcoded.</b> Drivers were set so the base case lands on "
                        f"{ui.money(base.fiscal_year(1).revenue)} to {ui.money(base.fiscal_year(3).revenue)}; "
                        "every output is computed from them.",
                        "<b>One-at-a-time sensitivity.</b> The tornado holds other drivers at their case values, "
                        "so it does not capture interactions between drivers.",
                    ]
                )
            )
        )
        st.download_button(
            "Download Excel model",
            data=data.excel_bytes(),
            file_name="pulse_model.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            icon=":material/download:",
            width="stretch",
        )
    st.write("")
    with st.container(border=True):
        chart_header("Base-case segment drivers", "Values from model/drivers.py, one column per segment.")
        spec = (
            ("Starting merchants", lambda s: f"{s.starting_merchants:,.0f}"),
            ("Gross adds per month", lambda s: f"{s.gross_adds_per_month:,.2f}"),
            ("Monthly churn", lambda s: f"{s.monthly_churn:.2%}"),
            ("Transactions per merchant", lambda s: f"{s.txns_per_merchant:,.0f}"),
            ("Same-store txn growth / month", lambda s: f"{s.txn_growth_monthly:.2%}"),
            ("Average transaction value", lambda s: f"${s.avg_txn_value:,.2f}"),
            ("ATV growth / year", lambda s: f"{s.atv_growth_annual:.1%}"),
            ("Take rate", lambda s: f"{s.take_rate_pct:.2%}"),
            ("Fee per transaction", lambda s: f"${s.fee_per_txn:.2f}"),
            ("Processing cost", lambda s: f"{s.processing_cost_pct:.2%}"),
            ("Processing cost per txn", lambda s: f"${s.processing_cost_per_txn:.2f}"),
            ("Fraud loss rate", lambda s: f"{s.fraud_loss_rate:.2%}"),
            ("Servicing cost per merchant / month", lambda s: f"${s.servicing_cost_per_merchant:,.0f}"),
        )
        drivers_table = pd.DataFrame(
            {"Driver": [n for n, _ in spec]} | {s.label: [fn(s) for _, fn in spec] for s in SEGMENTS}
        )
        right = st.column_config.TextColumn(alignment="right")
        st.dataframe(
            drivers_table,
            hide_index=True,
            width="stretch",
            row_height=36,
            height=36 * (len(drivers_table) + 1) + 3,
            column_config={s.label: right for s in SEGMENTS},
        )

st.html(ui.footer())
