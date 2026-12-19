/* PULSE dashboard rendering. Reads window.PULSE_DATA (bundled by
   model/build_dashboard_data.py) and renders every section with plain
   DOM/SVG — no charting library, same approach as the sibling FUSE
   project, so every visual choice here is deliberate. */

(function () {
  "use strict";

  const DATA = window.PULSE_DATA;
  const kpi = DATA.kpi_strip;
  const segments = DATA.segment_breakdown;
  const scenarios = DATA.scenarios;
  const sensitivity = DATA.sensitivity;
  const backtest = DATA.backtest;

  const SEG_HEX = {
    small_business: "#257de0",
    mid_market: "#f47230",
    enterprise: "#00897a",
    marketplace_platform: "#b9860a",
  };
  const SEG_ORDER = ["small_business", "mid_market", "enterprise", "marketplace_platform"];
  const SCENARIO_HEX = { base: "#1b2a4a", upside: "#0aac23", downside: "#b23030" };
  const MONTH_ABBR = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  const fmtUSD = (n) => "$" + Math.round(n).toLocaleString("en-US");
  const fmtUSDCompact = (n) => {
    const sign = n < 0 ? "-" : "";
    const abs = Math.abs(n);
    if (abs >= 1e9) return sign + "$" + (abs / 1e9).toFixed(2) + "B";
    if (abs >= 1e6) return sign + "$" + (abs / 1e6).toFixed(1) + "M";
    if (abs >= 1e3) return sign + "$" + (abs / 1e3).toFixed(0) + "k";
    return sign + "$" + abs.toFixed(0);
  };
  const fmtPct = (n, digits = 1) => (n > 0 ? "+" : "") + (n * 100).toFixed(digits) + "%";
  const fmtPctPlain = (n, digits = 1) => (n * 100).toFixed(digits) + "%";

  // ---------------- Run metadata ----------------
  document.getElementById("run-meta").innerHTML =
    `36-month model · 3 scenarios · 6-driver sensitivity sweep<br>` +
    `backtest MAPE: ${backtest.mape_pct.toFixed(2)}%`;

  // ---------------- Assumptions (sidebar) ----------------
  const assumptionsEl = document.getElementById("assumptions-list");
  const assumptions = [
    ["Segments", "Small Business, Mid-Market, Enterprise, Marketplace/Platform — each with its own take rate, processing cost rate, growth rate, churn rate, CAC."],
    ["Seasonality", "Shared monthly index applied to all segments: modest Jan dip (0.94×), Q4 lift peaking at 1.14× in December."],
    ["LTV methodology", "LTV = avg. monthly contribution margin per merchant ÷ monthly churn rate — a standard SaaS/payments approximation, not a discounted cash-flow calculation."],
    ["Scenario deltas", "Upside/downside are explicit, documented deltas to take rate, growth, churn, processing cost and opex growth — not a flat multiplier on base-case output. See the scenario note above the forecast chart."],
    ["Sensitivity method", "Each of 6 drivers varied ± a stated amount, one at a time, holding all others at base case, full model recomputed each time."],
    ["Backtest method", "Linear trend fit (OLS) on de-seasonalized months 1–24, re-seasonalized and projected to months 25–36, compared to the fully-specified model's actual output for those months."],
  ];
  assumptionsEl.innerHTML = assumptions.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");

  // ---------------- Metric strip ----------------
  const metricTiles = [
    {
      label: "Year-1 payment volume",
      value: fmtUSDCompact(kpi.current_year_payment_volume),
      cls: "",
      footnote: "base case, 12-month sum across all 4 segments",
    },
    {
      label: "Year-1 net revenue",
      value: fmtUSDCompact(kpi.net_revenue_year1),
      cls: "",
      footnote: "transaction-fee revenue, base case",
    },
    {
      label: "Year-3 contribution margin",
      value: fmtPctPlain(kpi.contribution_margin_pct_year3),
      cls: "",
      footnote: "contribution margin ÷ revenue, base case",
    },
    {
      label: "Revenue growth, Y1 → Y3",
      value: fmtPct(kpi.revenue_growth_pct_y1_to_y3),
      cls: kpi.revenue_growth_pct_y1_to_y3 > 0 ? "negative" : "positive",
      footnote: "base case, cumulative over 2 years",
    },
  ];
  document.getElementById("metric-strip").innerHTML = metricTiles
    .map(
      (t) => `<div class="metric-tile">
        <div class="label">${t.label}</div>
        <div class="value ${t.cls}">${t.value}</div>
        <div class="footnote">${t.footnote}</div>
      </div>`
    )
    .join("");

  // ---------------- Tooltip helper ----------------
  const tooltipEl = document.getElementById("tooltip");
  function showTooltip(evt, html) {
    tooltipEl.innerHTML = html;
    tooltipEl.style.left = evt.clientX + "px";
    tooltipEl.style.top = evt.clientY + "px";
    tooltipEl.classList.add("visible");
  }
  function hideTooltip() {
    tooltipEl.classList.remove("visible");
  }

  const svgns = "http://www.w3.org/2000/svg";
  function el(tag, attrs) {
    const e = document.createElementNS(svgns, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  // ---------------- Scenario selector state ----------------
  let activeScenario = "base";

  function renderScenarioNote() {
    const s = scenarios[activeScenario];
    document.getElementById("scenario-note").innerHTML =
      `<b style="color:${SCENARIO_HEX[activeScenario]}">${activeScenario.toUpperCase()}</b> — ${s.description}`;
  }

  // ---------------- Chart 1: monthly revenue trend (active scenario) ----------------
  function renderRevenueTrend() {
    const svg = document.getElementById("chart-revenue-trend");
    svg.innerHTML = "";
    const months = scenarios[activeScenario].company_months;
    const W = 640, H = 320, padL = 70, padR = 20, padT = 24, padB = 36;
    const plotW = W - padL - padR, plotH = H - padT - padB;

    const maxRev = Math.max(...months.map((m) => m.total_revenue)) * 1.08;
    const xScale = (m) => padL + ((m - 1) / (months.length - 1)) * plotW;
    const yScale = (v) => padT + plotH - (v / maxRev) * plotH;

    const ticks = 5;
    for (let i = 0; i <= ticks; i++) {
      const v = (maxRev / ticks) * i;
      const y = yScale(v);
      svg.appendChild(el("line", { x1: padL, x2: W - padR, y1: y, y2: y, stroke: "#e6e4de", "stroke-width": 1 }));
      const t = el("text", { x: padL - 10, y: y + 4, "text-anchor": "end", class: "axis-label" });
      t.textContent = fmtUSDCompact(v);
      svg.appendChild(t);
    }

    // Year boundary markers
    [12, 24].forEach((m) => {
      const x = xScale(m + 0.5);
      svg.appendChild(el("line", { x1: x, x2: x, y1: padT, y2: padT + plotH, stroke: "#c7c5bd", "stroke-width": 1, "stroke-dasharray": "3,3" }));
    });
    [6, 18, 30].forEach((m, i) => {
      const t = el("text", { x: xScale(m), y: 14, "text-anchor": "middle", class: "axis-label", "font-weight": "600" });
      t.textContent = "Year " + (i + 1);
      svg.appendChild(t);
    });

    const points = months.map((m) => [xScale(m.month), yScale(m.total_revenue)]);
    const pathD = points.map((p, i) => (i === 0 ? "M" : "L") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
    svg.appendChild(el("path", { d: pathD, fill: "none", stroke: SCENARIO_HEX[activeScenario], "stroke-width": 2.2, "stroke-linecap": "round" }));

    months.forEach((m, i) => {
      if (m.month % 3 !== 0 && m.month !== 1) return;
      const dot = el("circle", { cx: points[i][0], cy: points[i][1], r: 3, fill: SCENARIO_HEX[activeScenario], class: "bar-tooltip-target" });
      dot.addEventListener("mousemove", (evt) => {
        showTooltip(evt, `<b>Month ${m.month}</b> (${MONTH_ABBR[m.calendar_month]})<br>Revenue: ${fmtUSD(m.total_revenue)}<br>Contribution margin: ${fmtUSD(m.total_contribution_margin)} (${fmtPctPlain(m.contribution_margin_pct)})<br>Contribution profit: ${fmtUSD(m.contribution_profit)}`);
      });
      dot.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(dot);
    });

    const title = el("text", { x: padL, y: 12, class: "axis-label", "font-weight": "600" });
    title.textContent = "Monthly revenue, 36 months — " + activeScenario + " case";
    svg.appendChild(title);

    const xlabel = el("text", { x: W / 2, y: H - 6, "text-anchor": "middle", class: "axis-label" });
    xlabel.textContent = "Model month (1–36)";
    svg.appendChild(xlabel);
  }

  // ---------------- Chart 2: annual revenue vs contribution profit bars (active scenario) ----------------
  function renderAnnualBars() {
    const svg = document.getElementById("chart-annual-bars");
    svg.innerHTML = "";
    const annual = scenarios[activeScenario].annual_summary;
    const W = 440, H = 320, padL = 60, padR = 20, padT = 24, padB = 36;
    const plotW = W - padL - padR, plotH = H - padT - padB;

    const maxVal = Math.max(...annual.map((y) => Math.max(y.total_revenue, Math.abs(y.contribution_profit)))) * 1.1;
    const groupW = plotW / annual.length;
    const barW = groupW * 0.3;
    const yScale = (v) => padT + plotH - (v / maxVal) * plotH;
    const zeroY = yScale(0);

    svg.appendChild(el("line", { x1: padL, x2: W - padR, y1: zeroY, y2: zeroY, stroke: "#c7c5bd", "stroke-width": 1.2 }));

    annual.forEach((y, i) => {
      const gx = padL + i * groupW + groupW / 2;
      const revX = gx - barW - 4;
      const profitX = gx + 4;

      const revY = yScale(y.total_revenue);
      const revRect = el("rect", { x: revX, y: revY, width: barW, height: zeroY - revY, fill: SCENARIO_HEX[activeScenario], opacity: "0.35", rx: 2, class: "bar-tooltip-target" });

      const profitVal = y.contribution_profit;
      const profitY = profitVal >= 0 ? yScale(profitVal) : zeroY;
      const profitH = Math.abs(zeroY - yScale(profitVal));
      const profitRect = el("rect", {
        x: profitX, y: profitY, width: barW, height: profitH,
        fill: profitVal >= 0 ? "#0aac23" : "#b23030", rx: 2, class: "bar-tooltip-target",
      });

      [revRect, profitRect].forEach((r) => {
        r.addEventListener("mousemove", (evt) => {
          showTooltip(evt, `<b>Year ${y.year}</b><br>Revenue: ${fmtUSD(y.total_revenue)}<br>Contribution margin: ${fmtUSD(y.total_contribution_margin)}<br>Opex: ${fmtUSD(y.total_opex)}<br>Contribution profit: ${fmtUSD(y.contribution_profit)}`);
        });
        r.addEventListener("mouseleave", hideTooltip);
      });

      svg.appendChild(revRect);
      svg.appendChild(profitRect);

      const label = el("text", { x: gx, y: H - padB + 20, "text-anchor": "middle", class: "axis-label", "font-weight": "600" });
      label.textContent = "Year " + y.year;
      svg.appendChild(label);
    });

    // y-axis gridline labels
    const ticks = 4;
    for (let i = -ticks; i <= ticks; i++) {
      const v = (maxVal / ticks) * i;
      const yy = yScale(v);
      if (yy < padT || yy > padT + plotH) continue;
      const t = el("text", { x: padL - 8, y: yy + 4, "text-anchor": "end", class: "axis-label" });
      t.textContent = fmtUSDCompact(v);
      svg.insertBefore(t, svg.firstChild);
    }

    const title = el("text", { x: padL, y: 12, class: "axis-label", "font-weight": "600" });
    title.textContent = "Annual revenue vs. contribution profit";
    svg.insertBefore(title, svg.firstChild);

    document.getElementById("annual-bar-legend").innerHTML =
      `<span><span class="swatch" style="background:${SCENARIO_HEX[activeScenario]};opacity:0.35"></span>Revenue</span>` +
      `<span><span class="swatch" style="background:var(--status-good)"></span>Contribution profit (+)</span>` +
      `<span><span class="swatch" style="background:var(--status-critical)"></span>Contribution profit (−)</span>`;
  }

  function renderScenarioSection() {
    renderScenarioNote();
    renderRevenueTrend();
    renderAnnualBars();
  }

  document.querySelectorAll(".scenario-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".scenario-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeScenario = btn.dataset.scenario;
      renderScenarioSection();
    });
  });
  renderScenarioSection();

  // ---------------- Sensitivity tornado chart ----------------
  document.getElementById("sensitivity-note").textContent =
    `Each driver varied one at a time, holding all others at base case, full 3-year model recomputed each time. Base case 3-year contribution profit: ${fmtUSD(sensitivity.base_case_3yr_contribution_profit)}. Bars show the resulting swing, sorted by total impact.`;

  (function renderTornado() {
    const container = document.getElementById("tornado-chart");
    const maxSwing = Math.max(...sensitivity.drivers.map((d) => d.total_swing));

    container.innerHTML = sensitivity.drivers
      .map((d) => {
        const lowFrac = Math.abs(d.low_case_swing) / maxSwing;
        const highFrac = Math.abs(d.high_case_swing) / maxSwing;
        const lowIsNegative = d.low_case_swing < 0;
        const highIsNegative = d.high_case_swing < 0;
        // center at 50%; bars extend left for negative swings, right for positive
        const centerPct = 50;
        const lowWidthPct = (lowFrac * 44);
        const highWidthPct = (highFrac * 44);
        const lowLeft = lowIsNegative ? centerPct - lowWidthPct : centerPct;
        const highLeft = highIsNegative ? centerPct - highWidthPct : centerPct;
        const metricLabel = d.metric === "cac_spend" ? "3yr CAC spend" : "3yr contribution profit";
        return `<div class="tornado-row">
          <div class="tornado-label">${d.label}</div>
          <div class="tornado-bar-track">
            <div class="tornado-center-line" style="left:${centerPct}%"></div>
            <div class="tornado-bar low" style="left:${lowLeft}%;width:${lowWidthPct}%" title="Low case"></div>
            <div class="tornado-bar high" style="left:${highLeft}%;width:${highWidthPct}%" title="High case"></div>
          </div>
        </div>`;
      })
      .join("");

    // Attach hover tooltips after insertion
    sensitivity.drivers.forEach((d, i) => {
      const row = container.children[i];
      const low = row.querySelector(".tornado-bar.low");
      const high = row.querySelector(".tornado-bar.high");
      const metricLabel = d.metric === "cac_spend" ? "3yr CAC spend" : "3yr contribution profit";
      low.addEventListener("mousemove", (evt) => showTooltip(evt, `<b>${d.label}</b><br>Low case: ${fmtUSD(d.low_case_value)}<br>Swing vs. base: ${fmtUSD(d.low_case_swing)}<br>Metric: ${metricLabel}`));
      low.addEventListener("mouseleave", hideTooltip);
      high.addEventListener("mousemove", (evt) => showTooltip(evt, `<b>${d.label}</b><br>High case: ${fmtUSD(d.high_case_value)}<br>Swing vs. base: ${fmtUSD(d.high_case_swing)}<br>Metric: ${metricLabel}`));
      high.addEventListener("mouseleave", hideTooltip);
    });
  })();

  // ---------------- Segment table ----------------
  (function renderSegmentTable() {
    const tbody = document.getElementById("segment-table-body");
    tbody.innerHTML = SEG_ORDER.map((segKey) => {
      const s = segments.find((x) => x.segment === segKey);
      return `<tr>
        <td class="dept-cell"><span class="segment-dot" style="background:${SEG_HEX[segKey]}"></span>${s.label}</td>
        <td>${fmtPctPlain(s.take_rate, 2)}</td>
        <td>${fmtPctPlain(s.churn_rate, 2)}</td>
        <td>${fmtUSDCompact(s.year3_volume)}</td>
        <td>${fmtUSDCompact(s.year3_revenue)}</td>
        <td>${fmtUSDCompact(s.year3_contribution_margin)} (${fmtPctPlain(s.year3_contribution_margin_pct)})</td>
        <td>${fmtUSD(s.cac)}</td>
        <td>${fmtUSDCompact(s.ltv)}</td>
        <td>${s.ltv_to_cac_ratio.toFixed(1)}×</td>
        <td>${s.cac_payback_months.toFixed(1)} mo</td>
      </tr>`;
    }).join("");
  })();

  // ---------------- Backtest ----------------
  document.getElementById("mape-figure").textContent = backtest.mape_pct.toFixed(2) + "%";
  document.getElementById("backtest-method-note").textContent = backtest.method;

  (function renderBacktestChart() {
    const svg = document.getElementById("chart-backtest");
    const rows = backtest.forecast_rows;
    const W = 900, H = 260, padL = 80, padR = 20, padT = 30, padB = 40;
    const plotW = W - padL - padR, plotH = H - padT - padB;

    const allVals = rows.flatMap((r) => [r.forecast_revenue, r.actual_revenue]);
    const maxVal = Math.max(...allVals) * 1.05;
    const minVal = Math.min(...allVals) * 0.95;
    const xScale = (m) => padL + ((m - rows[0].month) / (rows[rows.length - 1].month - rows[0].month)) * plotW;
    const yScale = (v) => padT + plotH - ((v - minVal) / (maxVal - minVal)) * plotH;

    const ticks = 4;
    for (let i = 0; i <= ticks; i++) {
      const v = minVal + ((maxVal - minVal) / ticks) * i;
      const y = yScale(v);
      svg.appendChild(el("line", { x1: padL, x2: W - padR, y1: y, y2: y, stroke: "#e6e4de", "stroke-width": 1 }));
      const t = el("text", { x: padL - 10, y: y + 4, "text-anchor": "end", class: "axis-label" });
      t.textContent = fmtUSDCompact(v);
      svg.appendChild(t);
    }

    function linePath(key, color) {
      const points = rows.map((r) => [xScale(r.month), yScale(r[key])]);
      const pathD = points.map((p, i) => (i === 0 ? "M" : "L") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
      svg.appendChild(el("path", { d: pathD, fill: "none", stroke: color, "stroke-width": 2.2, "stroke-linecap": "round" }));
      rows.forEach((r, i) => {
        const dot = el("circle", { cx: points[i][0], cy: points[i][1], r: 3.4, fill: color, class: "bar-tooltip-target" });
        dot.addEventListener("mousemove", (evt) => showTooltip(evt, `<b>Month ${r.month}</b> (${MONTH_ABBR[r.calendar_month]})<br>${key === "actual_revenue" ? "Actual" : "Forecast"}: ${fmtUSD(r[key])}<br>Error: ${fmtPct(r.pct_error)}`));
        dot.addEventListener("mouseleave", hideTooltip);
        svg.appendChild(dot);
      });
    }

    linePath("actual_revenue", "#1b2a4a");
    linePath("forecast_revenue", "#f47230");

    rows.forEach((r, i) => {
      if (r.month % 2 !== 1) return;
      const t = el("text", { x: xScale(r.month), y: H - 10, "text-anchor": "middle", class: "axis-label" });
      t.textContent = "M" + r.month;
      svg.appendChild(t);
    });

    const title = el("text", { x: padL, y: 14, class: "axis-label", "font-weight": "600" });
    title.textContent = "Held-out months 25–36: actual (navy) vs. naive trend+seasonal forecast (orange)";
    svg.insertBefore(title, svg.firstChild);
  })();
})();
