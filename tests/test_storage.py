"""SQLite round trip: what the SQL reports equals what the engine computed."""

import pytest

from scenarios.definitions import run_scenario
from storage import db
from storage.build import build


@pytest.fixture(scope="module")
def conn(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "pulse.db"
    build(path)
    c = db.connect(path)
    yield c
    c.close()


def test_row_counts(conn):
    assert conn.execute("SELECT COUNT(*) FROM scenario_run").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM segment_month").fetchone()[0] == 3 * 36 * 4
    assert conn.execute("SELECT COUNT(*) FROM sensitivity_result").fetchone()[0] == 6


@pytest.mark.parametrize("key", ["base", "upside", "downside"])
def test_sql_annual_rollup_matches_engine(conn, key):
    sql = db.annual_by_scenario(conn).query("scenario_key == @key").reset_index(drop=True)
    eng = run_scenario(key).annual.query("segment == 'total'").reset_index(drop=True)
    for col in ("revenue", "contribution_profit", "operating_profit"):
        assert sql[col].to_numpy() == pytest.approx(eng[col].to_numpy())


def test_rebuild_is_idempotent(conn, tmp_path):
    before = conn.execute("SELECT SUM(revenue) FROM segment_month").fetchone()[0]
    for _ in range(2):
        db.save_scenario(conn, "base", "Base", "n/a", run_scenario("base"))
    after = conn.execute("SELECT SUM(revenue) FROM segment_month").fetchone()[0]
    assert after == pytest.approx(before)


def test_sensitivity_table_ordered(conn):
    s = db.sensitivity(conn)
    assert s.iloc[0].driver == "pricing"
    assert list(s["rank"]) == [1, 2, 3, 4, 5, 6]
