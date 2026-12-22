#!/usr/bin/env python3
"""Test of the public server: the locked database, every tool over HTTP as a client calls it, hostile input,
the limits, and the limit of calls per caller. Needs feeds/public/feeds.duckdb (python build_public.py).
"""
import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import duckdb
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import public_server as ps  # noqa: E402

DB = HERE / "public" / "feeds.duckdb"


def test_locked_database():
    con = ps.open_db(DB)
    for sql in ("select * from read_text('/etc/hostname')", "select * from read_csv('/etc/passwd')",
                "copy (select 1) to '/tmp/feeds-test-out.csv'", "set enable_external_access = true",
                "set lock_configuration = false", "install httpfs", "attach '/tmp/feeds-test.duckdb' as x",
                "create table t as select 1", "delete from items"):
        try:
            con.execute(sql)
        except duckdb.Error:
            continue
        raise AssertionError(f"the locked database ran: {sql}")
    assert con.execute("select count(*) from items").fetchone()[0] > 0
    print("locked database: file access, settings, extensions and writes are refused")


def test_rate_limit():
    calls = []

    async def inner(scope, receive, send):
        calls.append(scope)

    async def run():
        limit, sent = ps.RateLimit(inner, per_minute=5), []

        async def send(m):
            sent.append(m)
        scope = {"type": "http", "headers": [(b"x-forwarded-for", b"203.0.113.9")], "client": ("127.0.0.1", 1)}
        for _ in range(8):
            await limit(scope, None, send)
        other = {"type": "http", "headers": [(b"x-forwarded-for", b"203.0.113.10")], "client": ("127.0.0.1", 1)}
        await limit(other, None, send)
        return sent
    sent = asyncio.run(run())
    refused = [m for m in sent if m.get("status") == 429]
    assert len(calls) == 6 and len(refused) == 3, (len(calls), len(refused))
    print("limit per caller: 5 of 8 calls pass for one address, and another address is not affected")


async def call(s, name, args):
    res = await s.call_tool(name, args)
    return res.is_error, res.content[0].text if res.content else ""


async def tools_over_http(url):
    async with streamable_http_client(url) as (r, w), ClientSession(r, w) as s:
        hello = await s.initialize()
        described = {t.name: t.description for t in (await s.list_tools()).tools}
        names = sorted(described)
        assert names == ["about", "body", "count", "digest", "digest_entry", "item", "items", "projects", "ranking", "search",
                         "timeline"], names
        ok = [("about", {}), ("projects", {}), ("digest", {"project": "LMCache", "since": "2026-12-01"}),
              ("digest_entry", {"id": "LMCache-50"}), ("search", {"text": "PM9E1"}),
              ("search", {"text": "flexible data placement", "project": "LMCache", "kind": "issue", "state": "open"}),
              ("timeline", {"project": "MFlashKV", "verdicts": "keep,unsure"}),
              ("timeline", {"project": "vLLM", "kinds": "release", "since": "2026-11-01"}),
              ("item", {"project": "LMCache", "item": "pr/6616"}), ("body", {"project": "LMCache", "item": "issue/7274"}),
              ("body", {"project": "LMCache", "item": "issue/7274", "offset": 8000}),
              ("count", {"table": "prs", "project": "DeepInfer", "date_field": "created", "since": "2026-09-26", "group_by": "state"}),
              ("count", {"table": "items", "kind": "commit", "project": "vLLM", "group_by": "author_domain", "since": "2026-09-26"}),
              ("count", {"table": "issues", "group_by": "project,state"}), ("count", {"table": "prs", "group_by": "label", "project": "NIXL"}),
              ("count", {"table": "prs", "group_by": "author", "sum": "additions", "project": "MFlashKV"}),
              ("count", {"table": "items", "kind": "commit", "project": "LMCache", "group_by": "author_domain,author"}),
              ("search", {"any": "samsung opends aisio", "project": "vLLM"}),
              ("search", {"pattern": "pm9[ae]\\d", "project": "vLLM"}), ("search", {"text": "rdma", "titles_only": True}),
              ("items", {"project": "vLLM", "ids": "pr/56076, pr/66805 pr/71409 issue/71139 nope/1", "text_chars": 300}),
              ("item", {"project": "MFlashKV", "item": "pr/8"}), ("item", {"project": "vLLM", "item": "issue/61024"}),
              ("ranking", {"table": "issues", "by": "reactions", "since": "2026-09-26"}),
              ("ranking", {"table": "prs", "by": "comments", "project": "LMCache", "state": "merged"})]
        assert "inside a longer word" in described["search"], described["search"]
        for text in (hello.instructions, described["search"]):  # the digests are the short way in
            assert "read `digest` first" in " ".join(text.split()), text
        assert all("author_role is the relation" in described[x] for x in ("item", "count")), described["item"]
        for name, args in ok:
            err, text = await call(s, name, args)
            assert not err and text and len(text) <= ps.MAX_CHARS + 200, (name, args, text[:300])
            print(f"--- {name} {args}\n{text[:260]}")
        err, text = await call(s, "count", {"table": "prs", "project": "DeepInfer", "date_field": "created",
                                            "since": "2026-09-26", "group_by": "state"})
        err, text = await call(s, "item", {"project": "vLLM", "item": "pr/74523"})
        assert not err and "author_commit_domains: intel.com (" in text, text[:400]
        err, text = await call(s, "items", {"project": "vLLM", "ids": "pr/74523 pr/71409 nope/1"})
        assert not err and text.count("author_commit_domains: ") == 2, text[:900]
        print("author hint: item and items give the mail domains of the commits of an author's merged pull requests")
        bad = [("search", {"text": "x'; drop table items; --"}), ("search", {"text": "a"}),
               ("digest", {"project": "vLLM' or '1'='1"}), ("digest_entry", {"id": "1; select 1"}),
               ("count", {"table": "items; drop table items"}), ("count", {"group_by": "project, (select 1)"}),
               ("count", {"table": "prs", "group_by": "state", "since": "2026-13-45"}),
               ("timeline", {"project": "vLLM", "kinds": "pr') or 1=1 --"}),
               ("item", {"project": "LMCache", "item": "pr/6616' or '1'='1"}), ("body", {"project": "nope", "item": "x"}),
               ("search", {"pattern": "(unclosed", "project": "vLLM"}), ("search", {"pattern": "cache"}),
               ("items", {"project": "vLLM", "ids": ""}), ("ranking", {"table": "prs", "by": "title; drop table prs"}),
               ("count", {"table": "prs", "sum": "additions) from prs; --"})]
        for name, args in bad:
            err, text = await call(s, name, args)
            assert err or text == "No item matches.", (name, args, text[:200])
            assert "Traceback" not in text and "duckdb" not in text.lower() and "/home/" not in text, text[:300]
            # the caller reads why the call failed, and not only that it failed
            assert text == "No item matches." or len(text) > len(f"Error executing tool {name}: "), (name, args, text)
        err, text = await call(s, "search", {"text": "cache", "limit": 100000})
        hits = [x for x in text.splitlines() if not x.startswith(("    ", "#", "["))]
        assert not err and 20 <= len(hits) <= 50 and len(text) <= ps.MAX_CHARS, (len(hits), len(text))
        assert text.splitlines()[-1] == f"[more: call again with offset={len(hits)}]", text.splitlines()[-1]
        err, text = await call(s, "count", {"table": "items", "group_by": "project"})
        assert not err and "vLLM" in text
        print(f"hostile and wrong input: {len(bad)} calls answered with a plain error, and the items are still there")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(port):
    for _ in range(100):
        try:
            return socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
        except OSError:
            time.sleep(0.1)
    raise AssertionError("the server did not start")


