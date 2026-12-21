"""Small HTML builders for PULSE's cards, header and callouts."""

from __future__ import annotations

from html import escape
from urllib.parse import quote

from dashboard.theme import SEGMENT_COLORS

GITHUB_URL = "https://github.com/devsp18/pulse-finance"
_GITHUB_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='17' height='17' viewBox='0 0 24 24' fill='none' "
    "stroke='#98A1AD' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M9 19c-4.3 1.4-4.3-2.5-6-3m12 5v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 "
    "4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12.3 12.3 0 0 0-6.2 0C6.5 2.8 5.4 3.1 5.4 3.1a4.2 4.2 0 0 0-.1 3.2A4.6 "
    "4.6 0 0 0 4 9.5c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21'/></svg>"
)
GITHUB_ICON = f'<img src="data:image/svg+xml,{quote(_GITHUB_SVG)}" width="17" height="17" alt="GitHub">'


def money(v: float, decimals: int = 1) -> str:
    sign = "-" if v < 0 else ""
    return f"{sign}${abs(v) / 1e6:,.{decimals}f}M"


def signed_money(v: float, decimals: int = 1) -> str:
    return ("+" if v >= 0 else "-") + f"${abs(v) / 1e6:,.{decimals}f}M"


def delta_pill(text: str, direction: int) -> str:
    cls = {1: "pl-up", -1: "pl-down", 0: "pl-flat"}[direction]
    arrow = {1: "&#8599;", -1: "&#8600;", 0: "&#8594;"}[direction]
    return f'<span class="pl-delta {cls}">{arrow} {escape(text)}</span>'


def nav() -> str:
    return f"""
<div class="pl-nav">
  <div class="pl-brand">
    <div class="pl-logo">P</div>
    <div>
      <div class="pl-brand-name">PULSE</div>
      <div class="pl-brand-sub">Payments revenue forecasting &amp; profitability model</div>
    </div>
  </div>
  <div class="pl-nav-right">
    <span class="pl-pill"><span class="pl-dot"></span>Simulated business &middot; synthetic data</span>
    <a class="pl-icon-btn" href="{GITHUB_URL}" target="_blank" title="Source on GitHub">{GITHUB_ICON}</a>
  </div>
</div>"""


def hero(eyebrow: str, title_html: str, lede: str) -> str:
    return f"""
<div class="pl-hero">
  <div class="pl-eyebrow">{escape(eyebrow)}</div>
  <div class="pl-title">{title_html}</div>
  <div class="pl-lede">{escape(lede)}</div>
</div>"""


def kpi_card(label: str, value: str, pill: str = "", foot: str = "") -> str:
    return f"""
<div class="pl-card">
  <div class="pl-kpi-label">{escape(label)}</div>
  <div class="pl-kpi-value">{escape(value)}</div>
  <div class="pl-kpi-foot">{pill}<span>{escape(foot)}</span></div>
</div>"""


def grid(cards: list[str], cols: int) -> str:
    return f'<div class="pl-grid pl-grid-{cols}">{"".join(cards)}</div>'


def section(title: str, subtitle: str = "") -> str:
    sub = f'<div class="pl-section-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f'<div class="pl-section"><div class="pl-section-title">{escape(title)}</div>{sub}</div>'


def segment_card(
    key: str,
    title: str,
    description: str,
    chips: list[str],
    stats: list[tuple[str, str]],
    badge: str = "",
) -> str:
    badge_html = f'<span class="pl-badge">{escape(badge)}</span>' if badge else ""
    chip_html = "".join(f'<span class="pl-chip">{escape(c)}</span>' for c in chips)
    stat_html = "".join(
        f'<div><div class="pl-stat-label">{escape(k)}</div><div class="pl-stat-value">{escape(v)}</div></div>'
        for k, v in stats
    )
    swatch = f'<span class="pl-swatch" style="background:{SEGMENT_COLORS[key]}"></span>'
    return f"""
<div class="pl-card pl-card-flex">
  <div class="pl-card-head"><div class="pl-card-title">{swatch}{escape(title)}</div>{badge_html}</div>
  <div class="pl-card-text">{escape(description)}</div>
  <div class="pl-chips">{chip_html}</div>
  <div class="pl-stats">{stat_html}</div>
</div>"""


def insight(label: str, body_html: str) -> str:
    return f"""
<div class="pl-insight">
  <div class="pl-insight-label">{escape(label)}</div>
  <div class="pl-insight-text">{body_html}</div>
</div>"""


def numbered_list(items_html: list[str]) -> str:
    lis = "".join(f'<li><span class="pl-num">{i}</span><span>{t}</span></li>' for i, t in enumerate(items_html, 1))
    return f'<ul class="pl-list">{lis}</ul>'


def card(inner_html: str) -> str:
    return f'<div class="pl-card">{inner_html}</div>'


def formula(text: str) -> str:
    return f'<div class="pl-formula">{escape(text)}</div>'


def footer() -> str:
    return f"""
<div class="pl-footer">
  <span>PULSE models a simulated payments business. All merchants, volumes and rates are synthetic assumptions.</span>
  <a href="{GITHUB_URL}" target="_blank" style="color:inherit;text-decoration:none">github.com/devsp18/pulse-finance</a>
</div>"""
