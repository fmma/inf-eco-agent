"""The read-only tools over the feeds store. The MCP server and the command line both use these."""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STORE = ROOT / "feeds" / "store"
PAGE_LINES, PAGE_CHARS = 250, 24000  # a command's output is cut off near 30,000 characters

ABOUT = """The feeds store holds whole streams of open source projects, with facts only. Nothing is selected
or judged: every commit, pull request, issue, release, blog post, discussion, forum topic and meeting note is there.

What is collected. A run has a window (start and end day, UTC). An item is in the store when it was created,
closed, merged or published in the window. Dates are facts and are not cut to the window: `created` can be before
the window start (an old issue closed in the window), and `date` (closed, merged or published, else created) is
the day it happened. Filter on created or date as your question needs. Pinned issues are stored whatever their age.

Tables (one row per ...):
  items      item. kind: commit, pr, issue, release, post, discussion, repo, topic (forum), doc (shared document),
             meeting (one dated section of a doc). Facts that do not change: date, created, title, url, author,
             sizes (additions, deletions, files), base, merged, tag, prerelease, category, feed.
             An item id is kind/number: pr/6254, issue/6944, commit/<sha>, release/<tag>, post/<url>, repo/<name>.
             Items of an extra repository of a project carry its name first: pytorch/rfcs:pr/106.
  snapshots  item and run: state (OPEN, CLOSED, MERGED), labels, comments, reactions, reviews, role (GitHub author
             association), pinned, sub_total, sub_done, as observed at observed_at. The view `latest` has the newest.
  events     dated events: opened, merged, closed (with reason, actor and actor_type Bot or User),
             closed-unmerged (pull requests, no actor stored), reopened, labeled, unlabeled, renamed,
             body-created and body-edited (versions of the
             body of pinned issues: the lines added and removed, in document order).
  paths      file touched by a commit: status A (added), D (deleted), M (modified), path, top (first path part),
             new_top (the top-level entry did not exist before the window).
  links      source, target, kind: closes, closed-by, merge-commit, sub-issue-of, links-doc, and mentions (the text
             of the source refers to the target). A target number/N is an issue or pull request outside the window.
  owners     login named in an owner file (CODEOWNERS, MAINTAINERS) at a run.
  bodies     the text of an item (pr, issue, release, post, discussion, topic, doc, meeting), one row per version
             seen. Use the view latest_body, or the tool body. Search it with ilike or regexp_matches.
  streams    per stream and run: the stored count, and the count the source reports where it can. For pull
             requests: "pull_requests" is all created or closed in the window, "pull_requests created" those
             created in it, "pull_requests merged" those merged in it. "pull_requests changed" and "issues
             changed" are older items of the covered period that changed in the window and were stored again.

Pull request state. The view prs has state OPEN, CLOSED, MERGED or MERGED_OUTSIDE. MERGED_OUTSIDE: GitHub says closed
with no merge, but a commit of the repository carries the pull request number at the end of its subject. Some projects
land changes this way (in PyTorch a bot pushes the commit and closes the pull request). Use state like 'MERGED%' for
all that landed. The tables items (merged) and snapshots (state) keep the plain values of GitHub.

Timeline. The tool timeline(project, page) gives every item of a project as one header line, in date order.
Read it to see the whole quarter before you query.

Grades. An agent has read the header lines and given items a verdict: keep (may say something about direction),
toss (the line shows that it says nothing about direction) or unsure. The view grades has one row per graded
item. A grade is a judgment and not a fact. Join it to narrow a query, for example
join grades using (project, item) where verdict <> 'toss', and query without it when you need everything.

Digest. An agent has read the timeline and the items and written the digest of the project: one entry per piece
of news in the view digest (id, date, headline, state, what, sources), and one row per source item in digest_sources.
Each piece of news is there once. An id such as NIXL-12 stays with its entry and is not used again. The view
digest_covered has one row per digest of a project, with the days that it covers. The digest of the current quarter
is written again every month and takes the place of the one before, so its entries get new ids. The digests of
earlier quarters stay. Like a grade, an entry is a judgment and not a fact. Read the headlines first (the tool digest), then query what you need: join digest_sources to items, prs or
issues to get from an entry to the items behind it.

What the store does not hold: comments and review threads, items outside the window (the links to them are stored),
diffs and file contents, and pages that items link to. Get those with the tool fetch(url), on need only.

Views: latest, latest_body, insiders (member role on GitHub or in an owner file; misses people whose membership is
private), commit_size (files added and deleted per commit), new_tops, stream_check (the latest run per stream),
prs and issues (with latest state), bases (branches that pull requests target), task_lists (boxes ticked and open
per item), body_edits, dir_churn, top_share, org_repos. Dates are UTC. A commit links to its pull request through
items.pr or links."""

