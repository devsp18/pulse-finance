"""Write the PULSE model to a formula-driven Excel workbook.

The Drivers sheet holds every input (blue font, the usual modeling
convention). The Model sheet rebuilds all 36 months x 4 segments with live
Excel formulas that reference those inputs, so changing a driver in Excel
re-forecasts the business. Scenarios and Sensitivity are value snapshots
from the Python run, which is the source of truth. tests/test_excel.py
checks that the workbook formulas reproduce the Python engine.

    python -m export.excel
"""

from __future__ import annotations

from dataclasses import asdict, fields
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from model.drivers import ModelInputs, SegmentDrivers
from scenarios.definitions import SCENARIOS, run_scenario
from sensitivity.tornado import run_tornado

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "output" / "pulse_model.xlsx"

INPUT_FONT = Font(color="1F4E9E")
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
HEADER_FILL = PatternFill("solid", fgColor="E8EEF4")
TOTAL_BORDER = Border(top=Side(style="thin"))
USD = "#,##0;[Red]-#,##0"
USD_M = '$#,##0.00,,"M";[Red]-$#,##0.00,,"M"'
PCT = "0.00%"
PCT1 = "0.0%"

NUMERIC_FIELDS = [f.name for f in fields(SegmentDrivers) if f.name not in ("key", "label", "description")]
FIELD_FORMATS = {
    "monthly_churn": PCT,
    "txn_growth_monthly": "0.000%",
    "atv_growth_annual": PCT,
    "take_rate_pct": PCT,
    "processing_cost_pct": PCT,
    "fraud_loss_rate": PCT,
    "avg_txn_value": "$0.00",
    "fee_per_txn": "$0.00",
    "processing_cost_per_txn": "$0.00",
    "servicing_cost_per_merchant": "$#,##0",
    "starting_merchants": "#,##0.0",
    "gross_adds_per_month": "#,##0.00",
    "txns_per_merchant": "#,##0",
}
LEVER_FORMATS = {"txn_growth_add": "0.000%"}

FIRST_MONTH_COL = 3  # column C


def _col(i: int) -> str:
    return get_column_letter(i)


def _write_drivers(ws: Worksheet, inputs: ModelInputs) -> dict[str, str]:
    """Write inputs and return absolute references keyed by name."""
    refs: dict[str, str] = {}
    ws["A1"] = "PULSE - model drivers (simulated business, synthetic assumptions)"
    ws["A1"].font = TITLE
    ws["A2"] = "Blue cells are inputs. Change them and the Model sheet recalculates."

    ws["A4"] = "Segment driver"
    for j, seg in enumerate(inputs.segments):
        c = ws.cell(row=4, column=2 + j, value=seg.label)
        c.font = BOLD
        c.fill = HEADER_FILL
    ws["A4"].font = BOLD
    ws["A4"].fill = HEADER_FILL

    row = 5
    for name in NUMERIC_FIELDS:
        ws.cell(row=row, column=1, value=name)
        for j, seg in enumerate(inputs.segments):
            c = ws.cell(row=row, column=2 + j, value=getattr(seg, name))
            c.font = INPUT_FONT
            c.number_format = FIELD_FORMATS.get(name, "General")
            refs[f"{seg.key}.{name}"] = f"Drivers!${_col(2 + j)}${row}"
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Levers (1.0 / 0 = base case)").font = BOLD
    row += 1
    for name, value in asdict(inputs.levers).items():
        ws.cell(row=row, column=1, value=name)
        c = ws.cell(row=row, column=2, value=value)
        c.font = INPUT_FONT
        c.number_format = LEVER_FORMATS.get(name, "0.00")
        refs[f"lever.{name}"] = f"Drivers!$B${row}"
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Company-wide").font = BOLD
    row += 1
    g = inputs.globals
    for name, value, fmt in (
        ("churn_price_elasticity", g.churn_price_elasticity, "0.00"),
        ("fixed_opex_monthly", g.fixed_opex_monthly, "$#,##0"),
        ("fixed_opex_growth_annual", g.fixed_opex_growth_annual, PCT),
    ):
        ws.cell(row=row, column=1, value=name)
        c = ws.cell(row=row, column=2, value=value)
        c.font = INPUT_FONT
        c.number_format = fmt
        refs[f"global.{name}"] = f"Drivers!$B${row}"
        row += 1

    ws.cell(row=row, column=1, value="seasonality (Jan..Dec)")
    for k, v in enumerate(g.seasonality):
        c = ws.cell(row=row, column=2 + k, value=v)
        c.font = INPUT_FONT
        c.number_format = "0.00"
    refs["global.seasonality"] = f"Drivers!$B${row}:${_col(13)}${row}"
    row += 2

    ws.cell(row=row, column=1, value="Derived: effective monthly churn").font = BOLD
    for j, seg in enumerate(inputs.segments):
        base = refs[f"{seg.key}.monthly_churn"]
        formula = (
            f"=MAX(0,{base}*{refs['lever.churn_mult']}"
            f"*(1+{refs['global.churn_price_elasticity']}*({refs['lever.price_mult']}-1)))"
        )
        c = ws.cell(row=row, column=2 + j, value=formula)
        c.number_format = "0.000%"
        refs[f"{seg.key}.effective_churn"] = f"Drivers!${_col(2 + j)}${row}"

    ws.column_dimensions["A"].width = 34
    for j in range(2, 14):
        ws.column_dimensions[_col(j)].width = 15
    ws.freeze_panes = "B5"
    return refs


