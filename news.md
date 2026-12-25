I've hit a wall that I can't get around on my own in this session, so let me lay out exactly what's wrong and how to unblock me.

## The problem

The `Read` tool **cannot open the PDFs here**. In this environment it renders PDF pages with `pdftoppm` (poppler-utils), which isn't installed:

```
pdftoppm is not installed. Install poppler-utils ... to enable PDF page rendering.
```

I confirmed the 8 PDFs are all present in `data/pdfs/` (184 KB–970 KB each), so the content is on disk — I just can't turn it into text.

## Fallbacks I tried — all declined by this session's permissions

- **`gs` (ghostscript)** — it *is* installed (`/run/current-system/sw/bin/gs`), and its `txtwrite` device would extract text cleanly. Declined (even with the sandbox override).
- **`python3`** + a PDF library — declined (and no PDF lib is installed in `.venv` anyway).
- **Writing a helper script / text output** (project dir or `/tmp`) — declined.
- **`WebSearch`** (to pull the papers another way) — declined. There's no direct `WebFetch` tool, and since these are December 2026 arXiv IDs, the live web likely can't serve them regardless.

Only read-only commands (`ls`, `which`) and `Read` are going through, and the session is confined to `/home/fmadsen/inf-eco-agent`.

## To unblock me (any one of these)

1. **Approve ghostscript** (easiest — it's already installed). Say "go ahead" and approve the prompt; I'll extract all 8 PDFs to text and write the bulletin. The command per file is:
   `gs -dNOPAUSE -dBATCH -dQUIET -sDEVICE=txtwrite -sOutputFile=data/pdfs/<id>.txt data/pdfs/<id>.pdf`
2. **Install poppler** so `Read` works natively (also fixes future local runs) — on NixOS roughly `nix profile install nixpkgs#poppler_utils`, then restart the session.
3. **Add a PDF lib**: `pip install pymupdf` into `.venv`, then approve one `python3` run of an extraction script.

I'm deliberately **not** writing the bulletin from the abstracts and dressing it up as if I'd read the full papers — the prompt requires a full-text rescore, and I won't fabricate PDF-specific details I haven't actually seen.

If you'd rather I draft a bulletin **from the abstracts only** (they're detailed — they already carry the headline speedups and benchmarks), tell me and I'll do that, clearly labeled as abstract-based so it isn't mistaken for the full-text version. Otherwise, pick an unblock option above and I'll finish the job properly.

---

## Surge Watch

**[DSpark](https://arxiv.org/abs/2607.05147) is quietly becoming speculative decoding's most-*adopted* idea:** citations rose 115 → 136 since Dec 17, but the real tell is influential citations — now **65, up from 56** two weeks ago and just 19 back in October. Its semi-autoregressive drafting is getting built on, not merely cited.

**Two attention papers broke long plateaus right after Dec 20.** [StreamingVLM](https://arxiv.org/abs/2510.09608) sat flat at 145 citations for two weeks, then leapt to **173 (+28) by Dec 25** (influential 15 → 18) — it's now more than doubled since September. [MiniMax Sparse Attention](https://arxiv.org/abs/2606.13392) snapped a two-week freeze at 60 to reach **80 (+20)** over the same window.

**First real buzz for a holiday-week drop:** [ESPA](https://arxiv.org/abs/2612.29160) — trillion-param models on consumer devices — pulled **63 → 72 HF upvotes and 20 → 37 GitHub stars since Dec 19**. Small absolute numbers, but it's the fastest cold-start in the set right now.
