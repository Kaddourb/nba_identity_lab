from pathlib import Path

import duckdb
import pytest

from nba_identity_lab.warehouse.query import (
    WarehouseNotBuiltError,
    connect,
    describe_table,
    list_tables,
    run_query,
)


@pytest.fixture
def db(tmp_path) -> Path:
    path = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE SCHEMA staging")
        con.execute("CREATE TABLE staging.team_base AS SELECT range AS team_id FROM range(300)")
        con.execute("COMMENT ON TABLE staging.team_base IS 'Box score'")
    return path


def test_list_and_describe(db) -> None:
    assert "| staging | team_base | 300 | Box score |" in list_tables(db)
    assert "| team_id | BIGINT |" in describe_table(db, "team_base")
    with pytest.raises(ValueError):
        describe_table(db, "team_base; DROP TABLE x")
    with pytest.raises(ValueError, match="Unknown"):
        describe_table(db, "nope")


def test_query_results_are_capped(db) -> None:
    small = run_query(db, "SELECT count(*) AS n FROM staging.team_base")
    assert small.splitlines()[-1] == "| 300 |"
    big = run_query(db, "SELECT * FROM staging.team_base", max_rows=10)
    assert "First 10 rows only" in big
    assert len([line for line in big.splitlines() if line.startswith("| ")]) == 11  # header + 10


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE staging.team_base",
        "CREATE TABLE staging.x AS SELECT 1",
        "COPY staging.team_base TO 'out.csv'",
        "SELECT * FROM read_csv('pyproject.toml')",
        "SET enable_external_access = true",
    ],
)
def test_writes_and_file_access_are_refused(db, sql) -> None:
    with pytest.raises(duckdb.Error):
        run_query(db, sql)


def test_connection_is_released_after_each_query(db, tmp_path) -> None:
    run_query(db, "SELECT 1")
    # On Windows a file held open cannot be replaced: this is what `build` does.
    replacement = tmp_path / "new.duckdb"
    duckdb.connect(str(replacement)).close()
    replacement.replace(db)


def test_queries_work_while_another_connection_is_alive(db) -> None:
    """Regression: DuckDB shares one instance per file in a process. A connection not yet
    garbage-collected made every later query fail with "configuration has been locked"."""
    lingering = connect(db)
    try:
        assert "| 300 |" in run_query(db, "SELECT count(*) FROM staging.team_base")
        with pytest.raises(duckdb.Error):
            run_query(db, "SELECT * FROM read_csv('pyproject.toml')")
    finally:
        lingering.close()


def test_missing_warehouse_is_explained(tmp_path) -> None:
    with pytest.raises(WarehouseNotBuiltError, match="nba-identity-lab build"):
        list_tables(tmp_path / "absent.duckdb")