SEGMENT_LINES = [
    "Merchants",
    "Txns per merchant",
    "Transactions",
    "Avg transaction value",
    "Payment volume (TPV)",
    "Revenue",
    "Processing cost",
    "Fraud loss",
    "Servicing cost",
    "Contribution profit",
    "Contribution margin",
]


def _write_model(ws: Worksheet, inputs: ModelInputs, refs: dict[str, str]) -> dict[str, int]:
    """Write formula rows. Returns row numbers of consolidated lines for the summary sheet."""
    n = inputs.horizon_months
    ws["A1"] = "PULSE - 36-month driver model (all cells are formulas)"
    ws["A1"].font = TITLE
    ws["A2"], ws["A3"], ws["A4"], ws["A5"] = "Month", "Period", "Fiscal year", "Seasonality"
    for i in range(n):
        col = _col(FIRST_MONTH_COL + i)
        ws[f"{col}2"] = i + 1
        ws[f"{col}3"] = f"=DATE({inputs.start_date.year},{inputs.start_date.month}+{col}2-1,1)"
        ws[f"{col}3"].number_format = "mmm yy"
        ws[f"{col}4"] = f"=INT(({col}2-1)/12)+1"
        ws[f"{col}5"] = f"=INDEX({refs['global.seasonality']},MONTH({col}3))"
        ws[f"{col}5"].number_format = "0.00"
        for r in (2, 3, 4):
            ws[f"{col}{r}"].font = BOLD
            ws[f"{col}{r}"].fill = HEADER_FILL

    seg_rows: dict[str, dict[str, int]] = {}
    row = 7
    for seg in inputs.segments:
        k = seg.key
        ws.cell(row=row, column=1, value=seg.label).font = BOLD
        rows = {line: row + 1 + i for i, line in enumerate(SEGMENT_LINES)}
        seg_rows[k] = rows
        for line, r in rows.items():
            ws.cell(row=r, column=1, value=line)
            ws.cell(row=r, column=2, value=k)
        for i in range(n):
            c = _col(FIRST_MONTH_COL + i)
            prev = _col(FIRST_MONTH_COL + i - 1)
            m_prev = refs[f"{k}.starting_merchants"] if i == 0 else f"{prev}{rows['Merchants']}"
            adds = f"{refs[f'{k}.gross_adds_per_month']}*{refs['lever.gross_adds_mult']}"
            price = refs["lever.price_mult"]
            pc = refs["lever.processing_cost_mult"]
            formulas = {
                "Merchants": f"={m_prev}*(1-{refs[f'{k}.effective_churn']})+{adds}",
                "Txns per merchant": (
                    f"={refs[f'{k}.txns_per_merchant']}"
                    f"*(1+{refs[f'{k}.txn_growth_monthly']}+{refs['lever.txn_growth_add']})^({c}$2-1)"
                ),
                "Transactions": f"={c}{rows['Merchants']}*{c}{rows['Txns per merchant']}*{c}$5",
                "Avg transaction value": (
                    f"={refs[f'{k}.avg_txn_value']}*{refs['lever.atv_mult']}"
                    f"*(1+{refs[f'{k}.atv_growth_annual']})^(({c}$2-1)/12)"
                ),
                "Payment volume (TPV)": f"={c}{rows['Transactions']}*{c}{rows['Avg transaction value']}",
                "Revenue": (
                    f"={c}{rows['Payment volume (TPV)']}*{refs[f'{k}.take_rate_pct']}*{price}"
                    f"+{c}{rows['Transactions']}*{refs[f'{k}.fee_per_txn']}*{price}"
                ),
                "Processing cost": (
                    f"={c}{rows['Payment volume (TPV)']}*{refs[f'{k}.processing_cost_pct']}*{pc}"
                    f"+{c}{rows['Transactions']}*{refs[f'{k}.processing_cost_per_txn']}*{pc}"
                ),
                "Fraud loss": (
                    f"={c}{rows['Payment volume (TPV)']}*{refs[f'{k}.fraud_loss_rate']}*{refs['lever.fraud_mult']}"
                ),
                "Servicing cost": f"={c}{rows['Merchants']}*{refs[f'{k}.servicing_cost_per_merchant']}",
                "Contribution profit": (
                    f"={c}{rows['Revenue']}-{c}{rows['Processing cost']}"
                    f"-{c}{rows['Fraud loss']}-{c}{rows['Servicing cost']}"
                ),
                "Contribution margin": (
                    f"=IF({c}{rows['Revenue']}=0,0,{c}{rows['Contribution profit']}/{c}{rows['Revenue']})"
                ),
            }
            for line, formula in formulas.items():
                cell = ws[f"{c}{rows[line]}"]
                cell.value = formula
                if line == "Contribution margin":
                    cell.number_format = PCT1
                elif line == "Avg transaction value":
                    cell.number_format = "$0.00"
                else:
                    cell.number_format = USD
        ws[f"A{rows['Contribution profit']}"].font = BOLD
        row = rows["Contribution margin"] + 2

    ws.cell(row=row, column=1, value="Consolidated").font = BOLD
    total_lines = [
        "Payment volume (TPV)",
        "Revenue",
        "Processing cost",
        "Fraud loss",
        "Servicing cost",
        "Contribution profit",
    ]
    tot_rows = {line: row + 1 + i for i, line in enumerate(total_lines)}
    tot_rows["Fixed opex"] = row + 1 + len(total_lines)
    tot_rows["Operating profit"] = tot_rows["Fixed opex"] + 1
    for line, r in tot_rows.items():
        ws.cell(row=r, column=1, value=line)
        ws.cell(row=r, column=2, value="total")
    for i in range(n):
        c = _col(FIRST_MONTH_COL + i)
        for line in total_lines:
            parts = "+".join(f"{c}{seg_rows[s.key][line]}" for s in inputs.segments)
            ws[f"{c}{tot_rows[line]}"] = f"={parts}"
            ws[f"{c}{tot_rows[line]}"].number_format = USD
        ws[f"{c}{tot_rows['Fixed opex']}"] = (
            f"={refs['global.fixed_opex_monthly']}*(1+{refs['global.fixed_opex_growth_annual']})^({c}$4-1)"
        )
        ws[f"{c}{tot_rows['Operating profit']}"] = f"={c}{tot_rows['Contribution profit']}-{c}{tot_rows['Fixed opex']}"
        for line in ("Fixed opex", "Operating profit"):
            ws[f"{c}{tot_rows[line]}"].number_format = USD
        ws[f"{c}{tot_rows['Operating profit']}"].border = TOTAL_BORDER

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 11
    for i in range(n):
        ws.column_dimensions[_col(FIRST_MONTH_COL + i)].width = 13
    ws.freeze_panes = "C6"
    ws.sheet_properties.tabColor = "2A9D8F"
    return tot_rows


