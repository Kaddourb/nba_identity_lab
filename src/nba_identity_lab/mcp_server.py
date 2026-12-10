"""MCP server exposing the NBA Identity Lab warehouse to Claude, read-only.

Started by Claude Code from ``.mcp.json`` (``python -m nba_identity_lab.mcp_server``), it talks
over stdin/stdout and offers three tools: list tables, describe a table, run a SQL query.
All the safety rules live in :mod:`nba_identity_lab.warehouse.query`.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from pathlib import Path

import duckdb
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from nba_identity_lab import __version__
from nba_identity_lab.settings import Paths, find_project_root
from nba_identity_lab.warehouse import query

DB_PATH = Paths(find_project_root(Path(__file__).parent)).warehouse
READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)

server = MCPServer(
    name="nba-warehouse",
    version=__version__,
    instructions=(
        "Read-only access to the NBA Identity Lab DuckDB warehouse (NBA team stats, regular "
        "season, 2015-16 to the current season). Query the `staging` schema. Values are season "
        "TOTALS: divide by games, minutes or possessions yourself. Known limitations: hustle "
        "stats start in 2016-17; player tracking can miss 1-3 games (use its own gp/min). "
        "Column meanings: docs/DATA_DICTIONARY.md."
    ),
)


def readable_errors(tool: Callable[..., str]) -> Callable[..., str]:
    """Report expected failures (bad SQL, unknown table, missing warehouse) with their message.

    Without this, the MCP SDK treats any exception as a crash and Claude only sees
    "Error executing tool", with no way to fix its query.
    """

    @wraps(tool)
    def wrapper(*args: object, **kwargs: object) -> str:
        try:
            return tool(*args, **kwargs)
        except (duckdb.Error, ValueError, query.WarehouseNotBuiltError) as error:
            raise ToolError(f"{type(error).__name__}: {error}") from error

    return wrapper


@server.tool(annotations=READ_ONLY)
@readable_errors
def list_tables() -> str:
    """List every table of the warehouse with its row count and description."""
    return query.list_tables(DB_PATH)


@server.tool(annotations=READ_ONLY)
@readable_errors
def describe_table(table: str, schema: str = "staging") -> str:
    """List the columns and types of one table (default schema: staging)."""
    return query.describe_table(DB_PATH, table, schema)


@server.tool(annotations=READ_ONLY)
@readable_errors
def run_query(sql: str) -> str:
    """Run one read-only DuckDB SQL query and return up to 200 rows as a Markdown table.

    Example: SELECT d.team_abbreviation, a.pace FROM staging.team_advanced a
    JOIN staging.dim_team d USING (season, team_id) WHERE season = '2026-27'
    ORDER BY a.pace DESC LIMIT 5
    """
    return query.run_query(DB_PATH, sql)


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