LOCKED = False  # True in the server of an agent: SQL then reads the files of the store and nothing else
READ_ONLY = re.compile(r"^\s*(select|with|describe|show|summarize|from)\b", re.I)
FORBIDDEN = re.compile(r"\b(copy|attach|detach|install|load|export|import|create|insert|update|delete|drop|alter|pragma|set|call)\b", re.I)


def connect():
    con = duckdb.connect()
    os.chdir(ROOT)  # the views read feeds/store/... relative to the repository root
    con.execute((HERE / "views.sql").read_text())
    if any((STORE / "_grades").glob("*/grades.jsonl")):
        src = "select * from read_json_auto('feeds/store/_grades/*/grades.jsonl', union_by_name = true)"
    else:  # a view over no files does not bind
        src = ("select null::varchar project, null::varchar item, null::varchar verdict, null::timestamptz graded_at, "
               "null::varchar grader, null::bigint page, null::bigint line, null::varchar run where false")
    con.execute(f"create or replace view grades_all as {src}")
    con.execute("create or replace view grades as select * exclude (rn) from (select *, row_number() over "
                "(partition by project, item order by graded_at desc) as rn from grades_all) where rn = 1")
    if any((STORE / "_digest").glob("*/entries.jsonl")):
        src = "select * from read_json_auto('feeds/store/_digest/*/entries.jsonl', union_by_name = true)"
        cov = "select * from read_json_auto('feeds/store/_digest/*/covered.json', union_by_name = true)"
    else:
        src = ("select null::varchar project, null::bigint n, null::date date, null::varchar headline, "
               "null::varchar state, null::varchar version, null::varchar what, null::varchar[] sources, "
               "null::timestamptz committed, null::varchar digester where false")
        cov = ("select null::varchar project, null::date first_day, null::date last_day, null::bigint last_n, "
               "null::timestamptz committed, null::varchar digester where false")
    con.execute(f"create or replace view digest as select project || '-' || n as id, * from ({src})")
    con.execute("create or replace view digest_sources as select project, id, unnest(sources) as item from digest")
    con.execute(f"create or replace view digest_covered as {cov}")
    if LOCKED:  # a project directory can be a link, and DuckDB follows links before it checks
        dirs = sorted({str(d.resolve()) for d in [STORE, *STORE.iterdir()] if d.is_dir()})
        con.execute("set allowed_directories = [" + ", ".join("'" + d.replace("'", "''") + "'" for d in dirs) + "]")
        con.execute("set enable_external_access = false")
        con.execute("set lock_configuration = true")
    return con


CON = None


def run(sql, limit=200):
    global CON
    if not READ_ONLY.match(sql) or ";" in sql.strip().rstrip(";") or FORBIDDEN.search(re.sub(r"'[^']*'", "''", sql)):
        return "Refused: one read-only statement only (select, with, describe, show, summarize)."
    CON = CON or connect()
    try:
        rel = CON.sql(sql.strip().rstrip(";"))
        rows = rel.limit(limit + 1).fetchall()
    except Exception as e:
        return f"Error: {e}"
    cols = rel.columns
    more = len(rows) > limit
    lines = ["\t".join(cols)] + ["\t".join("" if v is None else str(v) for v in r) for r in rows[:limit]]
    return "\n".join(lines) + (f"\n... more than {limit} rows, add a limit or narrow the query" if more else "")


