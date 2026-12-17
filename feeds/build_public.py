#!/usr/bin/env python3
"""Build the database file that the public server reads: a copy of the store in one read-only DuckDB file.

Usage: python build_public.py [OUT]     (default: feeds/public/feeds.duckdb)

The copy holds the items, their latest state and text, the header lines, the grades and the digests. It leaves
out what is not for others: the records of the agent runs and the log and cache of fetches. The file is written next to OUT and moved into place in one step, so a running server never
reads half a file. Run it again after a collection or a new digest, then restart the public server.
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools  # noqa: E402

TABLES = {
    "items": """select project, item, kind, url, title, date, created, author, author_name, author_domain, merged,
                       base, pr, additions, deletions, files, tag, prerelease, category from items""",
    "state": """select project, item, state, reason, labels, comments, reviews, reactions, role, pinned,
                       description, stars from latest""",
    "prs": "select * from prs",
    "issues": "select * from issues",
    "events": "select project, item, date, kind, actor, reason, actor_type, detail from events",
    "body_edits": "select project, item, date, actor, kind, lines, added, removed from body_edits",
    "links": "select project, source, target, kind from links",
    "paths": "select project, item, status, path from paths",
    "bodies": "select project, item, length, text from latest_body",
    "grades": "select project, item, verdict from grades",
    "digest": "select id, project, n, date, headline, state, version, what, sources, committed from digest",
    "digest_sources": "select project, id, item from digest_sources",
    "coverage": """select s.project, min(s.start) as first_day, max(s."end") as last_day,
                          any_value(c.last_day) as digest_last_day
                   from streams s left join digest_covered c using (project) group by s.project""",
}


def build(out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = tools.connect()
    con.execute(f"attach '{tmp}' as pub")
    for name, sql in TABLES.items():  # sorted, so that a lookup of one item reads a small part of a table
        con.execute(f"create table pub.{name} as select * from ({sql}) order by 1, 2")
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        for project in tools.projects():
            for x in tools._lines(project)[1]:
                f.write(json.dumps({"project": project, "n": x["n"], "item": x["item"], "day": x["day"],
                                    "text": x["text"]}) + "\n")
    con.execute(f"create table pub.lines as select project, n, item, cast(day as date) as day, text "
                f"from read_json_auto('{f.name}') order by project, n")
    os.unlink(f.name)
    # one lower-case text per line for the search tool, so that a search does not fold the case of every text
    con.execute("""create table pub.search_text as
                   select l.project, l.item, lower(coalesce(i.title, '')) || chr(10) || lower(coalesce(b.text, '')) as hay
                   from pub.lines l join pub.items i on i.project = l.project and i.item = l.item
                   left join pub.bodies b on b.project = l.project and b.item = l.item
                   order by 1, 2""")
    con.execute("create table pub.meta as select $1::varchar as built_at", [datetime.now(timezone.utc).isoformat(timespec="seconds")])
    counts = {name: con.execute(f"select count(*) from pub.{name}").fetchone()[0] for name in [*TABLES, "lines"]}
    con.execute("detach pub")
    os.replace(tmp, out)
    return counts


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else str(tools.HERE / "public" / "feeds.duckdb")
    for name, n in build(target).items():
        print(f"{name:15s} {n:8d}")
    print(f"{target}: {os.path.getsize(target) / 1e6:.0f} MB")
