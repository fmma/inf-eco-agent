#!/usr/bin/env python3
"""Test of the tools that an agent gets: each role has its own tools, they are bound to one project and one period,
and SQL reads the store only. Also the period that the runner gives the agents. The test reads the items of the store through links and writes to a temporary
directory, so the real store is not changed.

Usage: python test_agents.py [PROJECT]     (default LMCache)
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_server  # noqa: E402
import run_agent  # noqa: E402
import tools  # noqa: E402

P = sys.argv[1] if len(sys.argv) > 1 else "LMCache"


def names(server):
    return {t.name for t in asyncio.run(server.list_tools())}


def call(server, name, **args):
    return asyncio.run(server.call_tool(name, args)).content[0].text


async def over_stdio(first, last):
    """The server as `claude` starts it. It reads the real store and writes nothing."""
    params = StdioServerParameters(command=sys.executable, args=[str(HERE / "agent_server.py"), "grader", P, first, last, "test"],
                                   env=dict(os.environ))
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        found = {t.name for t in (await s.list_tools()).tools}
        page = (await s.call_tool("timeline", {"page": 1})).content[0].text
    return found, page


real = tools._lines(P)[1]
first, last = real[len(real) * 3 // 5]["day"], real[-1]["day"]
found, page = asyncio.run(over_stdio(first, last))
assert found == {"timeline", "grade"} and page.startswith(f"{P} timeline of {first} to {last}, page 1 of "), page[:200]
usage = subprocess.run([sys.executable, str(HERE / "agent_server.py"), "writer", P, first, last, "test"], capture_output=True, text=True)
assert usage.returncode and "ROLE: grader, digest or checker" in usage.stderr, "an unknown role starts no server"

with tempfile.TemporaryDirectory() as tmp:
    store = Path(tmp) / "feeds" / "store"
    store.mkdir(parents=True)
    for name in tools.projects():  # the views bind only over the whole store, so link every project
        (store / name).symlink_to((tools.STORE / name).resolve())
    (Path(tmp) / "outside.json").write_text('{"secret": 1}\n')
    tools.ROOT, tools.STORE, tools.CON = Path(tmp), store, None
    tools.LINES.clear()
    one = [x for x in tools._view(P, first, last)[1] if x["page"] == 1]
    a, b = one[0], one[1]

    grader = agent_server.build("grader", P, first, last, "test-grader")
    assert names(grader) == {"timeline", "grade"}
    assert call(grader, "timeline", page=1).startswith(f"{P} timeline of {first} to {last}, page 1 of ")
    assert call(grader, "grade", page=1, toss=str(a["n"])).startswith("Stored page 1 of ")
    rows = [json.loads(x) for x in (store / "_grades" / P / "grades.jsonl").read_text().splitlines()]
    assert [r["item"] for r in rows] == [x["item"] for x in one] and {r["grader"] for r in rows} == {"test-grader"}
    old = next(x for x in tools._lines(P)[1] if x["day"] < first and not x["pinned"])
    assert call(grader, "grade", page=1, toss=str(old["n"])).startswith("Refused, nothing stored"), "not in the period"

    # an older digest, so that the digest of the period has to leave it alone
    entry = {"date": old["day"], "headline": "An older entry", "state": "Open", "what": "A test.", "sources": [old["item"]]}
    assert tools.digest_add(P, json.dumps({"entries": [entry]})).startswith("Staged 1 entries")
    assert tools.digest_commit(P, "2026-01-01", first, "test").startswith("Committed 1 entries")

    digest = agent_server.build("digest", P, first, last, "test-digest")
    assert names(digest) == {"schema", "timeline", "line", "query", "item", "body", "fetch",
                             "digest_add", "digest_draft", "digest_drop", "digest_commit"}
    page = call(digest, "timeline", page=1)
    assert "only keep,unsure" in page and f"\n{a['n']} " not in page and f"\n{b['n']} ? " in page, "the tossed line is left out"
    assert call(digest, "line", n=b["n"]).startswith("== item") and b["item"] in call(digest, "item", item_id=b["item"])
    assert "digest_covered:" in call(digest, "schema")
    assert call(digest, "query", sql=f"select count(*) from items where project = '{P}'").split("\n")[1].isdigit()
    for sql in ("select content from read_text('/etc/hostname')", f"select * from read_json_auto('{tmp}/outside.json')",
                "select count(*) from glob('/home/*')", "select * from read_text('https://example.org/')"):
        assert call(digest, "query", sql=sql).startswith("Error: Permission Error"), sql
    for sql in ("set enable_external_access = true", "attach '/tmp/x.duckdb'", "copy items to '/tmp/x.csv'"):
        assert call(digest, "query", sql=sql).startswith("Refused"), sql
    for url in ("https://example.org/", "http://127.0.0.1:3200/", "file:///etc/hostname",
                'https://github.com/a"){viewer{login}}#/b/issues/1'):
        assert call(digest, "fetch", url=url).startswith("Refused"), url
    entry = {"date": b["day"], "headline": "A new entry", "state": "Open", "what": "A test.", "sources": [f"line {b['n']}"]}
    assert call(digest, "digest_commit").startswith("Refused: nothing is staged")
    assert call(digest, "digest_add", entries=[{**entry, "state": "Done"}]).startswith("Refused")
    assert call(digest, "digest_add", entries=[entry]).startswith("Staged 1 entries")
    assert "A new entry" in call(digest, "digest_draft")
    out = call(digest, "digest_commit")
    assert out.startswith(f"Committed 1 entries for {P} ({P}-2 to {P}-2, 1 sources) for the period {first} to {last}. "
                          f"1 older entries stay."), out
    periods = tools._periods(P)
    assert [(p["first_day"], p["last_day"], p["digester"]) for p in periods] == [("2026-01-01", first, "test"),
                                                                                (first, last, "test-digest")]

    checker = agent_server.build("checker", P, first, last, "test-checker")
    assert names(checker) == {"schema", "digest", "timeline", "line", "query", "item", "body", "fetch"}
    heads = call(checker, "digest")
    assert f"({P}-2)" in heads and f"({P}-1)" not in heads and f"covered period {first} to {last}" in heads, heads
    assert "A test." in call(checker, "digest", which="2") and call(checker, "digest", which="1") == f"No entry 1 for {P}."
    page = call(checker, "timeline", page=1)
    assert "only" not in page.split("\n")[0] and f"\n{a['n']} " in page, "the checker reads every line"
    assert f"({P}-1)" in tools.digest(P, "headlines"), "the older digest is still in the store"

    # the runner: the period begins where the last final digest ends
    tools.CON = None
    stored = run_agent.facts(P)["last"]
    assert stored >= last and run_agent.facts(P)["collected"] >= stored
    window = tools.connect().execute("select cast(min(start) as varchar) from streams where project = $1", [P]).fetchone()[0]
    for edition, start in (("2025-12-31", window), (first, first), (last, last)):  # no final digest, one, both
        run_agent.EDITION = edition
        f = run_agent.facts(P)
        assert (f["start"], f["last"]) == (start, stored), (edition, f)
    run_agent.EDITION = first
    f = run_agent.facts(P)
    pages, total = run_agent.ungraded_pages(P)
    assert total == len(tools._view(P, first, stored)[1]) and 1 not in pages and 2 in pages, "page 1 of the period has grades"
    assert len(run_agent.lines_of(P, "keep,unsure")) == total - 1
    assert tools.digest_period_fault(P, f["start"], f["last"]) is None, "the digest of the quarter so far can be replaced"
    for role in agent_server.ROLES:
        text = run_agent.prompt_for(role, P, f, "1 to 2")
        assert not set(re.findall(r"<[a-z_]+>", text)) - {"<version>"}, role
        assert f"{first} to {stored}" in text and ("What weighs more in the report" in text) == (role == "digest")
    args = json.loads(run_agent.server_for("grader", P, f))["mcpServers"]["feeds"]["args"]
    assert args[1:] == ["grader", P, first, stored, "opus-grader"], args
    run_agent.chain = lambda project: project != "B"
    assert run_agent.chains(["A", "B", "C"]) == ["B"], "the projects with no result are reported"
    held = run_agent.hold_store()
    try:
        run_agent.hold_store()
        raise AssertionError("the store was held twice")
    except SystemExit as e:
        assert "in use" in str(e)
    held.close()
    run_agent.hold_store().close()

print("ok")
