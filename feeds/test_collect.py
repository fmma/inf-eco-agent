#!/usr/bin/env python3
"""Test of the collector without the network: which pull requests and issues a run stores."""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402


def pr(number, created, closed=None):
    return {"number": number, "title": f"pr {number}", "body": "text", "url": f"https://github.com/o/r/pull/{number}",
            "state": "CLOSED" if closed else "OPEN", "createdAt": created, "updatedAt": "2026-12-21T12:00:00Z",
            "closedAt": closed, "mergedAt": None, "isDraft": False, "author": {"login": "a"}, "authorAssociation": "NONE",
            "mergedBy": None, "additions": 1, "deletions": 1, "changedFiles": 1, "baseRefName": "main", "mergeCommit": None,
            "labels": {"nodes": []}, "comments": {"totalCount": 7}, "reviews": {"totalCount": 0},
            "reactions": {"totalCount": 0}, "closingIssuesReferences": {"nodes": []}}


def issue(number, created, closed=None):
    return {"number": number, "title": f"issue {number}", "body": "text", "url": f"https://github.com/o/r/issues/{number}",
            "state": "CLOSED" if closed else "OPEN", "stateReason": None, "createdAt": created,
            "updatedAt": "2026-12-21T12:00:00Z", "closedAt": closed, "author": {"login": "a"}, "authorAssociation": "NONE",
            "labels": {"nodes": []}, "comments": {"totalCount": 7}, "reactions": {"totalCount": 0}, "isPinned": False,
            "issueType": None, "parent": None, "subIssuesSummary": {"total": 0, "completed": 0},
            "timelineItems": {"totalCount": 0, "nodes": []}}


NEW, OLDER, BEFORE = "2026-12-21T10:00:00Z", "2026-10-03T10:00:00Z", "2026-08-01T10:00:00Z"


def test_short_window():
    with tempfile.TemporaryDirectory() as d:
        collect.STORE = Path(d)
        collect.search_count = lambda q: 0
        earlier = Path(d) / "P" / "2026-12-16T000000Z"
        earlier.mkdir(parents=True)
        (earlier / "streams.jsonl").write_text(json.dumps({"project": "P", "stream": "commits", "start": "2026-09-26",
                                                           "end": "2026-12-16"}) + "\n")
        for make, step, kind in ((pr, "pulls", "pr"), (issue, "issues", "issue")):
            # 1 is new, 2 is older and changed, 3 is from before the store, 4 is from before the store and closed now
            collect.walk_updated = lambda q, path, since: [make(1, NEW), make(2, OLDER), make(3, BEFORE), make(4, BEFORE, NEW)]
            run = collect.Run("P", {"repo": "o/r"}, "2026-12-20", "2026-12-22")
            getattr(run, step)()
            assert {r["item"] for r in run.rows["items"]} == {f"{kind}/1", f"{kind}/2", f"{kind}/4"}, run.rows["items"]
            assert {r["item"]: r["comments"] for r in run.rows["snapshots"]}[f"{kind}/2"] == 7
            counts = {r["stream"]: r["stored"] for r in run.rows["streams"]}
            name = "pull_requests" if kind == "pr" else "issues"
            assert counts[name] == 2 and counts[name + " changed"] == 1, counts
            # the first run of a project has no earlier period, so it stores its window and nothing else
            run = collect.Run("Q", {"repo": "o/q"}, "2026-12-20", "2026-12-22")
            getattr(run, step)()
            assert {r["item"] for r in run.rows["items"]} == {f"{kind}/1", f"{kind}/4"}, run.rows["items"]
            assert name + " changed" not in {r["stream"] for r in run.rows["streams"]}
    print("short window: a run stores its window, and the older items of the covered period that changed")


if __name__ == "__main__":
    test_short_window()
    print("ok")
