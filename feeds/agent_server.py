#!/usr/bin/env python3
"""The tools of one agent of the feeds chain, as an MCP server over stdio. run_agent.py gives it to `claude`.

Usage: python agent_server.py ROLE PROJECT FIRST LAST NAME     ROLE: grader, digest or checker

An agent has these tools and no others: no shell, no files, no web. The server is bound to one project and one
period, so an agent grades and commits there only. SQL reads the files of the store and nothing else, and `fetch`
reads issues and pull requests on github.com only.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcp.server.mcpserver import MCPServer  # noqa: E402

import text  # noqa: E402
import tools  # noqa: E402

ROLES = {"grader": ("timeline", "grade"),
         "digest": ("schema", "timeline", "line", "query", "item", "body", "fetch",
                    "digest_add", "digest_draft", "digest_drop", "digest_commit"),
         "checker": ("schema", "digest", "timeline", "line", "query", "item", "body", "fetch")}
VERDICTS = {"grader": "", "digest": "keep,unsure", "checker": ""}  # the lines of the timeline that a role reads


def build(role, project, first, last, name):
    """The server of one agent. name goes into what the agent stores."""
    tools.LOCKED = True

    def timeline(page: int = 1) -> str:
        """One page of the timeline of the project: every item as one header line, in date order."""
        return tools.timeline(project, page, VERDICTS[role], first, last)

    def grade(page: int, toss: str = "", keep: str = "") -> str:
        """Hand in the verdicts of one page of the timeline. toss and keep are line numbers, for example
        3,7,12-15. A line in neither list is stored as unsure. A second hand-in of a page replaces the first."""
        return tools.grade(project, page, toss, keep, name, first, last)

    def schema() -> str:
        """What the store holds: every table and view with its columns."""
        return tools.schema()

    def line(n: int) -> str:
        """The full item of timeline line n: its facts, every snapshot, its events, links and paths."""
        return tools.line(project, n)

    def query(sql: str, limit: int = 200) -> str:
        """Run one read-only SQL statement (DuckDB dialect) against the store. Returns tab-separated rows."""
        return tools.run(sql, min(max(limit, 1), 2000))

    def item(item_id: str) -> str:
        """Everything about one item of the project: its facts, every snapshot, its events, links and paths.
        item_id like pr/6254."""
        return tools.item(item_id, project)

    def body(item_id: str) -> str:
        """The stored text of an item of the project (pull request, issue, release notes, blog post, discussion),
        latest version. item_id like pr/6254."""
        return tools.body(item_id, project)

    def fetch(url: str) -> str:
        """An issue or a pull request on github.com with its comments and reviews, by its address. Use on need
        only. Every call is logged."""
        if not text.GITHUB_ITEM.match(url):
            return "Refused: this tool reads only the address of an issue or a pull request on github.com."
        return text.fetch(url, name)

    def digest(which: str = "headlines") -> str:
        """The digest of the period: `headlines` (one line per entry, with its id), one entry (7) or a range of
        numbers (1-10) in full."""
        return tools.digest(project, which, first)

    def digest_add(entries: list[dict]) -> str:
        """Stage one or more entries of the digest. An entry has date, headline, state, what and sources. Every
        entry of the call is checked, and none is staged when one has a fault. An entry with the headline of a
        staged entry replaces it."""
        return tools.digest_add(project, json.dumps({"entries": entries}))

    def digest_draft() -> str:
        """The staged entries, one line each, with a number per entry."""
        return tools.digest_draft(project)

    def digest_drop(n: int) -> str:
        """Remove staged entry n. The numbers are those of digest_draft."""
        return tools.digest_drop(project, n)

    def digest_commit(no_news: bool = False) -> str:
        """Put the staged entries in the store as the digest of the period. Nothing is in the digest before that.
        no_news: commit a digest with no entries, when nothing in the period is news and nothing is staged."""
        return tools.digest_commit(project, first, last, name, no_news)

    made = locals()
    server = MCPServer("feeds")
    for tool in ROLES[role]:
        server.add_tool(made[tool])
    return server


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] not in ROLES:
        sys.exit(__doc__)
    build(*sys.argv[1:]).run("stdio")