def schema():
    out = [ABOUT, ""]
    for t in ("items", "snapshots", "events", "paths", "links", "owners", "streams", "bodies", "latest", "latest_body",
              "insiders", "commit_size", "new_tops", "stream_check", "prs", "issues", "bases", "task_lists",
              "body_edits", "dir_churn", "top_share", "org_repos", "grades", "digest", "digest_sources", "digest_covered"):
        cols = run(f"select column_name, column_type from (describe {t})", 100).split("\n")[1:]
        out.append(f"{t}: " + "; ".join(c.replace("\t", " ") for c in cols))
    return "\n".join(out)


def item(item_id, project="LMCache"):
    q = item_id.replace("'", "''"); p = project.replace("'", "''")
    parts = [run(f"select * from items where project='{p}' and item='{q}'"),
             run(f"select * from snapshots where project='{p}' and item='{q}' order by observed_at"),
             run(f"select * from events where project='{p}' and item='{q}' order by date"),
             run(f"select * from links where project='{p}' and (source='{q}' or target='{q}')"),
             run(f"select status, path from paths where project='{p}' and item='{q}' order by path", 100)]
    return "\n\n".join(f"== {h}\n{t}" for h, t in zip(("item", "snapshots", "events", "links", "paths"), parts))


def streams(project="LMCache"):
    p = project.replace("'", "''")
    return run(f"select stream, start, \"end\", observed_at, stored, source, status from stream_check where project='{p}' order by observed_at desc, stream")


def body(item_id, project="LMCache"):
    q = item_id.replace("'", "''"); p = project.replace("'", "''")
    global CON
    CON = CON or connect()
    rows = CON.sql(f"select observed_at, text from bodies where project='{p}' and item='{q}' order by observed_at").fetchall()
    if not rows:
        return "No body stored for this item."
    head = f"{len(rows)} version(s) stored, latest observed {rows[-1][0]}\n\n"
    return head + rows[-1][1]


def fetch(url):
    import text
    return text.fetch(url)


# --- timeline and grades ---------------------------------------------------------------------------

TIMELINE = r"""
select i.item, i.kind, cast(i.date as varchar), cast(i.created as varchar), i.title, p.state, s.state, s.reason, s.pinned,
       i.author, i.author_domain, i.additions, i.deletions, l.comments, l.reactions, i.prerelease, i.category, l.description
from items i
left join latest l using (project, item)
left join prs p using (project, item)
left join issues s using (project, item)
where i.project = $1 and i.date is not null
  and not (i.kind = 'repo' and i.date < cast($2 as date))
  and not (i.kind = 'commit' and i.pr is not null and exists (
        select 1 from items x where x.project = i.project and x.kind = 'pr'
           and x.item = regexp_extract(i.item, '^(.*:)?commit/', 1) || 'pr/' || i.pr))
order by i.date,
         case i.kind when 'release' then 0 when 'post' then 1 when 'meeting' then 2 when 'topic' then 3
                     when 'discussion' then 4 when 'repo' then 5 when 'pr' then 6 when 'issue' then 7 else 8 end,
         try_cast(regexp_extract(i.item, '(\d+)$', 1) as bigint) nulls last, i.item
"""


