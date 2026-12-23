#!/usr/bin/env python3
"""Test of the digest hand-in: stage, commit, join, replace and refuse, with one digest per period. The test reads the items of the store
through links and writes its digest to a temporary directory, so the real store is not changed.

Usage: python test_digest.py [PROJECT]     (default 3FS)
"""
import json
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
                      "where project = $1 order by last_n", [P]).fetchall()
    return ids, cov


with tempfile.TemporaryDirectory() as tmp:
    store = Path(tmp) / "feeds" / "store"
    store.mkdir(parents=True)
    for name in tools.projects():  # the views bind only over the whole store, so link every project
        (store / name).symlink_to((tools.STORE / name).resolve())
    tools.ROOT, tools.STORE, tools.CON = Path(tmp), store, None

    rule = tools._period_rule
    q4 = {"first_day": "2026-09-26", "last_day": "2026-12-14", "last_n": 5}
    jan = {"first_day": "2026-12-14", "last_day": "2027-01-15", "last_n": 9}
    assert rule([], "2026-10-01", "2026-10-31") == (0, None)
    assert rule([q4], "2026-09-26", "2026-12-14") == (0, None), "the same period again replaces the digest"
    assert rule([q4], "2026-09-01", "2026-12-16") == (0, None)
    assert rule([q4], "2026-12-14", "2027-01-15") == (1, None), "a period that begins on the last day joins"
    assert rule([q4], "2026-12-15", "2027-01-15") == (1, None)
    assert rule([q4, jan], "2026-12-14", "2027-02-15") == (1, None), "the quarter so far replaces last month's digest"
    assert rule([q4, jan], "2027-01-15", "2027-02-15") == (2, None)
    assert rule([q4, jan], "2026-09-26", "2027-02-15") == (0, None)
    for periods, first, last in (([q4], "2026-11-01", "2027-01-15"), ([q4], "2026-09-01", "2026-10-15"),
                                 ([q4], "2026-10-05", "2026-10-20"), ([q4], "2026-12-16", "2027-01-15"),
                                 ([q4], "2026-08-01", "2026-08-31"), ([q4], "2027-01-15", "2026-12-14"),
                                 ([q4], "October", "2027-01-15"), ([q4, jan], "2026-12-14", "2027-01-10"),
                                 ([q4, jan], "2026-12-20", "2027-02-15"), ([q4, jan], "2026-09-26", "2026-12-14")):
        assert rule(periods, first, last)[1], (first, last)

    a, b, c, d = tools.connect().execute(
        "select item, cast(coalesce(date, created) as varchar) from items where project = $1 and kind in ('pr', 'issue') "
        "order by item limit 4", [P]).fetchall()

    assert stored() == ([], [])
    assert tools.digest_commit(P, "2026-10-01", "2026-10-31").startswith("Refused: nothing is staged")
    assert tools.digest_add(P, '{"news": []}').startswith("Refused")
    assert tools.digest_add(P, entries((a[0], "1999-01-01"))).startswith("Refused")
    assert tools.digest_add(P, entries(a, b)).startswith("Staged 2 entries")
    assert stored() == ([], []), "staged entries are not in the digest"
    assert tools.digest_commit(P, "2026-10-01", "2026-10-31", "test").startswith("Committed 2 entries")
    october = ("2026-10-01", "2026-10-31", 2)
    assert stored() == ([f"{P}-1", f"{P}-2"], [october])

    assert tools.digest_add(P, entries(c)).startswith("Staged 1 entries")
    assert tools.digest_commit(P, "2026-10-15", "2026-11-15").startswith("Refused: the period")
    assert tools.digest_commit(P, "2026-11-05", "2026-11-30").startswith("Refused: the period")
    assert stored() == ([f"{P}-1", f"{P}-2"], [october]), "a refused commit changes nothing"
    assert "Test entry" in tools.digest_draft(P), "a refused commit keeps the staged entries"

    out = tools.digest_commit(P, "2026-11-01", "2026-11-30")
    assert "2 older entries stay" in out and "replace" not in out, out
    assert stored() == ([f"{P}-1", f"{P}-2", f"{P}-3"], [october, ("2026-11-01", "2026-11-30", 3)])

    tools.digest_add(P, entries(d))
    out = tools.digest_commit(P, "2026-11-01", "2026-12-15")
    assert "They replace 1 older entries. 2 older entries stay" in out, out
    assert stored() == ([f"{P}-1", f"{P}-2", f"{P}-4"], [october, ("2026-11-01", "2026-12-15", 4)]), \
        "a longer period from the same first day replaces that digest only"

    tools.digest_add(P, entries(c))
    out = tools.digest_commit(P, "2026-09-26", "2026-12-16")
    assert "They replace 3 older entries" in out and "stay" not in out, out
    assert stored() == ([f"{P}-5"], [("2026-09-26", "2026-12-16", 5)]), "an id is not used again"

    text = tools.digest(P, "headlines")
    assert f"({P}-5)" in text and f"({P}-1)" not in text and "covered period 2026-09-26 to 2026-12-16" in text, text
    assert tools.digest(P, f"{P}-5") == tools.digest(P, "5") == tools.digest(P), "one entry, by id or by number"
    assert tools.digest(P, "1-3") == f"No entry 1-3 for {P}."
    assert tools.connect().execute("select item from digest_sources where id = $1", [f"{P}-5"]).fetchall() == [(c[0],)]
    assert not list((store / "_digest" / P).glob("*.tmp")) and not (store / "_digest" / P / "draft.jsonl").exists()

    # a period with no news
    quarter = ("2026-09-26", "2026-12-16", 5)
    assert tools.digest_commit(P, "2026-12-16", "2027-01-15", "test", no_news=True).startswith("Committed a digest with no entries")
    assert stored() == ([f"{P}-5"], [quarter, ("2026-12-16", "2027-01-15", 5)])
    tools.digest_add(P, entries(d))
    assert tools.digest_commit(P, "2026-12-16", "2027-02-15", "test", no_news=True).startswith("Refused: 1 entries are staged")
    out = tools.digest_commit(P, "2026-12-16", "2027-02-15", "test")
    assert "1 older entries stay" in out and "replace" not in out, out
    assert stored() == ([f"{P}-5", f"{P}-6"], [quarter, ("2026-12-16", "2027-02-15", 6)]), "news takes the place of no news"
    out = tools.digest_commit(P, "2026-12-16", "2027-03-15", "test", no_news=True)
    assert out.startswith("Refused: a digest with no entries would take the place of 1 entries"), out
    assert stored() == ([f"{P}-5", f"{P}-6"], [quarter, ("2026-12-16", "2027-02-15", 6)])

print("ok")
