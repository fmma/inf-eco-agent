"""Plain text from HTML pages, and on-demand fetching of what the store does not hold (with a cache and a log)."""
import hashlib
import html
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from common import gh_env

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "feeds" / "store" / "_fetch" / "cache"
LOG = ROOT / "feeds" / "store" / "_fetch" / "log.jsonl"
UA = "Mozilla/5.0 (inf-eco feeds, plain script)"


def page_text(raw):
    """The readable text of an HTML page: the <article> or <main> element if there is one, without scripts and menus."""
    raw = re.sub(r"(?is)<(script|style|noscript|svg|nav|header|footer|aside|form)\b.*?</\1>", " ", raw)
    for tag in ("article", "main"):
        m = re.search(rf"(?is)<{tag}\b[^>]*>(.*)</{tag}>", raw)
        if m:
            raw = m.group(1)
            break
    raw = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|pre|blockquote)>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = [re.sub(r"[ \t ]+", " ", l).strip() for l in text.splitlines()]
    return "\n".join(l for l in lines if l)


def get(url, timeout=60):
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


GITHUB_ITEM = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/(issues|pull)/(\d+)(?![\w.-])")


def github(url):
    """Body and comments of a GitHub issue or pull request, with review summaries for a pull request."""
    owner, name, kind, num = GITHUB_ITEM.match(url).groups()
    field = "pullRequest" if kind == "pull" else "issue"
    extra = "reviews(first:50){nodes{author{login} state submittedAt body}}" if kind == "pull" else ""
    # the address comes from an agent, so its parts go in as variables and never into the query text
    q = ('query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){%s(number:$number){'
         'title state createdAt closedAt author{login} body '
         'comments(first:100){totalCount nodes{author{login} createdAt body}} %s}}}' % (field, extra))
    r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}", "-f", f"owner={owner}", "-f", f"name={name}",
                        "-F", f"number={num}"], capture_output=True, text=True, check=True, env=gh_env())
    d = json.loads(r.stdout)["data"]["repository"][field]
    out = [f"# {d['title']}", f"{d['state']}, opened {d['createdAt']} by {(d['author'] or {}).get('login')}, closed {d['closedAt']}",
           "", d["body"] or ""]
    for c in d["comments"]["nodes"]:
        out += ["", f"--- comment by {(c['author'] or {}).get('login')} at {c['createdAt']}", c["body"] or ""]
    if d["comments"]["totalCount"] > 100:
        out.append(f"\n({d['comments']['totalCount'] - 100} more comments not shown)")
    for v in (d.get("reviews") or {}).get("nodes", []):
        if v["body"]:
            out += ["", f"--- review {v['state']} by {(v['author'] or {}).get('login')} at {v['submittedAt']}", v["body"]]
    return "\n".join(out)


def fetch(url, who="agent", refresh=False):
    """Text of a URL that the store does not hold. Every call is logged, so repeated needs show up."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".txt")
    cached = path.exists() and not refresh
    if cached:
        text = path.read_text()
    else:
        try:
            text = github(url) if GITHUB_ITEM.match(url) else page_text(get(url))
        except Exception as e:
            text = f"Could not fetch {url}: {type(e).__name__}: {str(e)[:200]}"
        path.write_text(text)
    with LOG.open("a") as fh:
        fh.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "url": url, "by": who,
                             "cached": cached, "chars": len(text)}) + "\n")
    return text
