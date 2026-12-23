#!/usr/bin/env python3
"""Run the agents of the feeds chain. Each agent is one `claude -p` run with a prompt from feeds/prompts.

Usage: python run_agent.py grader PROJECT PAGES     PAGES as "1 to 7", grades those pages
       python run_agent.py digest PROJECT           writes the digest from the kept and unsure lines
       python run_agent.py checker PROJECT          checks the digest against its sources and the timeline
       python run_agent.py chain PROJECT...         per project: grade what has no grade yet, then the digest
       python run_agent.py chain --all              the same for every project of the store
       python run_agent.py status                   per project: the period, its lines by grade, and its digests

The agents work on the quarter so far: the days from the end of the last final digest of the project to the
last collected day. A digest is final when it ends on or before EDITION. The digest of the quarter so far takes
the place of the one that an earlier run wrote for the same quarter.

The exit code of chain is 1 when a project did not get the digest of its period.

An agent has no shell and reads no files. Its only tools are those of agent_server.py, which is bound to the
project and the period. Each run leaves its answer and its usage in feeds/store/_runs/PROJECT/.
"""
import fcntl
import json
import os
import re
import subprocess
import sys
import threading
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools  # noqa: E402

ROOT = tools.ROOT
PROMPTS = ROOT / "feeds" / "prompts"
SERVER = Path(__file__).resolve().parent / "agent_server.py"
SERVER_ENV = ("PATH", "HOME", "LD_LIBRARY_PATH", "PYTHONDONTWRITEBYTECODE", "FEEDS_GH_TOKEN_FILE")  # what the server gets
MODEL = "opus"
EDITION = "2026-12-16"  # the last day of the newest edition of the report. Set it after the last chain run of a quarter.
PAGES_PER_GRADER = 10
DIGEST_MAX_LINES = 8000  # more kept and unsure lines than one digest agent should read (the context window is 1,000,000 tokens)
SLOTS = threading.BoundedSemaphore(5)  # agents that run at the same time
LOCK = threading.Lock()
READ = threading.RLock()  # tools has one database connection, and one thread at a time may use it


def say(*parts):
    with LOCK:
        print(datetime.now(timezone.utc).strftime("%H:%M:%S"), *parts, flush=True)


