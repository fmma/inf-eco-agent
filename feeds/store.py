#!/usr/bin/env python3
"""The MCP tools on the command line, for agents and sessions without the MCP server.

Usage: python store.py schema | query "SQL" [limit] | item ITEM_ID [PROJECT] | body ITEM_ID [PROJECT] | fetch URL | streams [PROJECT]
       python store.py timeline PROJECT [PAGE] [VERDICTS] [FIRST LAST] | line PROJECT N
                                                       (VERDICTS: keep,unsure or "" for all. FIRST LAST: only those days)
       python store.py grade PROJECT PAGE [--toss LINES] [--keep LINES] [--grader NAME] [--first DAY] [--last DAY]
                                                       (LINES: 12,15,20-31. The page is one of the timeline of those days)
       python store.py digest PROJECT [headlines | N | N-M]
       python store.py digest PROJECT add < entries.json | draft | drop N | commit --period FIRST LAST [--digester NAME]
                                                       (hand in a digest, see feeds/prompts/digest.md)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools  # noqa: E402

cmd, args = sys.argv[1], sys.argv[2:]
if cmd == "query":
    print(tools.run(args[0], int(args[1]) if len(args) > 1 else 200))
elif cmd == "item":
    print(tools.item(*args))
elif cmd == "body":
    print(tools.body(*args))
elif cmd == "fetch":
    print(tools.fetch(args[0]))
elif cmd == "streams":
    print(tools.streams(*args))
elif cmd == "timeline":
    print(tools.timeline(*args))
elif cmd == "digest":
    sub, rest = (args[1] if len(args) > 1 else ""), args[2:]
    if sub == "add":
        print(tools.digest_add(args[0], sys.stdin.read()))
    elif sub == "draft":
        print(tools.digest_draft(args[0]))
    elif sub == "drop":
        print(tools.digest_drop(args[0], rest[0] if rest else ""))
    elif sub == "commit":
        period = rest[rest.index("--period") + 1:][:2] if "--period" in rest else []
        digester = rest[rest.index("--digester") + 1] if "--digester" in rest[:-1] else ""
        print(tools.digest_commit(args[0], *period, digester) if len(period) == 2
              else "Usage: digest PROJECT commit --period FIRST LAST [--digester NAME]")
    else:
        print(tools.digest(*args))
elif cmd == "line":
    print(tools.line(*args))
elif cmd == "grade":
    opt = {args[i].lstrip("-"): args[i + 1] for i in range(2, len(args) - 1, 2)}
    print(tools.grade(args[0], args[1], opt.get("toss", ""), opt.get("keep", ""), opt.get("grader", ""),
                      opt.get("first", ""), opt.get("last", "")))
else:
    print(tools.schema())
