#!/usr/bin/env python3
"""Test of the timeline of a period and of the grade hand-in. The test reads the items of the store through links
and writes its grades to a temporary directory, so the real store is not changed.

Usage: python test_timeline.py [PROJECT]     (default LMCache)
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools  # noqa: E402

P = sys.argv[1] if len(sys.argv) > 1 else "LMCache"

with tempfile.TemporaryDirectory() as tmp:
    store = Path(tmp) / "feeds" / "store"
    store.mkdir(parents=True)
    for name in tools.projects():  # the views bind only over the whole store, so link every project
        (store / name).symlink_to((tools.STORE / name).resolve())
    tools.ROOT, tools.STORE, tools.CON = Path(tmp), store, None

    run_id, full = tools._lines(P)
    assert [x["n"] for x in full] == list(range(1, len(full) + 1)) and len(full) > 2 * tools.PAGE_LINES
    assert [x["day"] for x in full] == sorted(x["day"] for x in full), "the lines are in date order"
    assert tools._lines(P)[1] is full, "the lines are read once per process"
    number = {x["item"]: x["n"] for x in full}

    _, pages, _ = tools._view(P)
    assert [x["n"] for x in pages] == [x["n"] for x in full] and pages[0]["page"] == 1
    for k in range(1, pages[-1]["page"] + 1):
        here = [x for x in pages if x["page"] == k]
        assert 0 < len(here) <= tools.PAGE_LINES and sum(len(x["text"]) + 10 for x in here) <= tools.PAGE_CHARS + 210

    first, last = full[len(full) * 3 // 5]["day"], full[-1]["day"]
    _, period, _ = tools._view(P, first, last)
    assert period and all(first <= x["day"] <= last or x["pinned"] for x in period) and period[0]["page"] == 1
    assert len(period) == sum(first <= x["day"] <= last or x["pinned"] for x in full) < len(full)
    early = [x["n"] for x in full if x["pinned"] and x["day"] < first]
    assert early and set(early) <= {x["n"] for x in period}, "a pinned issue stays, whatever its day"
    outside = next(x["n"] for x in full if x["day"] < first and not x["pinned"])
    assert all(number[x["item"]] == x["n"] for x in period), "a line keeps its number in a period"
    assert not tools._view(P, "2000-01-01", "2000-12-31")[1]

    text = tools.timeline(P, 1, "", first, last)
    one = [x for x in period if x["page"] == 1]
    assert text.startswith(f"{P} timeline of {first} to {last}, page 1 of {period[-1]['page']}, "
                           f"lines {one[0]['n']} to {one[-1]['n']}, {len(period)} lines in all"), text[:200]
    assert f"\n{one[0]['n']} {one[0]['text']}" in text and f"\n== {first}\n" in text
    assert tools.timeline(P, 999, "", first, last) == f"{P} has {period[-1]['page']} page(s). There is no page 999."
    assert tools.timeline(P, 1, "good") == "Verdicts are keep, unsure and toss."

    grades = store / "_grades" / P / "grades.jsonl"
    a, b, c = one[0]["n"], one[1]["n"], one[2]["n"]
    out = tools.grade(P, 1, f"{a}", f"{b}", "test", first, last)
    assert out.startswith(f"Stored page 1 of {period[-1]['page']}: {len(one)} items, toss 1, keep 1, unsure {len(one) - 2}"), out
    rows = [json.loads(x) for x in grades.read_text().splitlines()]
    assert [r["item"] for r in rows] == [x["item"] for x in one], "the page of the period is graded, not page 1 of all lines"
    assert {r["item"]: r["verdict"] for r in rows}[one[0]["item"]] == "toss" and rows[0]["run"] == run_id
    assert tools.grade(P, 1, str(outside), "", "test", first, last).startswith("Refused, nothing stored. Not on page 1")
    assert tools.grade(P, 1, f"{a}", f"{a}", "test", first, last).startswith("Refused, nothing stored. In both lists")
    assert len(grades.read_text().splitlines()) == len(one), "a refused hand-in stores nothing"

    tools.CON = None
    _, kept, mark = tools._view(P, first, last, "keep,unsure")
    assert len(kept) == len(period) - 1 and a not in {x["n"] for x in kept}, "a tossed line is left out"
    assert b not in mark and mark[c] == "? ", "? marks the unsure lines"
    assert f"\n{c} ? " in tools.timeline(P, 1, "keep,unsure", first, last)
    assert not (store / "_timeline").exists(), "the timeline is not kept in files"

print("ok")
