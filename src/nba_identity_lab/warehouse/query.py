"""Safe, read-only access to the warehouse for exploration (used by the MCP server).

Every call opens a short-lived **read-only** connection with external file access disabled:

* queries cannot modify the warehouse nor read or write other files on disk;
* no lock is kept between calls, so ``nba-identity-lab build`` can replace the file at any time.
"""

from __future__ import annotations

import re
from pathlib import Path

import duckdb

MAX_ROWS = 200
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class WarehouseNotBuiltError(FileNotFoundError):
    """The DuckDB file does not exist yet: run ``nba-identity-lab build``."""


# Applied when the database is opened. DuckDB shares one database instance per file within a
# process: settings changed after opening would hit the lock set by an earlier connection still
# alive (e.g. one not yet garbage-collected in the MCP server's worker threads). Passing the same
# config at every open is accepted, and the lock stops queries from re-enabling file access.
SAFE_CONFIG = {"enable_external_access": False, "lock_configuration": True}


def connect(db_path: Path) -> duckdb.DuckDBPyConnection:
    if not db_path.is_file():
        raise WarehouseNotBuiltError(f"{db_path} not found: run `nba-identity-lab build` first")
    return duckdb.connect(str(db_path), read_only=True, config=dict(SAFE_CONFIG))


def to_markdown(columns: list[str], rows: list[tuple[object, ...]]) -> str:
    def cell(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, float):
            return f"{value:.4g}"
        return str(value).replace("|", "\\|")

    lines = [
        "| " + " | ".join(columns) + " |",
        "|" + "---|" * len(columns),
        *("| " + " | ".join(cell(v) for v in row) + " |" for row in rows),
    ]
    return "\n".join(lines)


def list_tables(db_path: Path) -> str:
    with connect(db_path) as con:
        rows = con.execute(
            """
            SELECT schema_name, table_name, estimated_size AS rows, comment
            FROM duckdb_tables()
            ORDER BY schema_name DESC, table_name
            """
        ).fetchall()
    return to_markdown(["schema", "table", "rows", "description"], rows)


def describe_table(db_path: Path, table: str, schema: str = "staging") -> str:
    if not (_IDENTIFIER.match(table) and _IDENTIFIER.match(schema)):
        raise ValueError(f"Invalid table name {schema}.{table}")
    with connect(db_path) as con:
        rows = con.execute(
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = ? AND table_name = ? ORDER BY ordinal_position",
            [schema, table],
        ).fetchall()
    if not rows:
        raise ValueError(f"Unknown table {schema}.{table}")
    return to_markdown(["column", "type"], rows)


def run_query(db_path: Path, sql: str, max_rows: int = MAX_ROWS) -> str:
    """Run one read-only SQL query and return at most ``max_rows`` rows as Markdown."""
    with connect(db_path) as con:
        cursor = con.execute(sql)
        if cursor.description is None:
            return "Query returned no result set."
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(max_rows + 1)
    table = to_markdown(columns, rows[:max_rows])
    if len(rows) > max_rows:
        table += f"\n\n(First {max_rows} rows only: add a LIMIT or aggregate.)"
    return table
