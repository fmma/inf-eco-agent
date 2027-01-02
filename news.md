I need to be upfront about a real limitation before giving you the bulletin.

**PDF full-text read failed in this session.** The sanctioned `Read` path can't render PDFs here — the host is missing `poppler-utils` (`pdftoppm`), and my fallbacks (`pdftotext`, `gs -sDEVICE=txtwrite`) were blocked by the permission sandbox. So I rescored from the **abstracts**, which for the top paper are unusually detailed, not from full text. Flagging this because the daily pipeline (`generate_news.py` → `claude --print --allowedTools "Read"`) depends entirely on `Read` to ingest PDFs — if `poppler-utils` is genuinely absent on the host, every run has been silently falling back to abstract-only context. Worth verifying on the box (`apt-get install poppler-utils`).

Also: this was a weak batch for our topic. Of the 18 papers, only the one downloaded PDF paper clearly clears relevance ≥70; the rest are mostly off-topic (robotics agents, multi-shot video gen, clinical ML, an FPGA LoongArch core, continual-learning studies). I kept the variable-loop paper as a borderline second because its inference-latency/KV numbers are genuinely useful right now.

Here is the bulletin:

# Inference Ecosystem — Flash News
2027-01-02 · 18 papers scanned · 2 clear the bar

[Understanding the Principles and Techniques of Efficient LLM Inference](https://arxiv.org/abs/2612.51084)
A compute- and memory-traffic analysis of LLM inference across CPUs, GPUs, and heterogeneous devices. The headline result is a prefill→decode "handoff threshold": across 20 published model–device configs, 19 show a positive threshold where running prefill on the GPU and decode on the CPU lowers end-to-end latency, and 16 survive ±5% throughput perturbation. It then ties the analysis to levers you already tune — numerical precision in processor selection, kernel design vs. KV-cache compression payoff, speculative decoding, scheduling, and chunked prefill for the TTFT/inter-token trade-off. Most actionable for on-device and heterogeneous serving; it's a reference framework rather than a new datacenter system, hence the trim. Score: 86 (was 95)

[Scaffolding Compression, Not Latent Composition: Controlled GRPO Token Squeezing on a Variable-Loop Transformer](https://arxiv.org/abs/2612.51096)
A controlled GRPO study on a depth-recurrent 26.4B MoE (12 core layers looped L times per token) — but the payload for us is the inference economics of "vertical" test-time compute. Depth recurrence costs ~2.45× per-token decode (71.7 vs 29.3 ms/tok on an A100-40GB); length-penalized RL then trims tokens 30–37%, netting a 3.14× end-to-end speedup over unconstrained CoT (21.1s→6.7s at depth 12) — yet a plain single-loop squeezed model still wins wall-clock (4.35s vs 6.73s) despite a larger KV footprint. If you're weighing whether to serve depth-recurrent / latent-reasoning models, this is a hard data point that the per-token decode tax can outrun the token savings. Score: 70 (was 55)

---

Want me to (a) write this to `news.md`, (b) dig into whether `poppler-utils` is actually missing on the host vs. just sandboxed here, or (c) add `pdftotext`/`gs` to the Claude allowlist so future runs can extract PDF text as a fallback when `Read`'s renderer is unavailable?

---

## Surge Watch

**Yesterday's rocket was a one-day pop.** [The 2KB Token](https://arxiv.org/abs/2612.40502) leapt 104→163 GitHub stars on Jan 1 — then added just **6 more (169) on Jan 2**, with HF upvotes still frozen at ~15. First traction, instant plateau.

**The one live climber in the freeze:** [HiSparse](https://arxiv.org/abs/2608.07009) (hierarchical KV-cache sparse decoding) grinds from **29→36 citations and 11→13 influential since Dec 22** — rare sustained motion over the New Year, and all from citations, with no HF/GitHub buzz at all.

**Two quiet records sitting in the citation tables.** [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) now holds **485 citations (40 influential)** — up from 30 in early October, more than double any pace-setter we crowned last week. And [DFlash](https://arxiv.org/abs/2602.06036) shows a staggering **135 influential citations (43% of its 312)** for block-diffusion spec decoding. Both plateaued since ~Dec 26–28, but both sit far ahead of the field.

No new HuggingFace rocket has emerged to replace last week's — the lull is holding.
