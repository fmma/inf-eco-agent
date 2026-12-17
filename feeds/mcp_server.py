#!/usr/bin/env python3
"""Read-only MCP server over the feeds store (stdio). The collector is the only writer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcp.server.mcpserver import MCPServer  # noqa: E402

import tools  # noqa: E402

server = MCPServer("inf-eco-feeds", instructions=tools.ABOUT)


@server.tool()
def schema() -> str:
    """What the store holds: every table and view with its columns. Call this first."""
    return tools.schema()


@server.tool()
def query(sql: str, limit: int = 200) -> str:
    """Run one read-only SQL statement (DuckDB dialect) against the store. Returns tab-separated rows."""
    return tools.run(sql, min(max(limit, 1), 2000))


@server.tool()
def item(item_id: str, project: str = "LMCache") -> str:
    """Everything about one item: its facts, every snapshot, its events, links and paths. item_id like pr/6254."""
    return tools.item(item_id, project)


@server.tool()
def body(item_id: str, project: str = "LMCache") -> str:
    """The stored text of an item (pull request, issue, release notes, blog post, discussion), latest version."""
    return tools.body(item_id, project)


@server.tool()
def fetch(url: str) -> str:
    """Text of what the store does not hold: a GitHub issue or pull request with its comments and reviews, an item
    from before the window, or any web page. Use on need only. Every call is logged."""
    return tools.fetch(url)


@server.tool()
def streams(project: str = "LMCache") -> str:
    """The completeness check: per stream and run, the stored count and the source's count."""
    return tools.streams(project)


if __name__ == "__main__":
    server.run("stdio")
