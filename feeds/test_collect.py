#!/usr/bin/env python3
"""Test of the collector without the network: which pull requests and issues a run stores."""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402
import common  # noqa: E402
import text  # noqa: E402
import update  # noqa: E402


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


def test_update_window():
    with tempfile.TemporaryDirectory() as d:
        update.STORE = Path(d)
        for run, end, seen in (("a", "2026-12-16", "2026-12-14T09:00:00Z"), ("b", "2026-12-16", "2026-12-16T08:00:00Z"),
                               ("c", "2026-12-31", "2026-12-18T08:00:00Z")):
            (Path(d) / "P" / run).mkdir(parents=True)
            (Path(d) / "P" / run / "streams.jsonl").write_text(json.dumps({"end": end, "observed_at": seen}) + "\n")
            last = update.window("P", "2026-12-22")
        # the last run was made on the 18th with a window to the 31st, so the 18th is read again
        assert last == ("2026-12-18", "2026-12-22"), last
        assert update.window("Q", "2026-12-22") is None
    print("update window: from the last day that a run saw, to today")


def test_github_address():
    hit = text.GITHUB_ITEM.match
    assert hit("https://github.com/vllm-project/vllm/pull/74523").groups() == ("vllm-project", "vllm", "pull", "74523")
    assert hit("https://github.com/ggml-org/llama.cpp/issues/12#issuecomment-5").groups()[1:] == ("llama.cpp", "issues", "12")
    for url in ('https://github.com/a"){viewer{login}}#/b/issues/1', "https://github.com/a/b/issues/1x",
                "https://github.com/a/b/issues/@token", "https://github.com.example.org/a/b/issues/1",
                "http://github.com/a/b/issues/1", "https://github.com/a/b/c/issues/1"):
        assert not hit(url), url
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "token").write_text("abc\n")
        os.environ["FEEDS_GH_TOKEN_FILE"] = str(Path(d) / "token")
        assert common.gh_env()["GH_TOKEN"] == "abc"
        del os.environ["FEEDS_GH_TOKEN_FILE"]
        assert common.gh_env().get("GH_TOKEN") == os.environ.get("GH_TOKEN")
    print("github address: only an issue or a pull request, and the token comes from the named file")


if __name__ == "__main__":
    test_short_window()
    test_update_window()
    test_github_address()
    print("ok")
