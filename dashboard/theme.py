"""Design tokens, Plotly template and the stylesheet for PULSE's own HTML components.

Streamlit's native widgets are themed in .streamlit/config.toml. The CSS here
only styles markup this app renders itself (cards, chips, header), plus two
layout rules for the page container, so it never fights Streamlit's widget
styles.
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

BG = "#0B0D10"
SURFACE = "#111419"
SURFACE_2 = "#161A20"
BORDER = "#22272E"
BORDER_SOFT = "#1A1E24"
TEXT = "#E6E9EE"
MUTED = "#98A1AD"
FAINT = "#5F6874"
ACCENT = "#4FD1B5"
ACCENT_SOFT = "rgba(79, 209, 181, 0.12)"
NEGATIVE = "#F28B82"
NEGATIVE_SOFT = "rgba(242, 139, 130, 0.12)"

FONT = "'Plus Jakarta Sans', system-ui, -apple-system, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, monospace"

SEGMENT_COLORS = {
    "smb": "#4FD1B5",
    "mid_market": "#7AA2F7",
    "enterprise": "#C4A7E7",
    "platforms": "#E9B872",
}
SCENARIO_COLORS = {"downside": NEGATIVE, "base": "#C9D1DB", "upside": ACCENT}


def _template() -> go.layout.Template:
    axis = dict(
        gridcolor=BORDER_SOFT,
        zerolinecolor=BORDER,
        linecolor=BORDER,
        tickfont=dict(color=MUTED, size=12),
        title=dict(font=dict(color=MUTED, size=12)),
        showline=False,
        ticks="",
    )
    return go.layout.Template(
        layout=go.Layout(
            font=dict(family=FONT, color=TEXT, size=13),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            colorway=list(SEGMENT_COLORS.values()),
            xaxis=axis,
            yaxis=axis,
            hoverlabel=dict(bgcolor=SURFACE_2, bordercolor=BORDER, font=dict(family=FONT, color=TEXT, size=12)),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0,
                font=dict(color=MUTED, size=12),
                bgcolor="rgba(0,0,0,0)",
            ),
            margin=dict(l=8, r=8, t=36, b=8),
            hovermode="x unified",
        )
    )


pio.templates["pulse"] = _template()
pio.templates.default = "pulse"

CHART_CONFIG = {"displayModeBar": False, "responsive": True}

CSS = f"""
<style>
[data-testid="stMainBlockContainer"] {{
  max-width: 1240px;
  padding-top: 1.25rem;
  padding-bottom: 4rem;
}}
[data-testid="stHeader"] {{ background: transparent; }}

.pl-nav {{
  display: flex; align-items: center; justify-content: space-between;
  padding: 4px 0 18px; margin-bottom: 26px; border-bottom: 1px solid {BORDER_SOFT};
  font-family: {FONT};
}}
.pl-brand {{ display: flex; align-items: center; gap: 12px; }}
.pl-logo {{
  width: 38px; height: 38px; border-radius: 10px; background: {ACCENT};
  color: #06211B; font-weight: 700; font-size: 15px; letter-spacing: .02em;
  display: flex; align-items: center; justify-content: center;
}}
.pl-brand-name {{ font-weight: 700; font-size: 18px; color: {TEXT}; line-height: 1.1; }}
.pl-brand-sub {{ font-size: 12.5px; color: {MUTED}; margin-top: 2px; }}
.pl-nav-right {{ display: flex; align-items: center; gap: 10px; }}
.pl-pill {{
  display: inline-flex; align-items: center; gap: 8px; padding: 7px 13px; border-radius: 999px;
  border: 1px solid {BORDER}; color: {MUTED}; font-size: 12.5px; background: {SURFACE};
}}
.pl-dot {{ width: 7px; height: 7px; border-radius: 50%; background: {ACCENT}; box-shadow: 0 0 0 3px {ACCENT_SOFT}; }}
.pl-icon-btn {{
  width: 36px; height: 36px; border-radius: 10px; border: 1px solid {BORDER}; background: {SURFACE};
  display: inline-flex; align-items: center; justify-content: center; color: {MUTED}; text-decoration: none;
  transition: border-color .15s ease, color .15s ease;
}}
.pl-icon-btn:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}

.pl-hero {{ font-family: {FONT}; margin: 4px 0 22px; }}
.pl-eyebrow {{ font-size: 12.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: {ACCENT}; }}
.pl-title {{ font-size: 38px; line-height: 1.15; font-weight: 700; color: {TEXT}; margin: 10px 0 10px; letter-spacing: -.01em; }}
.pl-title em {{ font-style: normal; color: {ACCENT}; }}
.pl-lede {{ font-size: 16px; line-height: 1.6; color: {MUTED}; max-width: 760px; }}