def _header(r):
    """One item as one line, without its line number."""
    (item, kind, day, created, title, pr_state, issue_state, reason, pinned, author, domain, add, dele, comments,
     reactions, prerelease, category, description) = r
    scope, rest = re.match(r"^((?:[^:/]+/[^:/]+:)?)%s/(.*)$" % re.escape(kind), item, re.S).groups()
    name = {"pr": rest, "issue": rest, "discussion": rest, "commit": rest[:10], "release": rest}.get(kind)
    parts = [f"{scope}{kind}/{name}" if name else f"{scope}{kind}"]
    if kind == "pr":
        parts.append(pr_state or "")
    elif kind == "issue":
        parts.append((issue_state or "") + (f"/{reason}" if reason in ("NOT_PLANNED", "DUPLICATE", "REOPENED") else ""))
        if pinned:
            parts.append("PINNED")
    elif kind == "release" and prerelease:
        parts.append("prerelease")
    who = f"@{domain}" if kind == "commit" and domain else author
    if who:
        parts.append(who)
    if kind == "pr" and add is not None:
        parts.append(f"+{add}/-{dele}")
    if comments:
        parts.append(f"c{comments}")
    if reactions:
        parts.append(f"r{reactions}")
    if category:
        parts.append(f"[{category}]")
    if created and created < day:
        parts.append(f"(opened {created[5:] if created[:4] == day[:4] else created})")
    text = " ".join((title or "").split())
    if kind == "repo" and description:
        text += ": " + " ".join(description.split())
    if len(text) > 200:
        text = text[:197] + "..."
    return " ".join(x for x in parts if x) + " | " + text


def projects():
    return sorted(d.name for d in STORE.iterdir() if d.is_dir() and not d.name.startswith("_"))


LINES = {}  # per project, for the life of the process: a number must stay the same between reading a page and grading it


def _lines(project):
    """The newest store run of a project, and every header line in date order, each with its number."""
    global CON
    if project not in projects():
        raise ValueError(f"No project {project!r}. Projects: {', '.join(projects())}")
    if project not in LINES:
        CON = CON or connect()
        run_id = sorted(d.name for d in (STORE / project).iterdir() if d.is_dir())[-1]
        start = CON.execute("select min(start) from streams where project = $1", [project]).fetchone()[0]
        LINES[project] = run_id, [{"n": n, "item": r[0], "day": r[2], "pinned": bool(r[8]), "text": _header(r)}
                                  for n, r in enumerate(CON.execute(TIMELINE, [project, str(start)]).fetchall(), 1)]
    return LINES[project]


def _view(project, first="", last="", verdicts=""):
    """The lines of a project for the days first..last and the given verdicts, cut into pages. A line keeps its
    number. Returns the store run, the lines, and the marks of the unsure lines."""
    global CON
    run_id, lines = _lines(project)
    # a pinned issue stays, whatever its day: a roadmap is older than the period that it is about
    lines = [x for x in lines if (not first or x["day"] >= str(first) or x["pinned"]) and (not last or x["day"] <= str(last))]
    mark = {}
    if verdicts:
        want = {v.strip() for v in verdicts.split(",") if v.strip()}
        if not want <= {"keep", "unsure", "toss"}:
            raise ValueError("Verdicts are keep, unsure and toss.")
        CON = CON or connect()
        got = dict(CON.execute("select item, verdict from grades where project = $1", [project]).fetchall())
        lines = [x for x in lines if got.get(x["item"], "unsure") in want]  # an item with no grade counts as unsure
        mark = {x["n"]: "? " for x in lines if got.get(x["item"], "unsure") == "unsure"} if len(want) > 1 else {}
    out, page, used, count = [], 1, 0, 0
    for x in lines:
        size = len(x["text"]) + 10
        if count and (count >= PAGE_LINES or used + size > PAGE_CHARS):
            page, used, count = page + 1, 0, 0
        used, count = used + size, count + 1
        out.append({**x, "page": page})
    return run_id, out, mark


LEGEND = ("Line: number, item, state, author (commits: mail domain), +added/-deleted, cN comments, rN reactions, "
          "(opened: the day it was opened, when earlier) | title.\n"
          "An item is on the day it was merged, closed or published, else on the day it was opened. A commit that "
          "belongs to a listed pull request is not shown. Repositories of the organization are shown when created in "
          "the window. A pinned issue is shown whatever its day.")


