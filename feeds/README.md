# inf-eco-feeds-mcp

The feeds store holds the whole public activity of a set of open source projects in LLM inference: every commit, pull request, issue, release, discussion, and blog post, with facts only. Agents grade the items and write a digest per project, and an MCP server gives agents read access to all of it. The store is the source of the project news in the State of the Union reports of the inf-eco site. The code lived in the inf-eco repository until December 2026.

## Parts

| File | What it does |
|------|--------------|
| `collect.py` | Collects the streams of one project for a window of days into the store. |
| `run_agent.py` | Runs the grader and the digest agent, one `claude -p` run each. |
| `tools.py`, `views.sql` | The tools over the store, and the DuckDB views that read its files. |
| `store.sh`, `store.py` | The tools on the command line. |
| `mcp_server.py` | The read tools as an MCP server over stdio. |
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
python feeds/run_agent.py chain vLLM               # grade what has no grade, then write the digest
python feeds/run_agent.py status                   # lines, grades and digest entries per project
```

The usage text at the top of `store.py`, `collect.py` and `run_agent.py` gives every command.

## Tests

```bash
python feeds/test_digest.py
python feeds/test_mcp.py
```

Both tests read a store, so they need `feeds/store`.

## Limits

The MCP server is for local use. It has a tool that runs SQL and a tool that fetches any address, so it must not be reachable from a network as it is.