def hold_store():
    """Keep the daily update out while agents work. A new store run would move the lines of the timeline."""
    lock = open(tools.STORE / ".update.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("The store is in use by an update or by other agents.")
    return lock


def db(fresh=False):
    """The database connection of tools, which takes seconds to open. fresh: open it again, to see what agents stored."""
    if fresh or not tools.CON:
        tools.CON = tools.connect()
    return tools.CON


def facts(project):
    """The period that the agents of a project work on, and the day of its newest store run."""
    with READ:
        first, last = db().execute(
            'select cast(min(start) as varchar), cast(max(least("end", cast(observed_at as date))) as varchar) '
            "from streams where project = $1", [project]).fetchone()
    final = [p["last_day"] for p in tools._periods(project) if p["last_day"] <= EDITION]
    run_id = sorted(d.name for d in (tools.STORE / project).iterdir() if d.is_dir())[-1]
    # last: a digest does not cover days after the collection
    return {"start": final[-1] if final else first, "last": last, "collected": run_id[:10]}


def lines_of(project, verdicts=""):
    """The lines of the period of a project, in pages."""
    f = facts(project)
    with READ:
        return tools._view(project, f["start"], f["last"], verdicts)[1]


def prompt_for(role, project, f, pages=""):
    conf = tomllib.loads((ROOT / "feeds" / "projects.toml").read_text())[project]
    text = (PROMPTS / f"{role}.md").read_text()
    focus = re.sub(r"(?m)^# ", "## ", (PROMPTS / "focus.md").read_text() + "\n" + (PROMPTS / "site-projects.md").read_text())
    for key, value in {"project": project, "about": conf["about"], "pages": pages, **f, "focus": focus.strip()}.items():
        text = text.replace(f"<{key}>", value)
    return text


def server_for(role, project, f):
    """The MCP configuration of one agent: a server of its own, bound to the project and the period."""
    return json.dumps({"mcpServers": {"feeds": {
        "command": sys.executable,
        "args": [str(SERVER), role, project, f["start"], f["last"], f"{MODEL}-{role}"],
        "env": {k: os.environ[k] for k in SERVER_ENV if k in os.environ}}}})


def run(role, project, pages=""):
    """One agent. Returns True when it ended without an error."""
    tag = f"{role} {project}" + (f" pages {pages}" if pages else "")
    out = tools.STORE / "_runs" / project
    out.mkdir(parents=True, exist_ok=True)
    name = f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H%M%SZ')}-{role}" + (f"-{pages.replace(' ', '')}" if pages else "")
    with SLOTS:
        say("start", tag)
        t0, f = time.time(), facts(project)
        try:  # in the directory of the run records, where no instruction file of a repository applies
            p = subprocess.run(["claude", "-p", prompt_for(role, project, f, pages), "--model", MODEL,
                                "--output-format", "json", "--restricted", "--tools", "", "--strict-mcp-config",
                                "--mcp-config", server_for(role, project, f), "--allowedTools", "mcp__feeds"],
                               cwd=out, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=3600)
            raw = p.stdout
        except subprocess.TimeoutExpired:
            say("TIMEOUT", tag)
            return False
    (out / f"{name}.json").write_text(raw)
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        say("FAILED", tag, "no JSON answer:", (raw or p.stderr)[:200].replace("\n", " "))
        return False
    (out / f"{name}.md").write_text(str(d.get("result") or ""))
    u = d.get("usage") or {}
    say("FAILED" if d.get("is_error") else "done", tag, f"{time.time() - t0:.0f} s, {d.get('num_turns')} turns,",
        f"output {u.get('output_tokens', 0)}, cache write {u.get('cache_creation_input_tokens', 0)},",
        f"cache read {u.get('cache_read_input_tokens', 0)}, cost ${d.get('total_cost_usd') or 0:.2f},",
        f"denied {len(d.get('permission_denials') or [])}")
    return not d.get("is_error")


def ungraded_pages(project):
    """Pages of the timeline of the period that hold a line with no grade."""
    lines = lines_of(project)
    with READ:
        graded = {r[0] for r in db(fresh=True).execute("select item from grades where project = $1", [project]).fetchall()}
    return sorted({x["page"] for x in lines if x["item"] not in graded}), len(lines)


def groups(pages):
    """Runs of pages that follow each other, cut to PAGES_PER_GRADER."""
    out = []
    for n in pages:
        if out and out[-1][-1] == n - 1 and len(out[-1]) < PAGES_PER_GRADER:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def grade_all(project):
    for attempt in (1, 2):  # a second try for pages that a failed grader left
        pages, total = ungraded_pages(project)
        if not pages:
            return True
        say(f"{project}: {total} lines, {len(pages)} pages to grade, {len(groups(pages))} graders (try {attempt})")
        threads = [threading.Thread(target=run, args=("grader", project, f"{g[0]} to {g[-1]}")) for g in groups(pages)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    pages, _ = ungraded_pages(project)
    if pages:
        say(f"{project}: pages still without grades: {pages}")
    return not pages


def digest(project):
    """The digest agent. Not started when the store would refuse the commit of its period.
    Returns True when the agent committed the digest of the period."""
    f = facts(project)
    fault = tools.digest_period_fault(project, f["start"], f["last"])
    if fault:
        say(f"{project}: no digest started, {fault}")
        return False
    (tools.STORE / "_digest" / project / "draft.jsonl").unlink(missing_ok=True)
    since = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run("digest", project)
    p = tools._periods(project)
    done = bool(p) and p[-1]["committed"] >= since and (p[-1]["first_day"], p[-1]["last_day"]) == (f["start"], f["last"])
    if not done:
        say(f"{project}: the digest agent ended without a commit")
    return done


def chain(project):
    """Grade what has no grade, then write the digest. Returns True when the project has what it needs."""
    if not grade_all(project):
        say(f"{project}: no digest, because the grading is not complete")
        return False
    with READ:
        db(fresh=True)
        kept = len(lines_of(project, "keep,unsure"))
    if not kept:
        say(f"{project}: no digest started, because no line of the period is kept or unsure")
        return True
    if kept > DIGEST_MAX_LINES:
        say(f"{project}: no digest started. {kept} kept and unsure lines are more than {DIGEST_MAX_LINES}.")
        return False
    return digest(project)


def chains(names):
    """The chain of several projects at the same time. Returns the projects that did not get what they need."""
    done = {}
    workers = [threading.Thread(target=lambda p=p: done.update({p: chain(p)})) for p in names]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    return [p for p in names if not done.get(p)]  # a chain that broke left no result


def status():
    """Per project: the period, its lines by grade, and the digests in the store."""
    con = db()
    for project in tools.projects():
        f, lines = facts(project), lines_of(project)
        got = dict(con.execute("select item, verdict from grades where project = $1", [project]).fetchall())
        g = {v: sum(got.get(x["item"]) == v for x in lines) for v in ("keep", "unsure", "toss", None)}
        n = con.execute("select count(*), max(committed) from digest where project = $1", [project]).fetchone()
        c = tools._periods(project)
        print(f"{project:10} {f['start']} to {f['last']}  lines {len(lines):6}  no grade {g[None]:5}  keep {g['keep']:5}  "
              f"unsure {g['unsure']:4}  toss {g['toss']:6}  entries {n[0]:3}  "
              + (f"digests {', '.join(p['first_day'] + ' to ' + p['last_day'] for p in c)}  committed {n[1]:%Y-%m-%d %H:%M}" if c else ""))


if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    held = hold_store() if cmd in ("grader", "digest", "checker", "chain") else None
    if cmd == "grader" and len(args) == 2:
        sys.exit(0 if run("grader", args[0], args[1]) else 1)
    elif cmd == "digest" and len(args) == 1:
        sys.exit(0 if digest(args[0]) else 1)
    elif cmd == "checker" and len(args) == 1:
        sys.exit(0 if run("checker", args[0]) else 1)
    elif cmd == "chain" and args:
        names = tools.projects() if args == ["--all"] else args
        unknown = [p for p in names if p not in tools.projects()]
        if unknown:
            sys.exit(f"Not in the store: {', '.join(unknown)}")
        failed = chains(names)
        db(fresh=True)
        status()
        if failed:
            sys.exit(f"FAULT: no digest of the period for {', '.join(failed)}")
    elif cmd == "status":
        status()
    else:
        print(__doc__)
