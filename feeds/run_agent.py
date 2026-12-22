#!/usr/bin/env python3
"""Run the agents of the feeds chain. Each agent is one `claude -p` run with a prompt from feeds/prompts.

Usage: python run_agent.py grader PROJECT PAGES     PAGES as "1 to 7", grades those pages
       python run_agent.py digest PROJECT           writes the digest from the kept and unsure lines
       python run_agent.py checker PROJECT          checks the digest against its sources and the timeline
       python run_agent.py chain PROJECT...         per project: grade what has no grade yet, then the digest
       python run_agent.py status                   lines, grades and digest entries per project

An agent has no shell and reads no files. Its only tools are those of agent_server.py, which is bound to the
project and the period. Each run leaves its answer and its usage in feeds/store/_runs/PROJECT/.
"""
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
PAGES_PER_GRADER = 10
DIGEST_MAX_LINES = 8000  # more kept and unsure lines than one digest agent should read (the context window is 1,000,000 tokens)
SLOTS = threading.BoundedSemaphore(5)  # agents that run at the same time
LOCK = threading.Lock()


def say(*parts):
    with LOCK:
        print(datetime.now(timezone.utc).strftime("%H:%M:%S"), *parts, flush=True)


def facts(project):
    """Window and collection day of the latest store run of a project."""
    con = tools.connect()
    start, end = con.execute("select min(start), max(\"end\") from stream_check where project = $1", [project]).fetchone()
    run_id = sorted(d.name for d in (tools.STORE / project).iterdir() if d.is_dir())[-1]
    quarter = f"Q{(int(str(end)[5:7]) - 1) // 3 + 1} {str(end)[:4]}"
    # last: a digest does not cover days after the collection
    return {"start": str(start), "end": str(end), "collected": run_id[:10], "quarter": quarter,
            "last": min(str(end), run_id[:10])}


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
    """Pages of the full timeline that hold a line with no grade."""
    _, lines, _ = tools._view(project)
    con = tools.connect()
    graded = {r[0] for r in con.execute("select item from grades where project = $1", [project]).fetchall()}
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
        tools.CON = None
    pages, _ = ungraded_pages(project)
    if pages:
        say(f"{project}: pages still without grades: {pages}")
    return not pages


def digest(project):
    """The digest agent. Not started when the store would refuse the commit of its period."""
    f = facts(project)
    fault = tools.digest_period_fault(project, f["start"], f["last"])
    if fault:
        say(f"{project}: no digest started, {fault}")
        return False
    (tools.STORE / "_digest" / project / "draft.jsonl").unlink(missing_ok=True)
    return run("digest", project)


def chain(project):
    if not grade_all(project):
        say(f"{project}: no digest, because the grading is not complete")
        return
    con = tools.connect()
    kept = con.execute("select count(*) from grades where project = $1 and verdict <> 'toss'", [project]).fetchone()[0]
    if kept > DIGEST_MAX_LINES:
        say(f"{project}: no digest started. {kept} kept and unsure lines are more than {DIGEST_MAX_LINES}.")
        return
    digest(project)


def status():
    con = tools.connect()
    for project in tools.projects():
        _, lines = tools._lines(project)
        g = dict(con.execute("select verdict, count(*) from grades where project = $1 group by 1", [project]).fetchall())
        n = con.execute("select count(*), max(committed), max(digester) from digest where project = $1", [project]).fetchone()
        c = tools._periods(project)
        print(f"{project:10} lines {len(lines):6}  keep {g.get('keep', 0):5}  unsure {g.get('unsure', 0):4}  toss {g.get('toss', 0):6}"
              f"  entries {n[0]:3}  " + (f"{c[0]['first_day']} to {c[-1]['last_day']} in {len(c)} digest(s)  "
                                         f"committed {n[1]:%Y-%m-%d %H:%M}  {n[2] or ''}" if c else ""))


if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if cmd == "grader" and len(args) == 2:
        sys.exit(0 if run("grader", args[0], args[1]) else 1)
    elif cmd == "digest" and len(args) == 1:
        sys.exit(0 if digest(args[0]) else 1)
    elif cmd == "checker" and len(args) == 1:
        sys.exit(0 if run("checker", args[0]) else 1)
    elif cmd == "chain" and args:
        workers = [threading.Thread(target=chain, args=(p,)) for p in args]
        for w in workers:
            w.start()
        for w in workers:
            w.join()
        tools.CON = None
        status()
    elif cmd == "status":
        status()
    else:
        print(__doc__)