def timeline(project, page=1, verdicts="", first="", last=""):
    """One page of the header lines. verdicts (for example "keep,unsure") limits the lines to those grades,
    first and last to those days."""
    try:
        run_id, lines, mark = _view(project, first, last, verdicts)
    except ValueError as e:
        return str(e)
    page = int(page)
    pages = max((x["page"] for x in lines), default=0)
    here = [x for x in lines if x["page"] == page]
    if not here:
        return f"{project} has {pages} page(s). There is no page {page}."
    head = (f"{project} timeline" + (f" of {first or 'the start'} to {last or 'the end'}" if first or last else "")
            + f", page {page} of {pages}, lines {here[0]['n']} to {here[-1]['n']}, {len(lines)} lines in all"
            + (f", only {verdicts} (? marks unsure)" if verdicts else "")
            + f", store run {run_id}.\n{LEGEND}\n")
    out, day = [head], None
    for x in here:
        if x["day"] != day:
            day = x["day"]
            out.append(f"\n== {day}")
        out.append(f"{x['n']} {mark.get(x['n'], '')}{x['text']}")
    return "\n".join(out)


def line(project, n):
    try:
        _, lines = _lines(project)
    except ValueError as e:
        return str(e)
    hit = [x for x in lines if x["n"] == int(n)]
    return item(hit[0]["item"], project) if hit else f"No line {n}."


def _append(path, rows):
    """Add rows to a JSON Lines file in one write call."""
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, "".join(json.dumps(r) + "\n" for r in rows).encode())
    finally:
        os.close(fd)


def _numbers(text):
    out = set()
    for part in re.split(r"[,\s]+", (text or "").strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise ValueError(f"Not a line number or a range: {part!r}")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if b < a or b - a > PAGE_LINES:
            raise ValueError(f"Bad range: {part!r}")
        out |= set(range(a, b + 1))
    return out


def grade(project, page, toss="", keep="", grader="", first="", last=""):
    """Store a verdict for every line of one page of the timeline, of the days first..last when given: toss and keep
    as given, unsure for the rest. Nothing is stored when a number is not on the page or is in both lists."""
    try:
        run_id, lines, _ = _view(project, first, last)
        t, k = _numbers(toss), _numbers(keep)
    except ValueError as e:
        return f"Refused, nothing stored: {e}"
    page = int(page)
    here = {x["n"]: x for x in lines if x["page"] == page}
    if not here:
        return f"Refused, nothing stored: {project} has no page {page}."
    off, both = sorted((t | k) - set(here)), sorted(t & k)
    if off or both:
        return ("Refused, nothing stored."
                + (f" Not on page {page} (lines {min(here)} to {max(here)}): {off}." if off else "")
                + (f" In both lists: {both}." if both else ""))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    f = STORE / "_grades" / project / "grades.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    _append(f, [{"project": project, "item": x["item"], "graded_at": now, "grader": grader, "page": page,
                 "verdict": "toss" if n in t else "keep" if n in k else "unsure", "line": n, "run": run_id}
                for n, x in sorted(here.items())])
    pages = max(x["page"] for x in lines)
    return (f"Stored page {page} of {pages}: {len(here)} items, toss {len(t)}, keep {len(k)}, "
            f"unsure {len(here) - len(t) - len(k)} (in neither list)."
            + (f" Next: page {page + 1}." if page < pages else " That was the last page."))


# --- digest: the entries of a project -------------------------------------------------------------

STATES = ("Merged", "Open", "Proposed", "Given up")
ENTRY_KEYS = {"date", "headline", "state", "what", "sources"}


