All eight PDFs read in full. Rescoring against full text, the standouts shift: DLeap climbs (lossless, vLLM-native, frontier-MoE scale), while C3P and Tangra ease off their abstract-era 95s (modest single-digit prefill gains; AFD-specific). FaP (no speed/kernel, stat.ML) and PanAgretti (simulated future hardware) drop below the others for working inference engineers. Here is the bulletin.

# Inference Ecosystem — Flash News
**2027-01-01 · 309 new papers scanned · 5 picks**

Speculative decoding and MoE/AFD serving own today's crop — plus one empirical bug-hunt every stack maintainer should read.

[DLeap: Scaling Parallel Speculative Decoding via Conditional Context Retrieval](https://arxiv.org/abs/2612.49871)
Reframes block-parallel drafting as candidate recall followed by a parallel Conditional Refinement Layer that re-queries cached context, recovering the inter-token causality that independent-position drafters lose at depth. Lossless and vLLM-native, it hits 5.04× mean speedup (peak 7.44× on HumanEval) on Qwen3-8B and scales to the 196B-MoE Step-3.7-Flash, while a calibrated "Null Candidate" probe lifts high-concurrency throughput up to 27%. Drafting latency stays flat from Block 8 to Block 16 — the cleanest spec-decode scaling story this quarter. Score: 93 (was 90)

[Tangra: Adaptive Bidirectional Activation Compression for Attention–FFN Disaggregated MoE Serving](https://arxiv.org/abs/2612.50965)
Compresses the activations shuttled between attention and FFN pools with a bidirectional "Riptide" codec (Hadamard folded into FFN weights) plus an online step-bucketed rate controller spanning 16/16→6/6 modes. Fixed 6-bit cuts median TPOT up to 2.2× and lifts output-token throughput up to 2.03× over BF16, beating DeepEP's forward-only FP8 by 1.42–1.76× on TPOT. If you run attention-FFN disaggregation, this is the activation-bandwidth win to watch. Score: 93 (was 95)

[Cache Complete Cone Prefill: Exact, Training-Free Prefill Acceleration for Local-Attention Decoders](https://arxiv.org/abs/2612.50232)
A training- and calibration-free, *exact* prefill accelerator for sliding-window/local-attention decoders that traces the dependency "cone" backward from the logits and computes only what the continuation needs. Drops into vLLM for up to +10.8% throughput at 32K tokens and 1.05–1.14× over a final-layer-slicing FA2 baseline, widening with context and expert count (6.3s saved per 256K-token 256-expert MoE prompt). Exactness plus zero retraining makes it a low-risk patch for long-context serving. Score: 92 (was 95)

[Timetable: Efficiency-Context Scheduling for LLM Agent Serving](https://arxiv.org/abs/2612.49771)
Introduces "efficiency context" — a shadow context that uses the served model itself to predict action/pause durations, feeding cache-aware defer-or-evict scheduling that cuts duration-weighted ordering inversions 1.9–4.3×. On vLLM it delivers up to 2.1× the throughput of the best baseline (InferCept/Continuum/ThunderAgent) and 2× to >10× lower p90 time-to-first-response, in ~8K lines of Python. Duration-aware agent scheduling is a lever few systems pull — expect copycats. Score: 92 (was 92)

[Beyond the Kernel: An Empirical Study of Sliding-Window Attention Defects Across Inference Stacks](https://arxiv.org/abs/2612.49167)
An empirical autopsy of sliding-window attention across 7 inference stacks: 3,171 issues triaged to 636 verified defects, of which only 9% live in attention kernels — 45% are KV-cache management, 27% glue code, and 39% fail *silently*. It confirms and upstream-fixes a silent SGLang Triton decode off-by-one (one key short), measurable on gpt-oss at W=128. Not a new method, but mandatory reading if you maintain or trust a local-attention serving path. Score: 90 (was 92)

---

## Surge Watch

**Last week's rocket fizzled.** [ReSink](https://arxiv.org/abs/2612.32186) went near-vertical on HF — 30→81 upvotes (Dec 25–29) — then stalled, adding just **5 more to reach 86 by Jan 1**. No new paper is accelerating on HuggingFace to replace it; the New Year lull is real.

**GitHub is where the motion went.** [The 2KB Token](https://arxiv.org/abs/2612.40502), a cross-layer shared-KV-cache design, sat flat since its Dec 29 debut then **jumped 104→163 stars in a single day on Jan 1** — its first real traction.

**A quieter on-device climber.** [ESPA](https://arxiv.org/abs/2612.29160) (trillion-param models on consumer devices) is compounding where WorkX stalled: **63→78 HF upvotes and 20→64 stars since Dec 19**, steady rather than spiky.

**Year-turn citation batch crowned the classics.** [REAP](https://arxiv.org/abs/2510.13999) (100) and [Gated DeltaNet-2](https://arxiv.org/abs/2605.22791) (103) both cleared **100 citations on Jan 1**, while December's pace-setters [FlashAttention-4](https://arxiv.org/abs/2603.05451) (158) and [Mamba-3](https://arxiv.org/abs/2603.15569) (178) have gone flat since Dec 21.
