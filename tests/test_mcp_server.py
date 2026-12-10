import pytest
from mcp.server.mcpserver.exceptions import ToolError

from nba_identity_lab import mcp_server
from nba_identity_lab.warehouse.query import WarehouseNotBuiltError


def test_sql_errors_reach_claude_with_their_message(monkeypatch) -> None:
    def broken(_db, _sql):
        import duckdb

        raise duckdb.BinderException('Referenced column "nope" not found')

    monkeypatch.setattr(mcp_server.query, "run_query", broken)
    with pytest.raises(ToolError, match='column "nope" not found'):
        mcp_server.run_query("SELECT nope")


def test_missing_warehouse_is_reported(monkeypatch) -> None:
    def missing(_db):
        raise WarehouseNotBuiltError("run `nba-identity-lab build` first")

    monkeypatch.setattr(mcp_server.query, "list_tables", missing)
    with pytest.raises(ToolError, match="nba-identity-lab build"):
        mcp_server.list_tables()
