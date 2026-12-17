#!/usr/bin/env python3
"""Test of the digest hand-in: stage, commit, join, replace and refuse. The test reads the items of the store
through links and writes its digest to a temporary directory, so the real store is not changed.

Usage: python test_digest.py [PROJECT]     (default 3FS)
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools  # noqa: E402

P = sys.argv[1] if len(sys.argv) > 1 else "3FS"


def entries(*pairs):
    return json.dumps({"entries": [{"date": day, "headline": f"Test entry on {item}", "state": "Open", "what": "A test.",
                                    "sources": [item]} for item, day in pairs]})


def stored():
    tools.CON = None
    con = tools.connect()
    ids = [r[0] for r in con.execute("select id from digest where project = $1 order by n", [P]).fetchall()]
    cov = con.execute("select cast(first_day as varchar), cast(last_day as varchar), last_n from digest_covered "
                      "where project = $1", [P]).fetchone()
    return ids, cov


with tempfile.TemporaryDirectory() as tmp:
    store = Path(tmp) / "feeds" / "store"
    store.mkdir(parents=True)
    for name in tools.projects():  # the views bind only over the whole store, so link every project
        (store / name).symlink_to((tools.STORE / name).resolve())
    shutil.copytree(tools.STORE / "_timeline" / P, store / "_timeline" / P)
    tools.ROOT, tools.STORE, tools.CON = Path(tmp), store, None

    rule = tools._period_rule
    cov = {"first_day": "2026-10-01", "last_day": "2026-10-31"}
    assert rule(None, "2026-10-01", "2026-10-31") == ("first", None)
    assert rule(cov, "2026-10-01", "2026-10-31")[0] == "replace"
    assert rule(cov, "2026-09-26", "2026-12-16")[0] == "replace"
    assert rule(cov, "2026-10-31", "2026-11-30")[0] == "join"
    assert rule(cov, "2026-11-01", "2026-11-30")[0] == "join"
    for first, last in (("2026-10-15", "2026-11-15"), ("2026-09-01", "2026-10-15"), ("2026-10-05", "2026-10-20"),
                        ("2026-11-02", "2026-11-30"), ("2026-09-01", "2026-09-30"), ("2026-11-30", "2026-11-01"),
                        ("October", "2026-11-01")):
        assert rule(cov, first, last)[1], (first, last)

    a, b, c, d = tools.connect().execute(
        "select item, cast(coalesce(date, created) as varchar) from items where project = $1 and kind in ('pr', 'issue') "
        "order by item limit 4", [P]).fetchall()

    assert stored() == ([], None)
    assert tools.digest_commit(P, "2026-10-01", "2026-10-31").startswith("Refused: nothing is staged")
    assert tools.digest_add(P, '{"news": []}').startswith("Refused")
    assert tools.digest_add(P, entries((a[0], "1999-01-01"))).startswith("Refused")
    assert tools.digest_add(P, entries(a, b)).startswith("Staged 2 entries")
    assert stored() == ([], None), "staged entries are not in the digest"
    assert tools.digest_commit(P, "2026-10-01", "2026-10-31", "test").startswith("Committed 2 entries")
    assert stored() == ([f"{P}-1", f"{P}-2"], ("2026-10-01", "2026-10-31", 2))

    assert tools.digest_add(P, entries(c)).startswith("Staged 1 entries")
    assert tools.digest_commit(P, "2026-10-15", "2026-11-15").startswith("Refused: the period")
    assert tools.digest_commit(P, "2026-11-05", "2026-11-30").startswith("Refused: the period")
    assert stored() == ([f"{P}-1", f"{P}-2"], ("2026-10-01", "2026-10-31", 2)), "a refused commit changes nothing"
    assert "Test entry" in tools.digest_draft(P), "a refused commit keeps the staged entries"

    out = tools.digest_commit(P, "2026-11-01", "2026-11-30")
    assert "2 older entries stay" in out, out
    assert stored() == ([f"{P}-1", f"{P}-2", f"{P}-3"], ("2026-10-01", "2026-11-30", 3))

    tools.digest_add(P, entries(d))
    out = tools.digest_commit(P, "2026-09-26", "2026-12-16")
    assert "They replace 3 older entries" in out, out
    assert stored() == ([f"{P}-4"], ("2026-09-26", "2026-12-16", 4)), "an id is not used again"

    text = tools.digest(P, "headlines")
    assert f"({P}-4)" in text and f"({P}-1)" not in text and "covered period 2026-09-26 to 2026-12-16" in text, text
    assert tools.digest(P, f"{P}-4") == tools.digest(P, "4") == tools.digest(P), "one entry, by id or by number"
    assert tools.digest(P, "1-3") == f"No entry 1-3 for {P}."
    assert tools.connect().execute("select item from digest_sources where id = $1", [f"{P}-4"]).fetchall() == [(d[0],)]
    assert not list((store / "_digest" / P).glob("*.tmp")) and not (store / "_digest" / P / "draft.jsonl").exists()

print("ok")
