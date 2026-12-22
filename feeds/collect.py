#!/usr/bin/env python3
"""Feeds store, the collector: whole streams of a project, with facts only and no selection.

Usage: python collect.py START END PROJECT [--fetch]
       dates as YYYY-MM-DD (UTC), PROJECT as a table name of feeds/projects.toml

Each run writes a new directory feeds/store/<project>/<run>/ with one JSON Lines file per table:
  items      one row per item (commit, pr, issue, release, post, discussion, repo, topic, doc, meeting)
  snapshots  counters and state as seen at this run (comments, labels, role, pinned ...)
  events     dated events kept by the source (closed, labeled, body edited, merged ...)
  paths      files touched by a commit
  links      links between items (closes, merge commit, sub-issue, mentions in the text)
  owners     logins found in the owner files at this run
  bodies     the text of an item, written only when it differs from the last stored text of that item
  streams    per stream: items stored, and the count that the source reports
Runs are never edited. Facts are written once, snapshots on every run. feeds/views.sql reads
all runs. When the format of a row changes, delete the project's directory and collect again.

A run reads the pull requests and issues that changed since START. It stores those created or closed in the
window, and also those created or closed in the period that earlier runs cover. So a run with a short window
keeps the state of the older items up to date.
"""
import hashlib
import html
import json
import re
import sys
import time
import tomllib
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import clone_of, fetch, gh, git, gql, line_date  # noqa: E402
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "feeds" / "store"
ONCE = ("items", "events", "paths", "links")  # facts: stored once, again only when they change


def pages(query, path, limit=5000):
    """Run a paged GraphQL query. query has %s for the after argument; path leads to the connection."""
    cursor = ""
    for _ in range(limit):
        d = gql(query % (f', after:"{cursor}"' if cursor else ""))
        for key in path:
            d = d[key]
        yield d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return
        cursor = d["pageInfo"]["endCursor"]


def walk_updated(query, path, since):
    """All nodes updated since the day `since`, from a connection ordered by UPDATED_AT descending.

    An item updated during the walk moves to the front and can be skipped by the cursor. So after the full walk,
    the head is read again until items older than the start of the walk. The latest version of each item wins.
    """
    t0 = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {}
    for stop in (since + "T00:00:00Z", t0):
        for nodes in pages(query, path):
            for x in nodes:
                if x["updatedAt"] >= stop:
                    found[x["number"]] = x  # the head pass runs last, so its newer version replaces the old
            if not nodes or nodes[-1]["updatedAt"] < stop:
                break
    return list(found.values())


def search_count(q):
    time.sleep(2.2)  # the search API allows 30 requests a minute
    return gh("search/issues", q=q, per_page="1")["total_count"]


def day(ts):
    return (ts or "")[:10] or None


def login(node):
    return (node or {}).get("login")


