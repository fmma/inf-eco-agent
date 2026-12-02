I've now confirmed the situation conclusively, so let me stop probing and report.

**I could not read the PDFs** — the `Read` tool renders PDF pages to images and needs `poppler-utils` (`pdftoppm`), which isn't installed on this host (`which` finds only `gs`). Every workaround — Ghostscript `txtwrite`, `python3`, and `WebFetch` — was auto-denied by this session's permission sandbox, and file access is confined to the repo. So I can't honestly do the full-text rescore the prompt asks for. I won't fabricate one.

Here's what I *can* responsibly give you — a bulletin built from the (detailed) abstracts, with the original scores, clearly labeled:

---

# Inference Ecosystem — Flash News — 2026-12-02
*594 new papers scanned. ⚠️ Abstract-based draft: full-text PDFs were unreadable (poppler missing on host), so these are the original abstract scores, **not** full-text rescores.*

**[Superfluid: Local AI Server for Distributed LLM Inference](https://arxiv.org/abs/2611.17753)**
Apache-2.0 server that fuses a fleet of heterogeneous local machines behind one API, with a scheduler that jumps interactive requests ahead of agent work. On an M5 Pro, a chat sent while 8 agents run gets first-token in **1.5 s vs 291–612 s** on llama-server/Ollama/MLX; across 12 Mac Studio M3 Ultras it sustains **10,656 tok/s** over 38,563 requests with live join/fail tolerance. Matters now: on-device + multi-agent serving is exploding and this is a deployable, fault-tolerant alternative to one-model-per-box. Score: 95 (abstract-only).

**[SpecRouter: Reusable Payoff Prediction for Cost-Aware Speculative Decoding](https://arxiv.org/abs/2612.00644)**
A 0.58M-param predictor (ReFit) reads the target's hidden state to pick, per step, the cheapest drafter (context-copy, n-gram, draft model, tree) priced by a hardware-calibrated cost model. **2.75× on Llama-3.1-8B, 2.95× on Qwen3-8B**, beating the best fixed drafter EAGLE-3 by ~27–30%, holding across A40/H200 at batch 1–16 with no retraining. "Which drafter, when" is exactly the vLLM/SGLang knob teams can't tune by hand. Score: 92 (abstract-only).

**[Native Compressed Attention: Trainable Attention with Non-Uniform KV Compression](https://arxiv.org/abs/2612.00550)**
Fine-tunes existing models (0.2–1.4% extra params, 2k steps) to attend over a chunk-compressed KV cache, keeping important tokens as per-head anchors and merging the rest. At **4–8× compression** it matches the uncompressed model across three different 4B architectures; **up to 3.5× throughput** at 4× on Qwen3.5-4B under static batching. A trainable path that beats training-free KV compressors on the binding long-context constraint. Score: 92 (abstract-only).

**[IndexServe: Disaggregating the Indexer as a Service for Sparse-Attention Serving](https://arxiv.org/abs/2611.41127)**
Key insight: sparse-attention indexers need no model weights, so pool their HBM + selection compute into a shared service (PagedIndex, length-aware scheduling, device-to-device comms), freeing engine HBM for bigger batches. Peak output throughput **2.46–10.35× vs vLLM/SGLang/ECHO** on DeepSeek-V3.2 and GLM-5.1 (Ascend A3). As DeepSeek-style sparse attention goes mainstream, the indexer's index state is the next bottleneck — this removes it. Score: 92 (abstract-only).

**[Activation-Aware Balancing of Fused CPU/GPU Expert Execution (HeteroMoE)](https://arxiv.org/abs/2611.40668)**
Roofline-based scheduler that picks the CPU↔GPU expert partition *per MoE call* from the live activation pattern + GPU cache state, instead of summing fixed per-expert costs (which over-transfers to GPU). End-to-end **1.45–4.40× on DeepSeek-R1**, 1.51–3.70× on Kimi-K2 (H100); 1.16–3.86× on A6000. This is how you run frontier MoE that doesn't fit in GPU memory on commodity hardware. Score: 92 (abstract-only).

---

### Why the pipeline is broken here, and how to fix it

This affects production, not just this run: `generate_news.py` → `claude --print --allowedTools "Read"` will hit the **same** poppler failure on this host, so full-text news generation can't work until one of these lands:

1. **Quick fix** — install poppler on the host. NixOS detected (`/run/current-system/sw/bin/gs`), so add `pkgs.poppler_utils` to the service/system packages in `configuration.nix` and rebuild. Caveat: the Read tool then renders 8× ~12-page PDFs as *images* — heavy on tokens and latency.
2. **Better fix (recommended)** — stop depending on the Read tool's image rendering. `gs` is already installed and already used by `compress_pdf()`; extract text directly in `generate_news.py` with `gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=txtwrite -sOutputFile=- <pdf>` (or add `pymupdf`) and inject the text into the prompt. No new dependency, no image tokens, works headless, and drops the `--allowedTools "Read"` requirement entirely.

I can implement option 2 (and keep Read as a fallback) if you re-run me with write access. Alternatively, if you approve `gs`/`python3`/`WebFetch` for this session, I'll read the actual PDFs and redo this as a proper full-text rescore.

---

## Surge Watch

**DeepSeek-V4.1-Flash detonates.** [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) (KV-cache compression, relevance 95) ran 244 → 304 citations and 12 → 22 influential in a *single* Dec 1 → Dec 2 refresh — a +60 one-day jump past 300, the sharpest move in the whole cohort, now closing on Mooncake (343).

**A looped-model cluster just lit up.** On that same Dec 2 refresh, three looped-transformer inference papers moved together: [LoopSpec](https://arxiv.org/abs/2609.17184) 12 → 20 citations (influential 3 → 6), [WaveFront Decoding](https://arxiv.org/abs/2609.23033) 10 → 16 (3 → 6), and [FlashLoop](https://arxiv.org/abs/2609.29812) 12 → 17. Looped-LM efficiency is starting to self-cite into a cluster the way spec-dec did a month ago — the one to watch next.

**Milestones, and a stall.** [dLLM-Cache](https://arxiv.org/abs/2506.06295) crossed 200 citations (194 → 202, Nov 29), and the kernel/SSM lines kept climbing — [FlashAttention-4](https://arxiv.org/abs/2603.05451) to 126 and [Mamba-3](https://arxiv.org/abs/2603.15569) to 149 on Nov 30. But [DFlash](https://arxiv.org/abs/2602.06036) stalled at exactly 98 influential since Nov 29 — still one short of the 100 we teased last time.