def _write_summary(ws: Worksheet, inputs: ModelInputs, tot_rows: dict[str, int]) -> None:
    n = inputs.horizon_months
    last = _col(FIRST_MONTH_COL + n - 1)
    ws["A1"] = "PULSE - fiscal-year summary (formulas over the Model sheet)"
    ws["A1"].font = TITLE
    for j, fy in enumerate((1, 2, 3)):
        c = ws.cell(row=3, column=2 + j, value=f"FY{fy}")
        c.font = BOLD
        c.fill = HEADER_FILL
    ws.cell(row=3, column=5, value="3-year total").font = BOLD
    ws.cell(row=3, column=5).fill = HEADER_FILL
    lines = [
        "Payment volume (TPV)",
        "Revenue",
        "Processing cost",
        "Fraud loss",
        "Servicing cost",
        "Contribution profit",
        "Fixed opex",
        "Operating profit",
    ]
    for i, line in enumerate(lines):
        r = 4 + i
        ws.cell(row=r, column=1, value=line)
        src = tot_rows[line]
        for j, fy in enumerate((1, 2, 3)):
            cell = ws.cell(
                row=r,
                column=2 + j,
                value=f"=SUMIF(Model!$C$4:${last}$4,{fy},Model!$C${src}:${last}${src})",
            )
            cell.number_format = USD_M
        tot = ws.cell(row=r, column=5, value=f"=SUM(B{r}:D{r})")
        tot.number_format = USD_M
    r = 4 + len(lines)
    ws.cell(row=r, column=1, value="Contribution margin")
    for j in range(4):
        col = _col(2 + j)
        cell = ws.cell(row=r, column=2 + j, value=f"={col}9/{col}5")
        cell.number_format = PCT1
    ws.column_dimensions["A"].width = 26
    for j in range(2, 6):
        ws.column_dimensions[_col(j)].width = 16