class Run:
    def __init__(self, key, p, start, end):
        self.key, self.p, self.start, self.end = key, p, start, end
        self.observed = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.rows = {t: [] for t in ("items", "snapshots", "events", "paths", "links", "owners", "streams", "bodies")}
        self.known = {}  # item -> sha256 of the last stored body
        for f in sorted((STORE / key).glob("*/bodies.jsonl")):
            for line in f.open():
                b = json.loads(line)
                self.known[b["item"]] = b["sha256"]
        starts = [json.loads(line)["start"] for f in (STORE / key).glob("*/streams.jsonl") for line in f.open()]
        self.first = min(starts + [start])  # the first day that the store covers for this project
        self.texts = {}  # item -> (prefix, repo, text) of GitHub items, to find mentions
        self.pinned = {}  # pinned issue -> body
        self.scope(p["repo"], "", p.get("clone"))

    def scope(self, repo, pre, clone=None):
        """The repository that the GitHub and git streams read. pre is put before the item ids of an extra repository."""
        self.repo, self.pre, self.clone_name = repo, pre, clone
        self.owner, self.name = repo.split("/")

    def add(self, table, **row):
        self.rows[table].append({"project": self.key, **row})

    def body(self, item, txt, github=True):
        txt = txt or ""
        if github and txt:
            self.texts[item] = (self.pre, self.repo, txt)
        h = hashlib.sha256(txt.encode()).hexdigest()
        if self.known.get(item) != h:
            self.known[item] = h
            self.add("bodies", item=item, observed_at=self.observed, sha256=h, length=len(txt), text=txt)

    def snap(self, item, **state):
        self.add("snapshots", item=item, observed_at=self.observed, **state)

    def stream(self, name, stored, source=None, note=""):
        self.add("streams", stream=self.pre + name, start=self.start, end=self.end, observed_at=self.observed,
                 stored=stored, source=source, note=note)
        print(f"  {self.pre}{name}: {stored} stored" + (f", source says {source}" if source is not None else ""), flush=True)

    def inside(self, ts):
        return ts is not None and self.start <= ts[:10] <= self.end

    def held(self, ts):
        """Inside the window, or inside the period that earlier runs cover."""
        return ts is not None and self.first <= ts[:10] <= self.end

    # --- git -----------------------------------------------------------------------------------
    def commits(self):
        clone = clone_of(self.repo, self.clone_name)
        log = git(clone, "log", f"--since={self.start}T00:00:00", f"--until={self.end}T23:59:59", "--no-renames",
                  "--name-status", "--date=iso-strict-local", "--format=@%H\t%P\t%cd\t%ad\t%an\t%ae\t%s")
        base = git(clone, "rev-list", "-1", f"--before={self.start}T00:00:00", "HEAD").strip()
        before = set(git(clone, "ls-tree", "--name-only", base).split()) if base else set()
        n, cur = 0, None
        for line in log.splitlines():
            if line.startswith("@"):
                sha, parents, cdate, adate, an, ae, subject = line[1:].split("\t", 6)
                cur = f"{self.pre}commit/{sha}"
                n += 1
                self.add("items", item=cur, kind="commit", url=f"https://github.com/{self.repo}/commit/{sha}",
                         title=subject, date=cdate[:10], created=adate[:10], author_name=an,
                         author_domain=ae.split("@")[-1], merge=len(parents.split()) > 1,
                         pr=int(m.group(1)) if (m := re.search(r"\(#(\d+)\)\s*$", subject)) else None)
            elif line.strip() and cur:
                parts = line.split("\t")
                top = parts[-1].split("/")[0]
                self.add("paths", item=cur, status=parts[0][0], path=parts[-1], top=top, new_top=top not in before)
        self.stream("commits", n, note="default branch of the clone")
        return clone

    def owner_files(self, clone):
        for f in self.p.get("owner_files", []):
            txt = git(clone, "show", f"HEAD:{f}")
            logins = set(re.findall(r"(?<![\w/@.])@([A-Za-z0-9-]+)(?![\w/@.-])", txt))
            logins |= set(re.findall(r"github\.com/([A-Za-z0-9-]+)(?=[)\s>|\"'])", txt))
            for names in re.findall(r"(?m)^#\s*@?[\w.-]+/[\w.-]+\s*:\s*([\w-]+(?:\s*,\s*[\w-]+)*)\s*$", txt):
                logins |= {x.strip() for x in names.split(",")}
            for name in sorted(logins):
                self.add("owners", observed_at=self.observed, file=f, login=name.lower())

    # --- GitHub --------------------------------------------------------------------------------
    def pulls(self):
        q = ('{repository(owner:"%s",name:"%s"){pullRequests(first:50%%s,orderBy:{field:UPDATED_AT,direction:DESC}){'
             'pageInfo{hasNextPage endCursor} nodes{number title body url state createdAt updatedAt closedAt mergedAt isDraft '
             'author{login} authorAssociation mergedBy{login} additions deletions changedFiles baseRefName '
             'mergeCommit{oid} labels(first:15){nodes{name}} comments{totalCount} reviews{totalCount} '
             'reactions{totalCount} closingIssuesReferences(first:10){nodes{number}}}}}}' % (self.owner, self.name))
        created = merged = n = older = 0
        for x in walk_updated(q, ("repository", "pullRequests"), self.start):
            if not (self.held(x["createdAt"]) or self.held(x["closedAt"])):
                continue
            if self.inside(x["createdAt"]) or self.inside(x["closedAt"]):
                n += 1
            else:
                older += 1
            created += self.inside(x["createdAt"])
            merged += self.inside(x["mergedAt"])
            it = f"{self.pre}pr/{x['number']}"
            self.add("items", item=it, kind="pr", url=x["url"], title=x["title"], created=day(x["createdAt"]),
                     date=day(x["mergedAt"] or x["closedAt"] or x["createdAt"]), author=login(x["author"]),
                     merged=x["mergedAt"] is not None, base=x["baseRefName"], additions=x["additions"],
                     deletions=x["deletions"], files=x["changedFiles"])
            self.body(it, x["body"])
            self.snap(it, state=x["state"], draft=x["isDraft"], role=x["authorAssociation"],
                      labels=[l["name"] for l in x["labels"]["nodes"]], comments=x["comments"]["totalCount"],
                      reviews=x["reviews"]["totalCount"], reactions=x["reactions"]["totalCount"])
            self.add("events", item=it, date=x["createdAt"], kind="opened", actor=login(x["author"]))
            if x["mergedAt"]:
                self.add("events", item=it, date=x["mergedAt"], kind="merged", actor=login(x["mergedBy"]))
                if x["mergeCommit"]:
                    self.add("links", source=it, target=f"{self.pre}commit/{x['mergeCommit']['oid']}", kind="merge-commit")
            elif x["closedAt"]:
                self.add("events", item=it, date=x["closedAt"], kind="closed-unmerged", actor=None)
            for c in x["closingIssuesReferences"]["nodes"]:
                self.add("links", source=it, target=f"{self.pre}issue/{c['number']}", kind="closes")
        # search undercounts closed unmerged pull requests (checked on LMCache: 283 against 513), so only
        # the created and merged counts are compared with it
        r = f"repo:{self.repo} is:pr"
        self.stream("pull_requests", n, note="created or closed in the window")
        if older:
            self.stream("pull_requests changed", older, note=f"created or closed since {self.first}, changed in the window")
        self.stream("pull_requests created", created, search_count(f"{r} created:{self.start}..{self.end}"))
        self.stream("pull_requests merged", merged, search_count(f"{r} is:merged merged:{self.start}..{self.end}"))

    def issues(self):
        q = ('{repository(owner:"%s",name:"%s"){issues(first:50%%s,filterBy:{since:"%sT00:00:00Z"},orderBy:{field:UPDATED_AT,'
             'direction:DESC}){pageInfo{hasNextPage endCursor} nodes{number title body url state stateReason createdAt updatedAt closedAt '
             'author{login} authorAssociation labels(first:15){nodes{name}} comments{totalCount} reactions{totalCount} '
             'isPinned issueType{name} parent{number} subIssuesSummary{total completed} '
             'timelineItems(first:40,itemTypes:[CLOSED_EVENT,REOPENED_EVENT,LABELED_EVENT,UNLABELED_EVENT,RENAMED_TITLE_EVENT]){'
             'totalCount nodes{__typename ... on ClosedEvent{createdAt stateReason actor{login __typename} '
             'closer{... on PullRequest{number} ... on Commit{oid}}} ... on ReopenedEvent{createdAt actor{login __typename}} '
             '... on LabeledEvent{createdAt label{name} actor{login __typename}} ... on UnlabeledEvent{createdAt label{name} '
             'actor{login __typename}} ... on RenamedTitleEvent{createdAt previousTitle currentTitle actor{login __typename}}}}}}}}'
             % (self.owner, self.name, self.start))
        n = older = 0
        for x in walk_updated(q, ("repository", "issues"), self.start):
            if not (self.held(x["createdAt"]) or self.held(x["closedAt"])):
                continue
            if self.inside(x["createdAt"]) or self.inside(x["closedAt"]):
                n += 1
            else:
                older += 1
            it = f"{self.pre}issue/{x['number']}"
            self.add("items", item=it, kind="issue", url=x["url"], title=x["title"], created=day(x["createdAt"]),
                     date=day(x["closedAt"] or x["createdAt"]), author=login(x["author"]))
            self.body(it, x["body"])
            s = x["subIssuesSummary"]
            self.snap(it, state=x["state"], reason=x["stateReason"], role=x["authorAssociation"], pinned=x["isPinned"],
                      labels=[l["name"] for l in x["labels"]["nodes"]], comments=x["comments"]["totalCount"],
                      reactions=x["reactions"]["totalCount"], type=(x["issueType"] or {}).get("name"),
                      sub_total=s["total"], sub_done=s["completed"], title=x["title"],
                      events_truncated=x["timelineItems"]["totalCount"] > 40)
            self.add("events", item=it, date=x["createdAt"], kind="opened", actor=login(x["author"]))
            if x["parent"]:
                self.add("links", source=it, target=f"{self.pre}issue/{x['parent']['number']}", kind="sub-issue-of")
            for e in x["timelineItems"]["nodes"]:
                actor = e.get("actor") or {}
                ev = {"item": it, "date": e["createdAt"], "actor": actor.get("login"), "actor_type": actor.get("__typename")}
                t = e["__typename"]
                if t == "ClosedEvent":
                    closer = e.get("closer") or {}
                    self.add("events", kind="closed", reason=(e.get("stateReason") or "").lower(), **ev)
                    if closer.get("number"):
                        self.add("links", source=f"{self.pre}pr/{closer['number']}", target=it, kind="closed-by")
                    elif closer.get("oid"):
                        self.add("links", source=f"{self.pre}commit/{closer['oid']}", target=it, kind="closed-by")
                elif t == "ReopenedEvent":
                    self.add("events", kind="reopened", **ev)
                elif t in ("LabeledEvent", "UnlabeledEvent"):
                    self.add("events", kind="labeled" if t == "LabeledEvent" else "unlabeled", detail=e["label"]["name"], **ev)
                elif t == "RenamedTitleEvent":
                    self.add("events", kind="renamed", detail=e["currentTitle"], previous=e["previousTitle"], **ev)
        r = f"repo:{self.repo} is:issue"
        src = search_count(f"{r} created:{self.start}..{self.end}") + search_count(f"{r} closed:{self.start}..{self.end}") \
            - search_count(f"{r} created:{self.start}..{self.end} closed:{self.start}..{self.end}")
        self.stream("issues", n, src, "created or closed in the window")
        if older:
            self.stream("issues changed", older, note=f"created or closed since {self.first}, changed in the window")

    def pinned_issues(self):
        """Every pinned issue as an item, whatever its age, and every edit of its body in the window."""
        d = gql('{repository(owner:"%s",name:"%s"){pinnedIssues(first:10){nodes{issue{number}}}}}' % (self.owner, self.name))
        have = {r["item"] for r in self.rows["items"]}
        n = 0
        for node in d["repository"]["pinnedIssues"]["nodes"]:
            num = node["issue"]["number"]
            it = f"{self.pre}issue/{num}"
            x = gql('{repository(owner:"%s",name:"%s"){issue(number:%d){title url body state stateReason createdAt closedAt '
                    'author{login} authorAssociation comments{totalCount} reactions{totalCount} labels(first:15){nodes{name}} '
                    'subIssuesSummary{total completed}}}}' % (self.owner, self.name, num))["repository"]["issue"]
            self.pinned[it] = x["body"] or ""
            if it not in have:  # pinned, but neither created nor closed in the window
                self.add("items", item=it, kind="issue", url=x["url"], title=x["title"], created=day(x["createdAt"]),
                         date=day(x["closedAt"] or x["createdAt"]), author=login(x["author"]))
                self.body(it, x["body"])
                s = x["subIssuesSummary"]
                self.snap(it, state=x["state"], reason=x["stateReason"], role=x["authorAssociation"], pinned=True,
                          labels=[l["name"] for l in x["labels"]["nodes"]], comments=x["comments"]["totalCount"],
                          reactions=x["reactions"]["totalCount"], sub_total=s["total"], sub_done=s["completed"], title=x["title"])
            edits = []
            q = ('{repository(owner:"%s",name:"%s"){issue(number:%d){userContentEdits(first:100%%s){pageInfo{hasNextPage endCursor} '
                 'nodes{editedAt editor{login} diff}}}}}' % (self.owner, self.name, num))
            for nodes in pages(q, ("repository", "issue", "userContentEdits")):
                edits += [e for e in nodes if e["diff"] is not None]
            edits.sort(key=lambda e: e["editedAt"])
            prev = None
            for e in edits:
                lines = [l.strip() for l in e["diff"].splitlines() if l.strip()]
                if self.inside(e["editedAt"]):
                    n += 1
                    if prev is None:  # the first version: the text is in bodies, not repeated here
                        self.add("events", item=it, date=e["editedAt"], kind="body-created", actor=login(e["editor"]), lines=len(lines))
                    else:
                        old, new = set(prev), set(lines)
                        self.add("events", item=it, date=e["editedAt"], kind="body-edited", actor=login(e["editor"]), lines=len(lines),
                                 added=[l for l in lines if l not in old][:200], removed=[l for l in prev if l not in new][:200])
                prev = lines
        self.stream("pinned_body_edits", n, note="every version of the body of the issues pinned at this run")

    def releases(self):
        n = 0
        for page in range(1, 60):
            items = gh(f"repos/{self.repo}/releases", per_page="100", page=str(page))
            for r in items:
                when = r.get("published_at") or r.get("created_at")
                if r.get("draft") or not self.inside(when):
                    continue
                n += 1
                it = f"{self.pre}release/{r['tag_name']}"
                self.add("items", item=it, kind="release", url=r["html_url"], title=r.get("name") or r["tag_name"], tag=r["tag_name"],
                         date=day(when), author=login(r.get("author")), prerelease=r["prerelease"],
                         words=len((r.get("body") or "").split()), target=r.get("target_commitish"))
                self.body(it, r.get("body"))
            if len(items) < 100 or min(((r.get("published_at") or r.get("created_at") or "9")[:10] for r in items), default="0") < self.start:
                break
        self.stream("releases", n, note="all releases published in the window, no tag filter")

    def discussions(self):
        q = ('{repository(owner:"%s",name:"%s"){discussions(first:50%%s,orderBy:{field:CREATED_AT,direction:DESC}){'
             'pageInfo{hasNextPage endCursor} nodes{number title body url createdAt author{login} authorAssociation category{name} '
             'comments{totalCount} upvoteCount answer{id}}}}}' % (self.owner, self.name))
        n = 0
        for nodes in pages(q, ("repository", "discussions")):
            for x in nodes:
                if self.inside(x["createdAt"]):
                    n += 1
                    it = f"{self.pre}discussion/{x['number']}"
                    self.add("items", item=it, kind="discussion", url=x["url"], title=x["title"], date=day(x["createdAt"]),
                             created=day(x["createdAt"]), author=login(x["author"]), category=x["category"]["name"])
                    self.body(it, x["body"])
                    self.snap(it, role=x["authorAssociation"], comments=x["comments"]["totalCount"], upvotes=x["upvoteCount"],
                              answered=x["answer"] is not None)
            if not nodes or nodes[-1]["createdAt"][:10] < self.start:
                break
        self.stream("discussions", n, note="all categories")

    def repos(self):
        n = 0
        for page in range(1, 10):
            items = gh(f"orgs/{self.owner}/repos", type="public", per_page="100", page=str(page))
            for r in items:
                n += 1
                it = f"repo/{r['full_name']}"
                self.add("items", item=it, kind="repo", url=r["html_url"], title=r["full_name"], date=day(r["created_at"]),
                         created=day(r["created_at"]), fork=r["fork"])
                self.snap(it, description=r.get("description"), archived=r["archived"], pushed=day(r["pushed_at"]),
                          stars=r["stargazers_count"], language=r.get("language"))
            if len(items) < 100:
                break
        self.stream("org_repos", n, note="every public repository of the organisation, as a snapshot")

    def mentions(self):
        """References to other items in the text of an item, as links of kind "mentions"."""
        known = {r["item"] for r in self.rows["items"]}
        for item, (pre, repo, txt) in self.texts.items():
            nums = {int(x) for x in re.findall(r"(?<![\w/&#])#(\d{1,6})\b", txt)}
            urls = set()
            refs = re.findall(r"github\.com/([\w.-]+)/([\w.-]+)/(?:issues|pull|discussions)/(\d+)", txt)
            refs += re.findall(r"(?<![\w/.-])([\w.-]+)/([\w.-]+)#(\d+)\b", txt)
            for o, r, num in refs:
                if f"{o}/{r}".lower() == repo.lower():
                    nums.add(int(num))
                else:
                    urls.add(f"https://github.com/{o}/{r}/issues/{num}")
            for num in sorted(nums)[:60]:
                target = next((f"{pre}{k}/{num}" for k in ("pr", "issue", "discussion") if f"{pre}{k}/{num}" in known),
                              f"{pre}number/{num}")  # an issue or pull request outside the window
                if target != item:
                    self.add("links", source=item, target=target, kind="mentions")
            for u in sorted(urls)[:60]:
                self.add("links", source=item, target=u, kind="mentions")

    # --- outside GitHub ------------------------------------------------------------------------
    def post(self, url, d, title, source, raw=None, summary="", author=None):
        """One blog post, with the text of its page: a blog keeps no history, so the store keeps the text."""
        try:
            full = text.page_text(raw if raw is not None else text.get(url))
        except Exception:
            full = ""
        self.add("items", item=f"post/{url}", kind="post", url=url, date=d, created=d, feed=source, title=title, author=author)
        self.body(f"post/{url}", full if len(full) > len(summary) else summary, github=False)

    def feeds(self):
        for url in self.p.get("feeds", []):
            n, seen = 0, set()
            for page in range(1, 30):
                try:
                    root = ET.fromstring(fetch(url + (f"?paged={page}" if page > 1 else "")))
                except Exception:
                    if page == 1:
                        raise
                    break
                days, fresh = [], 0
                for e in root.iter():
                    if e.tag.split("}")[-1] not in ("item", "entry"):
                        continue
                    f = {c.tag.split("}")[-1]: c for c in e}
                    raw = next((f[k].text for k in ("pubDate", "published", "updated") if k in f and f[k].text), None)
                    if not raw:
                        continue
                    try:
                        d = parsedate_to_datetime(raw).astimezone(timezone.utc).date().isoformat()
                    except (TypeError, ValueError):
                        d = raw[:10]
                    days.append(d)
                    link = next(((c.text or "").strip() or c.get("href", "") for c in e if c.tag.split("}")[-1] == "link"), "")
                    if link in seen:
                        continue
                    seen.add(link)
                    fresh += 1
                    if self.inside(d):
                        n += 1
                        raw_body = next((f[k].text for k in ("encoded", "content", "description") if k in f and f[k].text), "")
                        self.post(link, d, re.sub(r"\s+", " ", f["title"].text or "").strip() if "title" in f else "", url,
                                  summary=text.page_text(raw_body), author=(f["creator"].text if "creator" in f else None))
                if not days or min(days) < self.start or not fresh:  # a feed without paging gives the same page again
                    break
            self.stream(f"feed {url}", n, note="every post in the window")

    def blog_indexes(self):
        """A blog with no feed, whose index page holds one record per post with its date."""
        for b in self.p.get("blog_index", []):
            page = html.unescape(fetch(b["index"])).replace('\\"', '"')
            page = re.sub(r"\\u([0-9a-f]{4})", lambda m: chr(int(m.group(1), 16)), page)
            n, seen = 0, set()
            for m in re.finditer(b["item"], page):
                g = m.groupdict()
                url = b["url"].format(**g)
                if url in seen:
                    continue
                seen.add(url)
                d = g["date"] if re.fullmatch(r"\d{4}-\d\d-\d\d", g["date"]) else line_date(g["date"])
                if self.inside(d):
                    n += 1
                    self.post(url, d, g.get("title") or url, b["index"])
            self.stream(f"blog {b['index']}", n, note=f"every post in the window, of {len(seen)} posts on the index page")

    def forums(self):
        for base in self.p.get("discourse", []):
            base = base.rstrip("/")
            host = base.split("//")[1]
            cats = {c["id"]: c["name"] for c in json.loads(fetch(base + "/site.json")).get("categories", [])}
            n = 0
            for page in range(0, 400):
                topics = json.loads(fetch(f"{base}/latest.json?order=created&page={page}"))["topic_list"]["topics"]
                for t in topics:
                    if not self.inside(t["created_at"]):
                        continue
                    n += 1
                    it = f"topic/{host}/{t['id']}"
                    try:
                        first = json.loads(fetch(f"{base}/t/{t['id']}.json"))["post_stream"]["posts"][0]
                    except Exception:
                        first = {}
                    self.add("items", item=it, kind="topic", url=f"{base}/t/{t['slug']}/{t['id']}", title=t["title"],
                             date=day(t["created_at"]), created=day(t["created_at"]), author=first.get("username"),
                             category=cats.get(t.get("category_id")))
                    self.snap(it, posts=t.get("posts_count"), views=t.get("views"), likes=t.get("like_count"),
                              trust_level=first.get("trust_level"), staff=first.get("staff"), pinned=bool(t.get("pinned")))
                    self.body(it, text.page_text(first.get("cooked", "")), github=False)
                    time.sleep(0.5)
                dated = [t["created_at"][:10] for t in topics if not t.get("pinned")]
                if not topics or (dated and min(dated) < self.start):
                    break
                time.sleep(1)
            self.stream(f"forum {base}", n, note="every topic created in the window, all categories")

    def docs(self):
        """Shared Google documents that a pinned issue links. One item per document, and one per dated section in
        the window. The document text is stored when it changes, so its history starts with the first run."""
        seen, n, bad = set(), 0, 0
        for issue, body in self.pinned.items():
            for line in body.splitlines():
                for m in re.finditer(r"docs\.google\.com/document/(?:u/\d+/)?d/([A-Za-z0-9_-]{20,})", line):
                    doc = m.group(1)
                    if doc in seen:
                        continue
                    seen.add(doc)
                    url = f"https://docs.google.com/document/d/{doc}"
                    label = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line).strip("#-* \t")[:120]
                    self.add("links", source=issue, target=f"doc/{doc}", kind="links-doc")
                    try:
                        txt = fetch(url + "/export?format=txt")
                    except Exception as e:
                        bad += 1
                        self.add("items", item=f"doc/{doc}", kind="doc", url=url, title=label, readable=False,
                                 error=f"{type(e).__name__} {getattr(e, 'code', '')}".strip())
                        continue
                    self.add("items", item=f"doc/{doc}", kind="doc", url=url, title=label, readable=True)
                    self.body(f"doc/{doc}", txt, github=False)
                    sections, cur = {}, None
                    for l in (x.strip() for x in txt.splitlines() if x.strip()):
                        d = line_date(l)
                        if d:
                            cur = sections.setdefault(d, [])  # two sections with one date are one meeting
                        elif cur is not None:
                            cur.append(l)
                    for d, lines in sections.items():
                        if self.inside(d) and lines:
                            n += 1
                            self.add("items", item=f"meeting/{doc}/{d}", kind="meeting", url=url, date=d, created=d,
                                     title=f"{label}, {d}", doc=f"doc/{doc}")
                            self.body(f"meeting/{doc}/{d}", "\n".join(lines), github=False)
        self.stream("docs linked from pinned issues", n,
                    note=f"{len(seen)} documents, {bad} not readable; one item per dated section in the window")

    def write(self):
        """Facts (items, events, paths, links) are written only when no earlier run stored the same row."""
        out = STORE / self.key / self.observed.replace(":", "")
        out.mkdir(parents=True, exist_ok=False)  # a run is never edited
        key = lambda r: hashlib.sha256(json.dumps(r, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        report = []
        for table, rows in self.rows.items():
            if table in ONCE:
                seen = {key(json.loads(line)) for f in (STORE / self.key).glob(f"*/{table}.jsonl") for line in f.open()}
                new = [r for r in rows if key(r) not in seen]
                report.append(f"{table} {len(new)} new of {len(rows)}")
                rows = new
            else:
                report.append(f"{table} {len(rows)}")
            with open(out / f"{table}.jsonl", "w") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"wrote {out}: " + ", ".join(report))


def attempt(run, step):
    """A stream that fails is recorded as failed, and the other streams are still stored."""
    try:
        step()
    except Exception as e:
        run.stream(step.__name__, 0, note=f"FAILED: {type(e).__name__}: {str(e)[:200]}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    start, end, key = args
    p = tomllib.loads((ROOT / "feeds" / "projects.toml").read_text())[key]
    run = Run(key, p, start, end)
    scopes = [(p["repo"], "", p.get("clone"))] + [(r, r + ":", None) for r in p.get("extra_repos", [])]
    for repo, pre, clone in scopes:
        run.scope(repo, pre, clone)
        if "--fetch" in sys.argv:
            git(clone_of(repo, clone), "fetch", "-q", "origin", "+refs/heads/*:refs/heads/*")
        where = run.commits()
        if not pre:
            run.owner_files(where)
        for step in (run.pulls, run.issues, run.pinned_issues, run.releases, run.discussions):
            attempt(run, step)
    run.scope(*scopes[0])
    for step in (run.repos, run.docs, run.feeds, run.blog_indexes, run.forums, run.mentions):
        attempt(run, step)
    run.write()


if __name__ == "__main__":
    main()