def test_new_copy():
    def tiny(path):
        con = duckdb.connect(str(path))
        con.execute("create table coverage as select 'P' as project")
        con.close()

    with tempfile.TemporaryDirectory() as d:
        copy, port = Path(d) / "feeds.duckdb", free_port()
        tiny(copy)
        env = dict(os.environ, FEEDS_PUBLIC_PORT=str(port), FEEDS_PUBLIC_RELOAD_SECONDS="0.5")
        proc = subprocess.Popen([sys.executable, str(HERE / "public_server.py"), str(copy)], env=env)
        try:
            wait_for(port)
            time.sleep(2)
            assert proc.poll() is None, "the server stopped with no new copy"
            stalled = socket.create_connection(("127.0.0.1", port))  # a call whose body never arrives
            stalled.sendall(f"POST {ps.PATH} HTTP/1.1\r\nHost: snesl.dk\r\nContent-Type: application/json\r\n"
                            "Content-Length: 500\r\n\r\n{".encode())
            tiny(Path(d) / "next.duckdb")
            os.replace(Path(d) / "next.duckdb", copy)
            assert proc.wait(ps.STOP_SECONDS + 15) in (0, -15), proc.returncode
            stalled.close()
        finally:
            proc.kill()
    print("new copy: the server stops when the copy on disk is replaced, also with a call that never ends")


def post(url, host):
    req = urllib.request.Request(url, data=b"{}", method="POST", headers={"Host": host, "Content-Type": "application/json",
                                                                         "Accept": "application/json, text/event-stream"})
    try:
        return urllib.request.urlopen(req, timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    test_locked_database()
    test_rate_limit()
    test_new_copy()
    port = free_port()
    env = dict(os.environ, FEEDS_PUBLIC_PORT=str(port), FEEDS_PUBLIC_RATE="600")
    proc = subprocess.Popen([sys.executable, str(HERE / "public_server.py"), str(DB)], env=env)
    try:
        wait_for(port)
        url = f"http://127.0.0.1:{port}{ps.PATH}"
        asyncio.run(tools_over_http(url))
        assert post(url, "evil.example") in (400, 403, 421), post(url, "evil.example")
        assert post(url, "snesl.dk") not in (403, 421)
        assert post(f"http://127.0.0.1:{port}/other", "snesl.dk") == 404
        page = urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "text/html"}), timeout=5)
        assert page.status == 200 and b"MCP server" in page.read()
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "text/event-stream"}), timeout=5)
            raise AssertionError("a stream was opened")
        except urllib.error.HTTPError as e:
            assert e.code == 405, e.code
        print("browser: a plain page says what the address is, and no stream is held open")
        print("host check: a call with another host name is refused, and only the one path answers")
    finally:
        proc.terminate()
        proc.wait(10)
    print("ok")


if __name__ == "__main__":
    main()