def _check_entries(project, text):
    """The faults of a JSON document {"entries": [{date, headline, state, what, sources}]}, and its checked entries."""
    global CON
    if project not in projects():
        return [f"no project {project!r}. Projects: {', '.join(projects())}"], []
    try:
        doc = json.loads(text)
        entries = doc["entries"]
        assert isinstance(entries, list) and entries
    except Exception as e:
        return [f'the input is not a JSON document of the form {{"entries": [...]}} ({e})'], []
    CON = CON or connect()
    rows = CON.execute("select item, url, kind, cast(date as varchar), cast(created as varchar), tag from items "
                       "where project = $1", [project]).fetchall()
    by_id = {r[0]: r for r in rows}
    by_url = {r[1].rstrip("/"): r[0] for r in rows if r[1]}
    tags = {r[5] for r in rows if r[2] == "release" and r[5]}
    by_line = {x["n"]: x["item"] for x in _lines(project)[1]}

    def resolve(src):
        src = str(src).strip()
        if src in by_id:
            return src
        m = re.fullmatch(r"line (\d+)", src)
        if m:
            return by_line.get(int(m.group(1)))
        if src.startswith("http"):
            return by_url.get(src.rstrip("/"))
        if src.startswith("release/") and "release/v" + src[8:] in by_id:
            return "release/v" + src[8:]
        if re.fullmatch(r"(.*:)?commit/[0-9a-f]{7,}", src):
            hits = [i for i in by_id if i.startswith(src)]
            return hits[0] if len(hits) == 1 else None
        return None

    faults, out = [], []
    for k, e in enumerate(entries, 1):
        where = f"entry {k}"
        if not isinstance(e, dict) or set(e) != ENTRY_KEYS:
            faults.append(f"{where}: needs exactly the keys {', '.join(sorted(ENTRY_KEYS))}")
            continue
        head = " ".join(str(e["headline"]).split())
        where = f"entry {k} ({head[:40]})"
        if not head or len(head) > 140:
            faults.append(f"{where}: the headline is empty or longer than 140 characters")
        state, version = str(e["state"]).strip(), None
        m = re.fullmatch(r"Released in (\S+)", state)
        if m:
            version = m.group(1)
            if not {version, "v" + version, version.lstrip("v")} & tags:
                faults.append(f"{where}: no release {version} in the store (releases: {', '.join(sorted(tags)[-8:]) or 'none'})")
        elif state not in STATES:
            faults.append(f"{where}: state must be exactly one of: Released in <version>, {', '.join(STATES)}. Got: {state[:60]!r}")
        if not str(e["what"]).strip():
            faults.append(f"{where}: what is empty")
        srcs = e["sources"] if isinstance(e["sources"], list) else []
        items = []
        for src in srcs:
            it = resolve(src)
            if it is None:
                faults.append(f"{where}: source {str(src)[:80]!r} is not an item of {project} in the store")
            elif it not in items:
                items.append(it)
        if not srcs:
            faults.append(f"{where}: needs at least one source")
        if version and not any(by_id[it][2] == "release" and by_id[it][5] in (version, "v" + version) for it in items):
            faults.append(f"{where}: the state is Released in {version}, but that release is not among the sources. "
                          f"Use this state only when the notes of the release say it, and give the release as a source")
        days = {d for it in items for d in by_id[it][3:5] if d}
        if items and str(e["date"]) not in days:
            faults.append(f"{where}: date {e['date']} is not the date of one of its sources (their dates: {', '.join(sorted(days))})")
        out.append({"date": str(e["date"]), "headline": head, "state": state, "version": version,
                    "what": " ".join(str(e["what"]).split()), "sources": items})
    return faults, out


