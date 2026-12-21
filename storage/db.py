"""SQLite persistence for scenario runs and sensitivity results.

The dashboard reads scenario comparisons from this database with plain SQL,
so the stored outputs (not just in-memory frames) are what get reported.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from model.engine import ModelResult

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pulse.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS scenario_run (
    scenario_key   TEXT PRIMARY KEY,
    scenario_name  TEXT NOT NULL,
    narrative      TEXT NOT NULL,
    levers_json    TEXT NOT NULL,
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS segment_month (
    scenario_key        TEXT NOT NULL REFERENCES scenario_run(scenario_key),
    period              TEXT NOT NULL,
    month_index         INTEGER NOT NULL,
    fiscal_year         INTEGER NOT NULL,
    segment             TEXT NOT NULL,
    merchants           REAL NOT NULL,
    transactions        REAL NOT NULL,
    tpv                 REAL NOT NULL,
    revenue             REAL NOT NULL,
    processing_cost     REAL NOT NULL,
    fraud_loss          REAL NOT NULL,
    servicing_cost      REAL NOT NULL,
    contribution_profit REAL NOT NULL,
    PRIMARY KEY (scenario_key, month_index, segment)
);

CREATE TABLE IF NOT EXISTS company_month (
    scenario_key     TEXT NOT NULL REFERENCES scenario_run(scenario_key),
    month_index      INTEGER NOT NULL,
    fixed_opex       REAL NOT NULL,
    PRIMARY KEY (scenario_key, month_index)
);

CREATE TABLE IF NOT EXISTS sensitivity_result (
    driver       TEXT PRIMARY KEY,
    label        TEXT NOT NULL,
    range_label  TEXT NOT NULL,
    base_cp      REAL NOT NULL,
    cp_low       REAL NOT NULL,
    cp_high      REAL NOT NULL,
    swing        REAL NOT NULL,
    rank         INTEGER NOT NULL
);
"""

ANNUAL_SQL = """
WITH seg AS (
    SELECT scenario_key, fiscal_year,
           SUM(revenue)             AS revenue,
           SUM(processing_cost)     AS processing_cost,
           SUM(fraud_loss)          AS fraud_loss,
           SUM(servicing_cost)      AS servicing_cost,
           SUM(contribution_profit) AS contribution_profit,
           SUM(tpv)                 AS tpv
    FROM segment_month
    GROUP BY scenario_key, fiscal_year
),
opex AS (
    SELECT scenario_key, (month_index - 1) / 12 + 1 AS fiscal_year, SUM(fixed_opex) AS fixed_opex
    FROM company_month
    GROUP BY scenario_key, fiscal_year
)
SELECT s.scenario_key, r.scenario_name, s.fiscal_year, s.tpv, s.revenue, s.processing_cost,
       s.fraud_loss, s.servicing_cost, s.contribution_profit,
       s.contribution_profit / s.revenue          AS contribution_margin,
       o.fixed_opex,
       s.contribution_profit - o.fixed_opex       AS operating_profit
FROM seg s
JOIN opex o USING (scenario_key, fiscal_year)
JOIN scenario_run r USING (scenario_key)
ORDER BY CASE s.scenario_key WHEN 'downside' THEN 1 WHEN 'base' THEN 2 ELSE 3 END, s.fiscal_year
"""


def connect(path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def save_scenario(conn: sqlite3.Connection, key: str, name: str, narrative: str, result: ModelResult) -> None:
    conn.execute("DELETE FROM segment_month WHERE scenario_key = ?", (key,))
    conn.execute("DELETE FROM company_month WHERE scenario_key = ?", (key,))
    conn.execute(
        "INSERT OR REPLACE INTO scenario_run VALUES (?, ?, ?, ?, ?)",
        (key, name, narrative, json.dumps(asdict(result.inputs.levers)), datetime.now(UTC).isoformat()),
    )
    seg = result.segment_monthly.assign(scenario_key=key, period=lambda d: d["period"].dt.strftime("%Y-%m"))
    cols = [
        "scenario_key",
        "period",
        "month_index",
        "fiscal_year",
        "segment",
        "merchants",
        "transactions",
        "tpv",
        "revenue",
        "processing_cost",
        "fraud_loss",
        "servicing_cost",
        "contribution_profit",
    ]
    conn.executemany(
        f"INSERT INTO segment_month ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
        seg[cols].itertuples(index=False, name=None),
    )
    cons = result.consolidated_monthly
    conn.executemany(
        "INSERT INTO company_month VALUES (?, ?, ?)",
        [(key, int(m), float(o)) for m, o in zip(cons["month_index"], cons["fixed_opex"], strict=True)],
    )
    conn.commit()


def save_sensitivity(conn: sqlite3.Connection, tornado: pd.DataFrame) -> None:
    conn.execute("DELETE FROM sensitivity_result")
    cols = ["driver", "label", "range_label", "base_cp", "cp_low", "cp_high", "swing", "rank"]
    conn.executemany(
        f"INSERT INTO sensitivity_result VALUES ({', '.join('?' * len(cols))})",
        tornado[cols].itertuples(index=False, name=None),
    )
    conn.commit()


def annual_by_scenario(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(ANNUAL_SQL, conn)


def sensitivity(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query("SELECT * FROM sensitivity_result ORDER BY rank", conn)


def monthly_revenue(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """
        SELECT scenario_key, period, month_index,
               SUM(revenue) AS revenue, SUM(contribution_profit) AS contribution_profit
        FROM segment_month
        GROUP BY scenario_key, period, month_index
        ORDER BY scenario_key, month_index
        """,
        conn,
    )
