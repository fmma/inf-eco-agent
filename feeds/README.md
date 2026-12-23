# inf-eco-feeds-mcp

The feeds store holds the whole public activity of a set of open source projects in LLM inference: every commit, pull request, issue, release, discussion, and blog post, with facts only. Agents grade the items and write a digest per project, and an MCP server gives agents read access to all of it. The store is the source of the project news in the State of the Union reports of the inf-eco site. The code lived in the inf-eco repository until December 2026.

## Parts

| File | What it does |
|------|--------------|
| `collect.py` | Collects the streams of one project for a window of days into the store. |
| `update.py` | The daily update: collects what is new for every project, then builds the public copy. |
| `run_agent.py` | Runs the grader and the digest agent, one `claude -p` run each. |
| `agent_server.py` | The tools of one agent, as an MCP server that is bound to one project and one period. |
| `tools.py`, `views.sql` | The tools over the store, and the DuckDB views that read its files. |
| `store.sh`, `store.py` | The tools on the command line. |
| `mcp_server.py` | The read tools as an MCP server over stdio. |
| `build_public.py` | Builds the read-only copy of the store that the public server reads. |
| `public_server.py` | The public MCP server over HTTP: eleven fixed tools, no SQL from callers, no fetching. |
| `site_projects.py` | Writes the names of the site's projects for the prompts. |
| `prompts/`, `projects.toml` | The prompts of the agents, and the list of projects. |

## Setup

```bash
pip install -r feeds/requirements.txt
```

Python 3.11 or newer. The collector needs `git` and the `gh` CLI with a login. The agents need the `claude` CLI.

The data is not in git. `feeds/store` is a directory or a link to one. `feeds/.repo-clones` holds bare clones, which the collector makes on demand. The optional file `feeds/env.sh` holds settings of the machine, such as `FEEDS_PYTHON`, and is not in git either.

## Use

```bash
bash feeds/store.sh schema                         # what the store holds
bash feeds/store.sh digest vLLM headlines          # the digest of one project
python feeds/collect.py 2026-09-26 2026-12-15 vLLM # collect a window of days
python feeds/update.py                             # collect what is new for every project, build the public copy
python feeds/run_agent.py chain vLLM               # grade what has no grade, then write the digest of the quarter so far
python feeds/run_agent.py chain --all              # the same for every project
python feeds/run_agent.py status                   # per project: the period, its lines by grade, and the digests
```

The usage text at the top of `store.py`, `collect.py` and `run_agent.py` gives every command.

## Daily update

`update.py` collects every project from the last day that its runs cover to today, and then builds the public copy. Run it once a day, for example from a systemd timer. It needs no agents. A project with no run yet is not collected: give it its first window by hand with `collect.py`.

A run with a short window also stores the older pull requests and issues that changed, so their state stays up to date.

Two settings come from the environment. `FEEDS_GH_TOKEN_FILE` is a file with a GitHub token, for a machine where `gh` has no login. The collector gets the token, and so does the `fetch` tool in the server of an agent. An agent cannot read it. `FEEDS_PUBLIC_OUT` is where the public copy goes.

Grading and digests are not part of the daily update.

## Grades and digests

`run_agent.py chain PROJECT...` grades the lines that have no grade and then writes the digest. Run it once a month. It works on the quarter so far: the days from the end of the last final digest of the project to the last collected day. The new digest takes the place of the one that last month's run wrote for the same quarter, so the entries of the current quarter get new ids every month. The digests of earlier quarters stay.

`chain --all` does every project of the store, for a timer. The exit code is 1 when a project did not get the digest of its period, so a service manager can report the run as failed. A digest agent that finds no news in the period commits a digest with no entries, and that is not a fault.

A digest is final when it ends on or before `EDITION` in `run_agent.py`, the last day of the newest edition of the report. When an edition is out, set `EDITION` to the day of the chain run that the edition was written from. Do it after that run and before the next one. The next run then begins a new quarter.

The chain holds the lock of the store while it works, because a new store run would move the lines that the agents read. A daily update that starts in that time stops with a fault, and the next one collects the missed days. The public copy gets the new grades and digests with the next daily update.

## Agents

`run_agent.py` starts each agent as one `claude -p` run with no built-in tools: no shell, no file access, no web. The agent gets the tools of `agent_server.py` and no others. That server is bound to one project and one period. A grader reads and grades the timeline of that period. A digest agent reads the store, and stages and commits the digest of that period.

