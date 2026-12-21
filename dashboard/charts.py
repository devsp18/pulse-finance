"""Plotly figure builders. All styling comes from the 'pulse' template in theme.py."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from dashboard.theme import ACCENT, BORDER, FAINT, MUTED, NEGATIVE, SCENARIO_COLORS, SEGMENT_COLORS, TEXT
from model.drivers import SEGMENT_KEYS, SEGMENT_LABELS
from model.engine import ModelResult


def _money_axis(fig: go.Figure, axis: str = "yaxis") -> None:
    fig.update_layout(**{axis: dict(tickprefix="$", ticksuffix="M", separatethousands=True)})


def revenue_trajectory(result: ModelResult, height: int = 380) -> go.Figure:
    seg = result.segment_monthly
    fig = go.Figure()
    for key in reversed(SEGMENT_KEYS):
        d = seg[seg.segment == key]
        color = SEGMENT_COLORS[key]
        fig.add_trace(
            go.Scatter(
                x=d.period,
                y=d.revenue / 1e6,
                name=SEGMENT_LABELS[key],
                stackgroup="rev",
                mode="lines",
                line=dict(width=1.4, color=color, shape="spline", smoothing=0.6),
                fillcolor=_alpha(color, 0.22),
                hovertemplate="%{y:$.2f}M",
            )
        )
    total = result.consolidated_monthly
    fig.add_trace(
        go.Scatter(
            x=total.period,
            y=total.revenue / 1e6,
            name="Total",
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hovertemplate="<b>%{y:$.2f}M</b>",
        )
    )
    _money_axis(fig)
    fig.update_layout(
        height=height,
        legend=dict(traceorder="reversed"),
        xaxis=dict(dtick="M6", tickformat="%b %Y", showgrid=False),
        yaxis=dict(rangemode="tozero"),
    )
    return fig


def profit_bridge(result: ModelResult, height: int = 380) -> go.Figure:
    """Horizontal waterfall from 3-year revenue down to operating profit."""
    c = result.consolidated_monthly
    steps = [
        ("Revenue", c.revenue.sum(), "relative"),
        ("Processing cost", -c.processing_cost.sum(), "relative"),
        ("Fraud loss", -c.fraud_loss.sum(), "relative"),
        ("Servicing", -c.servicing_cost.sum(), "relative"),
        ("Contribution", c.contribution_profit.sum(), "total"),
        ("Fixed opex", -c.fixed_opex.sum(), "relative"),
        ("Operating profit", c.operating_profit.sum(), "total"),
    ]
    names = [n for n, _, _ in steps]
    text = [("-" if v < 0 else "") + f"${abs(v) / 1e6:,.1f}M" for _, v, _ in steps]

    # Right edge of each bar, so every value label sits to the right of its bar.
    right_edges, running = [], 0.0
    for _, v, measure in steps:
        if measure == "total":
            right_edges.append(max(v, 0.0))
            running = v
        else:
            right_edges.append(max(running, running + v))
            running += v

    fig = go.Figure(
        go.Waterfall(
            orientation="h",
            y=names,
            x=[v / 1e6 if m == "relative" else 0 for _, v, m in steps],
            measure=[m for _, _, m in steps],
            text=text,
            textposition="none",
            connector=dict(line=dict(color=BORDER, width=1, dash="dot")),
            increasing=dict(marker=dict(color=ACCENT)),
            decreasing=dict(marker=dict(color=_alpha(NEGATIVE, 0.85))),
            totals=dict(marker=dict(color="#C9D1DB")),
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    for name, label, edge in zip(names, text, right_edges, strict=True):
        fig.add_annotation(
            x=edge / 1e6,
            y=name,
            text=label,
            showarrow=False,
            xanchor="left",
            xshift=6,
            font=dict(color=MUTED, size=12),
        )
    top = c.revenue.sum() / 1e6
    fig.update_layout(
        height=height,
        hovermode="closest",
        showlegend=False,
        bargap=0.35,
        yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(color=TEXT, size=12.5)),
        xaxis=dict(
            tickprefix="$",
            ticksuffix="M",
            range=[min(0.0, c.operating_profit.sum() / 1e6 * 1.3), top * 1.34],
            zeroline=True,
            zerolinecolor=BORDER,
        ),
        margin=dict(l=8, r=8, t=16, b=8),
    )
    return fig


def tornado(df: pd.DataFrame, height: int = 430) -> go.Figure:
    d = df.sort_values("swing")
    labels = [f"{r.label}<br><span style='color:{FAINT};font-size:11px'>{r.range_label}</span>" for r in d.itertuples()]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=d.delta_low / 1e6,
            orientation="h",
            name="Unfavourable case",
            marker=dict(color=_alpha(NEGATIVE, 0.9), cornerradius=6),
            text=[f"-${abs(v) / 1e6:,.1f}M" for v in d.delta_low],
            textposition="outside",
            textfont=dict(color=MUTED, size=12),
            hovertemplate="%{x:$.2f}M<extra>Unfavourable</extra>",
            cliponaxis=False,
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=d.delta_high / 1e6,
            orientation="h",
            name="Favourable case",
            marker=dict(color=ACCENT, cornerradius=6),
            text=[f"+${v / 1e6:,.1f}M" for v in d.delta_high],
            textposition="outside",
            textfont=dict(color=MUTED, size=12),
            hovertemplate="%{x:$.2f}M<extra>Favourable</extra>",
            cliponaxis=False,
        )
    )
    span = max(d.delta_high.abs().max(), d.delta_low.abs().max()) / 1e6 * 1.32
    fig.update_layout(
        height=height,
        barmode="overlay",
        bargap=0.42,
        hovermode="closest",
        xaxis=dict(
            range=[-span, span],
            tickvals=_symmetric_ticks(span),
            ticktext=[("-" if t < 0 else "") + f"${abs(t):g}M" for t in _symmetric_ticks(span)],
            zeroline=True,
            zerolinecolor=MUTED,
        ),
        yaxis=dict(showgrid=False, tickfont=dict(color=TEXT, size=13)),
        margin=dict(l=8, r=8, t=40, b=8),
    )
    return fig


def scenario_revenue(monthly: pd.DataFrame, custom: ModelResult | None = None, height: int = 380) -> go.Figure:
    fig = go.Figure()
    names = {"downside": "Downside", "base": "Base", "upside": "Upside"}
    for key in ("upside", "base", "downside"):
        d = monthly[monthly.scenario_key == key]
        fig.add_trace(
            go.Scatter(
                x=pd.to_datetime(d.period),
                y=d.revenue / 1e6,
                name=names[key],
                mode="lines",
                line=dict(color=SCENARIO_COLORS[key], width=2.4 if key == "base" else 2, shape="spline", smoothing=0.5),
                hovertemplate="%{y:$.2f}M",
            )
        )
    if custom is not None:
        c = custom.consolidated_monthly
        fig.add_trace(
            go.Scatter(
                x=c.period,
                y=c.revenue / 1e6,
                name="Your drivers",
                mode="lines",
                line=dict(color="#E9B872", width=2, dash="dot"),
                hovertemplate="%{y:$.2f}M",
            )
        )
    _money_axis(fig)
    fig.update_layout(height=height, xaxis=dict(dtick="M6", tickformat="%b %Y", showgrid=False))
    return fig


def segment_contribution(result: ModelResult, height: int = 320) -> go.Figure:
    seg = result.segment_monthly.groupby("segment")[["revenue", "contribution_profit"]].sum().reindex(SEGMENT_KEYS)
    margin = seg.contribution_profit / seg.revenue
    fig = go.Figure(
        go.Bar(
            x=[SEGMENT_LABELS[k] for k in seg.index],
            y=seg.contribution_profit / 1e6,
            marker=dict(color=[SEGMENT_COLORS[k] for k in seg.index], cornerradius=8),
            text=[f"${v / 1e6:,.1f}M · {m:.0%}" for v, m in zip(seg.contribution_profit, margin, strict=True)],
            textposition="outside",
            textfont=dict(color=MUTED, size=12),
            hovertemplate="%{x}<br>%{y:$.2f}M contribution<extra></extra>",
            cliponaxis=False,
            width=0.5,
        )
    )
    _money_axis(fig)
    fig.update_layout(height=height, hovermode="closest", showlegend=False, xaxis=dict(showgrid=False))
    return fig


def margin_by_segment(result: ModelResult, height: int = 320) -> go.Figure:
    seg = result.segment_monthly
    fig = go.Figure()
    for key in SEGMENT_KEYS:
        d = seg[seg.segment == key]
        fig.add_trace(
            go.Scatter(
                x=d.period,
                y=d.contribution_margin,
                name=SEGMENT_LABELS[key],
                mode="lines",
                line=dict(color=SEGMENT_COLORS[key], width=2, shape="spline", smoothing=0.5),
                hovertemplate="%{y:.1%}",
            )
        )
    fig.update_layout(
        height=height,
        yaxis=dict(tickformat=".0%", rangemode="tozero"),
        xaxis=dict(dtick="M6", tickformat="%b %Y", showgrid=False),
    )
    return fig


def _alpha(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def _symmetric_ticks(span: float) -> list[float]:
    step = next(x for x in (1, 2, 2.5, 5, 10, 20, 25, 50) if span / x <= 3)
    n = int(span // step)
    return [i * step for i in range(-n, n + 1)]