def _write_scenarios(ws: Worksheet) -> None:
    ws["A1"] = "Scenario results (values from the Python engine)"
    ws["A1"].font = TITLE
    headers = ["Scenario", "Fiscal year", "Revenue", "Contribution profit", "Contribution margin", "Operating profit"]
    for j, h in enumerate(headers):
        c = ws.cell(row=3, column=1 + j, value=h)
        c.font = BOLD
        c.fill = HEADER_FILL
    row = 4
    for s in SCENARIOS:
        a = run_scenario(s.key).annual.query("segment == 'total'")
        for _, r in a.iterrows():
            vals = [
                s.name,
                f"FY{int(r.fiscal_year)}",
                r.revenue,
                r.contribution_profit,
                r.contribution_margin,
                r.operating_profit,
            ]
            for j, v in enumerate(vals):
                c = ws.cell(row=row, column=1 + j, value=v)
                c.number_format = PCT1 if j == 4 else USD_M
            row += 1
    row += 1
    for s in SCENARIOS:
        ws.cell(row=row, column=1, value=s.name).font = BOLD
        ws.cell(row=row, column=2, value=s.narrative).alignment = Alignment(wrap_text=False)
        row += 1
    for j, w in enumerate((14, 12, 16, 20, 20, 18)):
        ws.column_dimensions[_col(1 + j)].width = w


def _write_sensitivity(ws: Worksheet) -> None:
    ws["A1"] = "Sensitivity: 36-month contribution profit, one driver at a time"
    ws["A1"].font = TITLE
    t = run_tornado()
    headers = ["Rank", "Driver", "Flex range", "CP at low case", "CP at high case", "Swing"]
    for j, h in enumerate(headers):
        c = ws.cell(row=3, column=1 + j, value=h)
        c.font = BOLD
        c.fill = HEADER_FILL
    for i, r in t.iterrows():
        vals = [int(r["rank"]), r.label, r.range_label, r.cp_low, r.cp_high, r.swing]
        for j, v in enumerate(vals):
            c = ws.cell(row=4 + i, column=1 + j, value=v)
            if j >= 3:
                c.number_format = USD_M
    for j, w in enumerate((7, 38, 26, 18, 18, 14)):
        ws.column_dimensions[_col(1 + j)].width = w


def build_workbook(inputs: ModelInputs | None = None) -> Workbook:
    inputs = inputs or ModelInputs()
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    drivers = wb.create_sheet("Drivers")
    model = wb.create_sheet("Model")
    refs = _write_drivers(drivers, inputs)
    tot_rows = _write_model(model, inputs, refs)
    _write_summary(summary, inputs, tot_rows)
    _write_scenarios(wb.create_sheet("Scenarios"))
    _write_sensitivity(wb.create_sheet("Sensitivity"))
    return wb


def write_workbook(path: Path = DEFAULT_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    build_workbook().save(path)
    return path


if __name__ == "__main__":
    print(f"Wrote {write_workbook()}")
