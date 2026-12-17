# Inference Ecosystem Paper Scanner

This repo is an automated agent that discovers new arXiv papers about LLM inference systems.

## How it works

### Pipeline (scan.sh)

1. `src/fetch_papers.py` queries arXiv for recent papers, skipping IDs already in `data/papers/`. Lookback window is adaptive: based on last `scored_date` + 1-day overlap, minimum 3 days.
2. If new papers found: Claude Code (`claude --print`) scores each paper 0–100 for relevance **and** 0–100 for predicted hype.
3. `src/merge_papers.py` merges scores into `data/papers/`.
4. `src/fetch_hype_signals.py` queries Semantic Scholar and HuggingFace for external signals (citations, upvotes, GitHub stars) on all relevant papers.
5. `src/rescore_hype.py` appends today's signals to `hype_signal_history` (rolling window of 30 entries). Does **not** overwrite Claude's predicted `hype`/`hype_justification`.
6. `src/build_hype_prompt.py` builds a prompt with the signal timelines of the papers whose signals grew the most, cut at a fixed size (`MAX_PAPERS_CHARS`). Claude analyzes trends and decides what's noteworthy (or outputs `NO_HYPE`).
7. If new papers: `src/generate_news.py` downloads PDFs for top papers, invokes Claude with `--allowedTools "Read"` to read them, qualitatively rescores relevance, and generates flash news.
8. Surge Watch section is always appended to `news.md` — Claude's hype analysis if noteworthy, or a "nothing to report" message.
9. `scan.sh` commits, pushes, and posts `news.md` to Discord via OpenClaw.

### Error handling

- `set -eo pipefail` catches all failures including in pipelines.
- ERR trap distinguishes no-internet (silent exit for systemd retry) from real errors (Discord notification with exit code, line number, and journalctl command).

### Scheduling

- systemd user timer (`inf-eco-scan.timer`) fires daily at 05:00 local time (03:00 UTC in summer) with `Persistent=true` (catches up after sleep/shutdown). This runs a few hours after arXiv's 00:00 UTC announcement, clear of the immediate post-announcement traffic spike that triggers 429s. The timer is defined in `fmma/nixos-webserver:configuration.nix`, not in this repo.
- One systemd-level attempt per day; no service-level retries (the arxiv client itself retries 429s twice — see "arXiv rate limits" below).
- Discord notifications via OpenClaw (`DISCORD_CHANNEL` env var in the service).

### Deployment

The agent runs on a remote host at `~/inf-eco-agent`. Its SSH alias is not in the repository; `deploy.sh` reads it from `DEPLOY_HOST`, set in the local gitignored `.env`. Code is deployed via git, not rsync.

- `scan.sh` runs `git pull --rebase` at startup, so the host always gets the latest code before each scan.
- `deploy.sh` triggers a `git pull --ff-only` on the host for immediate deploys. It refuses to run if the local repo has uncommitted or unpushed changes.
- To deploy: commit and push changes, then run `bash deploy.sh`. Or just push and let the next scheduled scan pick it up.
- If a previous scan crashed mid-run, `git checkout -- .` at the top of `scan.sh` discards uncommitted changes. Unpushed commits (scored data) are preserved via rebase.

Avoid rsyncing files to the host. It creates unstaged changes that break `git pull --rebase`.

Secrets live in `~/inf-eco-agent/.env` on the host (gitignored, mode 600), which `scan.sh` sources when present. It holds `CLAUDE_CODE_OAUTH_TOKEN`, a one-year token from `claude setup-token` that bills the Claude subscription. The browser login (`claude auth login`) reaches a time limit that use does not extend, so the scan must not depend on it.

### Harvesting from arXiv

The fetch step uses arXiv's **OAI-PMH** endpoint (`https://export.arxiv.org/oai2`), not the relevance-search API (`/api/query`). The search API turned out to be too fragile for bulk harvesting — 429s and 503s under any pagination pattern, even with curl, custom UA, and 5-minute spacing. OAI-PMH is the interface arXiv built for exactly this use case: documented 1-request-per-4-seconds rate limit, server-side `from`/`until` date filtering, resumption tokens for paging through bounded sets. We pass `set=cs` to scope to all CS records and filter categories + keywords client-side. Bulk requests via `curl(1)` (kept from the prior search-API attempt) with a descriptive User-Agent. Non-2xx and OAI `<error>` responses propagate as exceptions — scan.sh's ERR trap decides how to react.

## Key files

- `config.json` — Topic definition, arXiv categories, keywords, scoring threshold (0–100)
- `src/fetch_papers.py` — Fetches papers from arXiv, deduplicates, adaptive lookback window
- `src/merge_papers.py` — Merges Claude's scores (relevance + hype) into the paper database
- `src/fetch_hype_signals.py` — Queries Semantic Scholar + HuggingFace for external hype signals
- `src/rescore_hype.py` — Appends today's signals to `hype_signal_history` (rolling window of 30), keeps `hype_signals` as latest snapshot
- `src/build_hype_prompt.py` — Builds a size-capped prompt with the signal timelines of the fastest-growing papers for Claude to analyze trends
- `src/generate_news.py` — Downloads PDFs, rescores relevance via Claude (`--allowedTools "Read"`), generates flash news
- `src/parse_scores.py` — Shared helper: strips markdown fences, parses and validates score JSON
- `tests/` — Unit tests, run with `python3 -m unittest discover -s tests`
- `feeds/` — inf-eco-feeds-mcp, a separate tool: a store of project feeds with a grader, a digest agent and an MCP server. The scan does not use it. See `feeds/README.md`. Its data is not in git (`feeds/store`)
- `score-prompt.md` — The prompt used when invoking Claude Code for scoring (JSON output only)
- `news-prompt.md` — The prompt used for PDF rescore + news generation
- `surge-prompt.md` — The prompt used for "Surge Watch" — Claude analyzes signal timelines and decides what's noteworthy
- `scan.sh` — Entry point that orchestrates the full pipeline
- `src/papers_store.py` — Loads and saves the paper database; every script goes through it
- `data/papers/<YYYY-MM>.json` — Source of truth: all scored papers across runs, one file per publication month (GitHub rejects a file over 100 MB)
- `news.md` — Generated output: flash-news bulletin posted to Discord (always includes Surge Watch section)
