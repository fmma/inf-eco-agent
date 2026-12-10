I've hit a real blocker that I should surface rather than work around silently or fake my way past.

## The problem: this host can't read PDFs

The news-generation step is supposed to read the paper PDFs via the `Read` tool (that's how `generate_news.py` invokes `claude --allowedTools "Read"`). But on this host **`Read` cannot parse PDFs** — its rendering backend `pdftoppm` (from `poppler-utils`) isn't installed:

```
pdftoppm is not installed. Install poppler-utils ... to enable PDF page rendering.
```

This almost certainly means the **production news step is currently broken/degraded** on this host — whenever `scan.sh` reaches `generate_news.py`, the `Read`-only Claude invocation can't open any of the downloaded PDFs. Worth checking whether recent `news.md` bulletins were actually written from full text or silently fell back to abstracts.

I tried the obvious workarounds and each needs a permission grant I don't have in this session:
- `gs` (ghostscript — it *is* installed) extracting text to stdout → "requires approval"
- writing a small `python3 -I` extractor script → write denied
- `python3 -c`, `pip list`, `mkdir` outside the repo → all need approval

I won't generate a bulletin from the abstracts alone and present it as if I'd read the papers — the prompt explicitly requires rescoring from full text, and faking that would put fabricated analysis into `news.md` and onto Discord.

## How I can proceed right now

Pick one and I'll finish the bulletin:

1. **Approve ghostscript extraction** (no file writes, reads each PDF → stdout):
   ```
   gs -q -dSAFER -dNOPAUSE -dBATCH -sDEVICE=txtwrite -sOutputFile=- data/pdfs/<id>.pdf
   ```
   I'll run it for all 8 PDFs, read the text, rescore, and write the bulletin.

2. **Install `poppler-utils`** so `Read` works as designed (and fixes production). On this NixOS box the durable fix is adding `poppler_utils` to system packages in `fmma/nixos-webserver:configuration.nix` — the same config that defines the timer. A quick `nix shell nixpkgs#poppler_utils` would unblock just this run if you'd rather.

## Recommendation

Do **both**: approve option 1 so I can produce today's bulletin now, and add `poppler_utils` to the NixOS config so the scheduled `generate_news.py` stops failing to read PDFs going forward.

Want me to go ahead with the ghostscript extraction?

---

## Surge Watch

**Speculative decoding is the citation battleground right now.** [DFlash](https://arxiv.org/abs/2602.06036) blew past 250 — **235 → 258 citations, influential 98 → 111** since Nov 30, one of the steepest influential-citation ratios on the board (~43%). [DSpark](https://arxiv.org/abs/2607.05147) cleared the century in the same window: **99 → 115 citations, influential 49 → 56.** Both are diffusion/semi-AR drafters — the subfield is compounding fastest of anything tracked.

**Mamba-3 crossed 150.** [Mamba-3](https://arxiv.org/abs/2603.15569) ran **149 → 162 citations (influential 28 → 34)** since Nov 30 and is still refreshing through Dec 10 — the SSM line keeps accruing toward canonical.

**An old router catches a second wind:** [A Unified Approach to Routing and Cascading](https://arxiv.org/abs/2410.10347), a 2024 paper, jumped **129 → 146 citations in ten days** — and +3 on the Dec 10 tick alone, so it's still climbing. Worth a look next cycle.

**Meanwhile HF is flat:** upvote counts are stagnant-to-down across nearly every paper this cycle — all the real movement is in citations, not community votes.
