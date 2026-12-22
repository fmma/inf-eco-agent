"""Helpers of the collector: requests to GitHub, pages, clones, dates."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLONES = ROOT / "feeds" / ".repo-clones"
UA = "Mozilla/5.0 (inf-eco feeds, plain script)"


def gh_env():
    """The environment for gh: with the token of the file FEEDS_GH_TOKEN_FILE, for a machine where gh has no login."""
    env = dict(os.environ)
    token_file = os.environ.get("FEEDS_GH_TOKEN_FILE")
    if token_file:
        env["GH_TOKEN"] = Path(token_file).expanduser().read_text().strip()
    return env


def gh(path, **params):
    cmd = ["gh", "api", "-X", "GET", path]
    for k, v in params.items():
        cmd += ["-f", f"{k}={v}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:200])
    return json.loads(r.stdout)


def gql(query):
    for attempt in range(6):
        r = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"], capture_output=True, text=True)
        if not r.returncode:
            return json.loads(r.stdout)["data"]
        if "rate limit" in (r.stderr + r.stdout).lower():
            reset = json.loads(subprocess.run(["gh", "api", "rate_limit"], capture_output=True, text=True).stdout)
            wait = max(reset["resources"]["graphql"]["reset"] - time.time(), 0) + 10
            print(f"GraphQL rate limit reached, waiting {wait / 60:.0f} minutes", file=sys.stderr, flush=True)
            time.sleep(wait)
            continue
        time.sleep(5 * (attempt + 1))  # a long listing sometimes gets a 502
    raise RuntimeError(r.stderr.strip()[:200])


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def git(clone, *args):
    # UTC, so that git dates agree with the dates of the GitHub API
    r = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True, env={**os.environ, "TZ": "UTC"})
    return r.stdout if r.returncode == 0 else ""


def clone_of(repo, name=None):
    d = CLONES / (name or repo.replace("/", "_"))
    if not d.exists():
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none",
                        f"https://github.com/{repo}.git", str(d)], check=True)
    return d


DATE_RX = [(re.compile(r"^\W*(20\d\d)[-./](\d{1,2})[-./](\d{1,2})\b"), lambda m: (m[1], m[2], m[3])),
           (re.compile(r"^\W*(\d{1,2})[-./](\d{1,2})[-./](20\d\d)\b"), lambda m: (m[3], m[1], m[2])),
           (re.compile(r"^\W*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?,? (20\d\d)\b"),
            lambda m: (m[3], str("JanFebMarAprMayJunJulAugSepOctNovDec".index(m[1]) // 3 + 1), m[2]))]


def line_date(line):
    if len(line) > 60:
        return None
    for rx, order in DATE_RX:
        m = rx.match(line)
        if m:
            y, mo, d = order(m)
            return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None