def _draft(project):
    f = STORE / "_digest" / project / "draft.jsonl"
    return f, [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def _periods(project):
    """The committed digests of a project, oldest first: the period of each and the number of its last entry."""
    f = STORE / "_digest" / project / "covered.json"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def _replace(path, text):
    """Write a file in one step, so that a reader never sees half of it."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _period_rule(periods, first, last):
    """What a commit of the period first..last does to the committed digests of a project. Returns (stay, fault).
    The first `stay` digests stay: the last of them ends where the period begins. The period must hold the others
    whole, and they are replaced. fault is set when the commit is refused."""
    try:
        a, b = date.fromisoformat(str(first)), date.fromisoformat(str(last))
    except ValueError:
        a, b = date.max, date.min
    if a > b:
        return None, f"the period {first} to {last} is not two days as YYYY-MM-DD, in order"
    spans = [(date.fromisoformat(p["first_day"]), date.fromisoformat(p["last_day"])) for p in periods]
    stay = next((k for k, (c, d) in enumerate(spans) if a <= c and d <= b), len(spans))
    fits = all(a <= c and d <= b for c, d in spans[stay:])
    if stay and not spans[stay - 1][1] <= a <= spans[stay - 1][1] + timedelta(days=1):
        fits = False
    if fits:
        return stay, None
    return None, (f"the period {a} to {b} does not fit the digests in the store "
                  f"({', '.join(f'{c} to {d}' for c, d in spans)}). A period begins on the last day of a stored "
                  f"digest or on the next day, and it holds every later digest whole")


def digest_period_fault(project, first, last):
    """Why a commit of this period would be refused, or None. Ask before an agent runs."""
    return _period_rule(_periods(project), first, last)[1]


def digest_add(project, text):
    """Stage one or more entries of a digest. Every entry of the call is checked, and none is staged when one
    has a fault. An entry with the headline of a staged entry replaces it."""
    faults, out = _check_entries(project, text)
    if faults:
        return f"Refused, nothing of this call was staged. {len(faults)} fault(s):\n" + "\n".join("- " + x for x in faults)
    f, staged = _draft(project)
    heads = {x["headline"] for x in out}
    replaced = sum(x["headline"] in heads for x in staged)
    staged = [x for x in staged if x["headline"] not in heads] + out
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(x) + "\n" for x in staged))
    return (f"Staged {len(out)} entries" + (f" ({replaced} replaced a staged entry with the same headline)" if replaced else "")
            + f". {len(staged)} staged in all. Nothing is in the digest before the commit.")


def digest_draft(project):
    _, staged = _draft(project)
    if not staged:
        return f"Nothing is staged for {project}."
    return "\n".join(f"{k}  {x['date']}  {x['headline']}  [{x['state']}]  ({len(x['sources'])} sources)"
                     for k, x in enumerate(staged, 1))


def digest_drop(project, k):
    f, staged = _draft(project)
    if not str(k).isdigit() or not 1 <= int(k) <= len(staged):
        return f"No staged entry {k}. The draft has {len(staged)}."
    gone = staged.pop(int(k) - 1)
    f.write_text("".join(json.dumps(x) + "\n" for x in staged))
    return f"Dropped: {gone['headline']}. {len(staged)} staged in all."


def digest_commit(project, first, last, digester="", no_news=False):
    """Commit the staged entries as the digest of the period first..last. They replace the entries of every
    committed digest that the period holds. The digests that end where the period begins stay.
    no_news: commit a digest with no entries, for a period in which nothing is news."""
    global CON
    f, staged = _draft(project)
    if not staged and not no_news:
        return f"Refused: nothing is staged for {project}."
    if staged and no_news:
        return f"Refused: {len(staged)} entries are staged. Commit them without no_news, or drop them first."
    periods = _periods(project)
    stay, fault = _period_rule(periods, first, last)
    if fault:
        return f"Refused: {fault}. The staged entries are kept."
    entries = f.parent / "entries.jsonl"
    old = [json.loads(x) for x in entries.read_text().splitlines()] if entries.exists() else []
    kept = [x for x in old if stay and x["n"] <= periods[stay - 1]["last_n"]]
    if no_news and len(old) > len(kept):
        return (f"Refused: a digest with no entries would take the place of {len(old) - len(kept)} entries of an "
                f"earlier digest of this period. What was news in a period stays news.")
    n0 = max([0] + [p["last_n"] for p in periods] + [x["n"] for x in old])  # an id is not used again
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    staged.sort(key=lambda x: x["date"])
    new = [{"project": project, "n": n0 + k, **x, "committed": now, "digester": digester} for k, x in enumerate(staged, 1)]
    row = {"project": project, "first_day": str(first), "last_day": str(last), "last_n": new[-1]["n"] if new else n0,
           "committed": now, "digester": digester}
    f.parent.mkdir(parents=True, exist_ok=True)
    _replace(f.parent / "covered.json", "".join(json.dumps(p) + "\n" for p in periods[:stay] + [row]))
    if new:
        _replace(entries, "".join(json.dumps(x) + "\n" for x in kept + new))
    f.unlink(missing_ok=True)
    CON = None  # the views must see the new files
    if not new:
        return f"Committed a digest with no entries for {project}, for the period {first} to {last}."
    return (f"Committed {len(new)} entries for {project} ({project}-{new[0]['n']} to {project}-{new[-1]['n']}, "
            f"{sum(len(x['sources']) for x in new)} sources) for the period {first} to {last}."
            + (f" They replace {len(old) - len(kept)} older entries." if len(old) > len(kept) else "")
            + (f" {len(kept)} older entries stay." if kept else ""))


SOURCE_STATE = {"MERGED": "merged", "MERGED_OUTSIDE": "merged outside GitHub", "OPEN": "open", "CLOSED": "closed"}


def digest(project, which="", first=""):
    """The digest of a project as text: all of it, `headlines`, one entry (7 or NIXL-7) or a range of numbers (1-10).
    With first, only the digests that begin on that day or later."""
    global CON
    CON = CON or connect()
    cov = _periods(project)
    below = max([0] + [p["last_n"] for p in cov if first and p["first_day"] < str(first)])
    cov = [p for p in cov if p["last_n"] > below]
    rows = CON.execute("select n, cast(date as varchar), headline, state, what, sources from digest "
                       "where project = $1 and n > $2 order by date, n", [project, below]).fetchall()
    if not rows:
        return f"No digest is stored for {project}."
    head = f"# {project}: {len(rows)} entries" + (f", covered period {cov[0]['first_day']} to {cov[-1]['last_day']}" if cov else "")
    if which == "headlines":
        return "\n".join([head + f". Ask for N to get entry {project}-N in full, and for N-M to get a range.", ""]
                         + [f"- {d}  {h}  [{s}]  ({project}-{n})" for n, d, h, s, *_ in rows])
    if which:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", str(which).removeprefix(project + "-"))
        if not m:
            return f"Give `headlines`, a number (7 for {project}-7) or a range (1-10)."
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        rows = [r for r in rows if a <= r[0] <= b]
        if not rows:
            return f"No entry {which} for {project}."
    facts = {r[0]: r for r in CON.execute(
        "select i.item, i.kind, i.url, i.title, cast(i.date as varchar), coalesce(p.state, s.state), s.reason, i.tag "
        "from items i left join prs p using (project, item) left join issues s using (project, item) "
        "where i.project = $1 and i.item in (select item from digest_sources where project = $1)", [project]).fetchall()}
    out = [head, ""]
    for n, d, h, s, what, sources in rows:
        out += [f"- {d}  {h}  ({project}-{n})", f"  State:   {s}", f"  What:    {what}"]
        lines = []
        for it in sorted(sources, key=lambda i: (facts[i][4] or "", i)):
            _, kind, url, title, day, state, reason, tag = facts[it]
            label = {"pr": f"pr {it.rsplit('/', 1)[-1]}", "issue": f"issue {it.rsplit('/', 1)[-1]}",
                     "discussion": f"discussion {it.rsplit('/', 1)[-1]}", "release": f"release {tag}",
                     "commit": f"commit {it.rsplit('/', 1)[-1][:10]}"}.get(kind, kind)
            st = SOURCE_STATE.get(state, {"release": "released", "post": "published", "commit": "committed",
                                          "repo": "created"}.get(kind, ""))
            if kind == "issue" and reason in ("NOT_PLANNED", "DUPLICATE"):
                st += ", " + reason.lower().replace("_", " ")
            name = "" if kind == "release" else " " + " ".join((title or "").split())[:90]
            lines.append(f"[{label}]({url}){name} ({', '.join(x for x in (st, day) if x)})")
        out += ["  Sources: " + lines[0]] + ["           " + x for x in lines[1:]] + [""]
    return "\n".join(out)
