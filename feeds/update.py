#!/usr/bin/env python3
"""Feeds store, the daily update: collect what is new for every project, then build the public copy.

Usage: python update.py [--no-build] [PROJECT...]      (default: every project of feeds/projects.toml)

Each project is collected from the last day that its runs cover to today (UTC). That day was seen only in part,
so it is read again. A project that fails does not stop the others. The copy is built when a run was written.
The exit code is 1 when a project or a stream failed.

Settings from the environment:
  FEEDS_GH_TOKEN_FILE  a file with a GitHub token. Only the collector gets the token.
  FEEDS_PUBLIC_OUT     where the public copy goes (default feeds/public/feeds.duckdb)
"""
import fcntl
import json
import os
import subprocess
import sys
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORE = HERE / "store"


def window(project, today):
    """The days to collect: from the last day that the runs of the project cover, to today. None with no run."""
    last = ""
    for f in (STORE / project).glob("*/streams.jsonl"):
        with f.open() as fh:
            line = fh.readline()
        if line.strip():
            row = json.loads(line)
            last = max(last, min(row["end"], row["observed_at"][:10]))  # a run can end before its window does
    return (last, today) if last else None


def runs(project):
    return {p.name for p in (STORE / project).glob("*") if p.is_dir()}


def collector_env():
    env = dict(os.environ)
    token_file = os.environ.get("FEEDS_GH_TOKEN_FILE")
    if token_file:
        env["GH_TOKEN"] = Path(token_file).expanduser().read_text().strip()
    return env


def collect(project, days, env):
    """Run the collector for one project. Returns its faults, and whether it wrote a run."""
    before = runs(project)
    done = subprocess.run([sys.executable, str(HERE / "collect.py"), *days, project, "--fetch"], env=env)
    new = sorted(runs(project) - before)
    if done.returncode or not new:
        return [f"the collector stopped with exit code {done.returncode}"], bool(new)
    rows = [json.loads(line) for line in (STORE / project / new[-1] / "streams.jsonl").open()]
    return [f"{r['stream']}: {r['note']}" for r in rows if str(r.get("note") or "").startswith("FAILED")], True


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    known = list(tomllib.loads((HERE / "projects.toml").read_text()))
    unknown = [n for n in names if n not in known]
    if unknown:
        sys.exit(f"Not in projects.toml: {', '.join(unknown)}")
    lock = open(STORE / ".update.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Another update is running.")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    env, faults, written = collector_env(), {}, 0
    for project in names or known:
        days = window(project, today)
        if not days:
            faults[project] = ["no earlier run. Collect its first window by hand: python collect.py START END PROJECT"]
            continue
        t0 = time.time()
        print(f"{project}: {days[0]} to {days[1]}", flush=True)
        got, wrote = collect(project, days, env)
        written += wrote
        if got:
            faults[project] = got
        print(f"{project}: {time.time() - t0:.0f} s" + (f", {len(got)} faults" if got else ""), flush=True)
    quota = subprocess.run(["gh", "api", "rate_limit", "--jq",
                            '.resources | "GitHub quota left: graphql \\(.graphql.remaining), core \\(.core.remaining), search \\(.search.remaining)"'],
                           env=env, capture_output=True, text=True)
    print(quota.stdout.strip() or "GitHub quota: not read", flush=True)
    if written and "--no-build" not in sys.argv:
        out = os.environ.get("FEEDS_PUBLIC_OUT") or str(HERE / "public" / "feeds.duckdb")
        if subprocess.run([sys.executable, str(HERE / "build_public.py"), out]).returncode:
            faults["public copy"] = ["the build failed"]
    for project, got in faults.items():
        for fault in got:
            print(f"FAULT {project}: {fault}", flush=True)
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
