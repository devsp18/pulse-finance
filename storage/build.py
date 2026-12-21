"""Run every scenario and the sensitivity analysis, then persist to SQLite.

python -m storage.build              # writes data/pulse.db
python -m storage.build --excel      # also writes output/pulse_model.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path

from scenarios.definitions import SCENARIOS, run_scenario
from sensitivity.tornado import run_tornado
from storage import db


def build(db_path: Path = db.DEFAULT_DB_PATH) -> Path:
    conn = db.connect(db_path)
    try:
        for s in SCENARIOS:
            db.save_scenario(conn, s.key, s.name, s.narrative, run_scenario(s.key))
        db.save_sensitivity(conn, run_tornado())
        annual = db.annual_by_scenario(conn)
        top = db.sensitivity(conn).iloc[0]
    finally:
        conn.close()

    print(f"Wrote {db_path}")
    for _, r in annual.iterrows():
        print(
            f"  {r.scenario_name:<9} FY{r.fiscal_year}  revenue ${r.revenue / 1e6:6.2f}M  "
            f"contribution ${r.contribution_profit / 1e6:6.2f}M  margin {r.contribution_margin:5.1%}"
        )
    print(f"  Largest lever: {top.label}, 36-month contribution swing ${top.swing / 1e6:.2f}M")
    return db_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=db.DEFAULT_DB_PATH)
    parser.add_argument("--excel", action="store_true", help="also write the Excel workbook")
    args = parser.parse_args()
    build(args.db)
    if args.excel:
        from export.excel import write_workbook

        print(f"Wrote {write_workbook()}")


if __name__ == "__main__":
    main()