.pl-grid {{ display: grid; gap: 16px; font-family: {FONT}; }}
.pl-grid-4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
.pl-grid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
.pl-grid-2 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
@media (max-width: 980px) {{ .pl-grid-4, .pl-grid-3 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 640px) {{ .pl-grid-4, .pl-grid-3, .pl-grid-2 {{ grid-template-columns: 1fr; }} }}

.pl-card {{
  background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 16px; padding: 22px 24px;
  transition: border-color .2s ease, transform .2s ease;
}}
.pl-card-flex {{ display: flex; flex-direction: column; }}
.pl-card-flex .pl-stats {{ margin-top: auto; }}
.pl-card:hover {{ border-color: #2E353E; }}
.pl-kpi-label {{ font-size: 13px; color: {MUTED}; font-weight: 500; }}
.pl-kpi-value {{
  font-size: 30px; font-weight: 700; color: {TEXT}; margin: 8px 0 12px;
  font-variant-numeric: tabular-nums; letter-spacing: -.01em;
}}
.pl-kpi-foot {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12.5px; color: {FAINT}; }}

.pl-delta {{
  display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 999px;
  font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums;
}}
.pl-up {{ color: {ACCENT}; background: {ACCENT_SOFT}; }}
.pl-down {{ color: {NEGATIVE}; background: {NEGATIVE_SOFT}; }}
.pl-flat {{ color: {MUTED}; background: rgba(152,161,173,.1); }}

.pl-card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; min-height: 30px; }}
.pl-card-title {{ font-size: 19px; font-weight: 700; color: {TEXT}; line-height: 1.3; }}
.pl-badge {{
  font-size: 12px; font-weight: 600; color: {ACCENT}; background: {ACCENT_SOFT};
  padding: 4px 11px; border-radius: 999px; white-space: nowrap;
}}
.pl-card-text {{ font-size: 14.5px; line-height: 1.6; color: {MUTED}; margin: 10px 0 16px; }}
.pl-chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }}
.pl-chip {{
  font-size: 12.5px; color: #B7BFC9; border: 1px solid {BORDER}; border-radius: 8px; padding: 5px 10px;
  font-variant-numeric: tabular-nums; background: rgba(255,255,255,.01);
}}
.pl-stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; border-top: 1px solid {BORDER_SOFT}; padding-top: 16px; }}
.pl-stat-label {{ font-size: 12px; color: {FAINT}; }}
.pl-stat-value {{ font-size: 17px; font-weight: 650; color: {TEXT}; margin-top: 4px; font-variant-numeric: tabular-nums; }}
.pl-swatch {{ display: inline-block; width: 9px; height: 9px; border-radius: 3px; margin-right: 9px; vertical-align: 1px; }}

.pl-section {{ font-family: {FONT}; margin: 34px 0 14px; }}
.pl-section-title {{ font-size: 21px; font-weight: 700; color: {TEXT}; }}
.pl-section-sub {{ font-size: 14px; color: {MUTED}; margin-top: 4px; }}

.pl-insight {{
  font-family: {FONT}; border: 1px solid rgba(79,209,181,.28); border-radius: 16px; padding: 20px 22px;
  background: linear-gradient(180deg, rgba(79,209,181,.07), rgba(79,209,181,.015));
}}
.pl-insight-label {{ font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: {ACCENT}; }}
.pl-insight-text {{ font-size: 16px; line-height: 1.65; color: {TEXT}; margin-top: 8px; }}
.pl-insight-text b {{ color: {ACCENT}; font-weight: 650; }}

.pl-list {{ font-family: {FONT}; margin: 0; padding: 0; list-style: none; }}
.pl-list li {{
  display: flex; gap: 12px; padding: 13px 0; border-bottom: 1px solid {BORDER_SOFT};
  font-size: 14.5px; line-height: 1.55; color: {MUTED};
}}
.pl-list li:last-child {{ border-bottom: none; }}
.pl-list b {{ color: {TEXT}; font-weight: 600; }}
.pl-num {{
  flex: none; width: 24px; height: 24px; border-radius: 7px; background: {SURFACE_2}; border: 1px solid {BORDER};
  font-size: 12px; font-weight: 600; color: {ACCENT}; display: flex; align-items: center; justify-content: center;
}}

.pl-formula {{
  font-family: {MONO}; font-size: 13px; color: #CDD5DF; background: {BG}; border: 1px solid {BORDER_SOFT};
  border-radius: 10px; padding: 12px 14px; margin: 8px 0 4px; line-height: 1.7; overflow-x: auto; white-space: pre;
}}
.pl-ctitle {{ font-family: {FONT}; font-size: 16px; font-weight: 650; color: {TEXT}; }}
.pl-csub {{ font-family: {FONT}; font-size: 13px; color: {MUTED}; margin-top: 3px; }}
.pl-footer {{
  font-family: {FONT}; margin-top: 48px; padding-top: 20px; border-top: 1px solid {BORDER_SOFT};
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; font-size: 12.5px; color: {FAINT};
}}
</style>
"""