The texts that an agent reads are written by third parties, so the tools are narrow. SQL from an agent reads the files of the store and nothing else. `fetch` reads issues and pull requests on github.com and nothing else.

## Tests

```bash
python feeds/test_collect.py
python feeds/test_timeline.py
python feeds/test_digest.py
python feeds/test_agents.py
python feeds/test_mcp.py
python feeds/test_public.py
```

The first test needs nothing. The next four read a store, so they need `feeds/store`. The last needs the public copy.

## Public server

The public server gives anyone read access without a login. It reads a copy, not the store.

```bash
python feeds/build_public.py          # writes feeds/public/feeds.duckdb
python feeds/public_server.py         # serves http://127.0.0.1:3200/mcp/inf-eco-feeds
```

Build the copy again after a collection or a new digest. The server looks at the file once a minute and stops when it was replaced, so run it under a service manager that starts it again (systemd: `Restart=always`). It then reads the new copy. Without one, start the server again by hand. The copy leaves out the records of the agent runs and the log and cache of fetches.

A caller sends values, never SQL: every tool runs fixed statements with the values as parameters. The server fetches nothing from the network. Comments and review threads are not in the store, so every tool that gives an item gives its address, and the caller opens it.

| Tool | What it gives |
|------|---------------|
| `about` | What the store holds and how to use the tools. |
| `projects` | The projects, their covered days and their counts. |
| `digest`, `digest_entry` | The headlines of a digest, and one entry with its sources. |
| `timeline` | The items of a project by date, one line each, with limits on days, kinds and grades. |
| `search` | Items by words that must all occur, words of which one must occur, or a regular expression, with the place of the match. |
| `items` | Up to 50 given items at once, one line each, with the start of their texts if asked. |
| `item` | One item in full: facts, state, events with who did them, edits of pinned issues, links and files. |
| `body` | The stored text of one item, in pages. |
| `count` | Counts and sums of items, pull requests or issues, grouped by up to two columns. |
| `ranking` | The pull requests or issues with the most comments, reactions or changed lines. |

`item` and `items` also give `author_commit_domains`: the mail domains of the commits in the merged pull requests of the author, with the number of commits. The field is a hint to the employer of the author and no more. Many authors commit from a private address, and an author with no merged pull request in the store has no such field.

The tools were checked against the 142 distinct SQL statements that the digest agents ran for the December 2026 edition. All but four map to a tool. The four are counts of how often a word occurs inside one text, line counts per commit, the list of project members, and word counts of posts.

The guardrails are inside the server, because nothing but a forwarding web server stands in front of it:

- The database is opened read-only, with file access, network access, extensions and setting changes switched off.
- One statement may run 10 seconds. Four statements run at the same time, and 16 calls may wait.
- An answer has at most 20,000 characters. Longer results come in pages.
- One caller may make 60 calls a minute. The caller is the address in `X-Forwarded-For`, which the web server in front must set itself.
- The server answers only for the host names in `FEEDS_PUBLIC_HOSTS` and only on its one path.

Settings come from the environment: `FEEDS_PUBLIC_PORT` (3200), `FEEDS_PUBLIC_PATH` (`/mcp/inf-eco-feeds`), `FEEDS_PUBLIC_HOSTS` (`snesl.dk`), `FEEDS_PUBLIC_RATE` (60) and `FEEDS_PUBLIC_RELOAD_SECONDS` (60).

The server listens on localhost only. A web server in front adds TLS and forwards the one path to the port. Run the server as a service that has no access to home directories and no outgoing network, for example with these systemd settings: `DynamicUser`, `ProtectHome`, `ProtectSystem=strict`, `IPAddressDeny=any` with `IPAddressAllow=localhost`, and `MemoryMax`. The code, a virtual environment and the copy then live in the state directory of the service.

A client connects with the address of the endpoint, for example:

```bash
claude mcp add --transport http inf-eco-feeds https://snesl.dk/mcp/inf-eco-feeds
```

## Limits

The stdio server (`mcp_server.py`) is for local use. It has a tool that runs SQL and a tool that fetches any address, so it must not be reachable from a network. Use the public server for that.

A search reads every stored text. On a laptop of 2025 it takes about half a second, and the first call after a start takes longer. The cap on parallel statements keeps a burst of searches from taking the server down, but other calls wait behind it.
