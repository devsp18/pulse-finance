"""The Excel workbook's live formulas reproduce the Python engine."""

import pytest
from pycel import ExcelCompiler

from export.excel import write_workbook


@pytest.fixture(scope="module")
def xl(tmp_path_factory):
    path = write_workbook(tmp_path_factory.mktemp("xl") / "pulse.xlsx")
    return ExcelCompiler(filename=str(path))


@pytest.mark.parametrize(("fy", "col"), [(1, "B"), (2, "C"), (3, "D")])
def test_fiscal_year_revenue_and_contribution(xl, base, fy, col):
    a = base.fiscal_year(fy)
    assert xl.evaluate(f"Summary!{col}5") == pytest.approx(a.revenue, rel=1e-9)
    assert xl.evaluate(f"Summary!{col}9") == pytest.approx(a.contribution_profit, rel=1e-9)
    assert xl.evaluate(f"Summary!{col}11") == pytest.approx(a.operating_profit, rel=1e-9)


def test_three_year_contribution(xl, base):
    assert xl.evaluate("Summary!E9") == pytest.approx(base.total_contribution_profit, rel=1e-9)
