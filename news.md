# Inference Ecosystem — Flash News
**2026-12-11** · 309 papers scanned · top 5 for inference engineers

## [KVCC: Compiling KV Cache Optimizations into Production Inference Engines](https://arxiv.org/abs/2612.16243)
Junchen Jiang's group ships the missing layer between KV-cache research and prod: a DSL + compiler + runtime that lowers PyTorch-like KV optimizations (quantization, eviction, non-prefix reuse) into *unmodified* vLLM and SGLang through existing plugin interfaces. Across 14 methods it matches or beats hand-written integrations with 22–631× less code and zero engine-source changes, and gives previously-unintegrated methods up to 3.3× higher output throughput. Their PR study — only 8 of 50 KV-cache PRs ever merged — nails why this matters; this is the practical unlock for actually shipping KV research. Score: 94 (was 93)

## [Dual-Column Tensor Parallelism for MoE Inference](https://arxiv.org/abs/2612.16928)
DualCol TP partitions both the up- and down-projections along their output (column) dimension, preserving FC2's full contraction dimension and swapping classic TP's all-reduce for an overlappable intermediate all-gather plus a lightweight all-to-all. On 8 Blackwell GPUs under NVFP4 (HY4), the MoE layer runs up to 1.4× faster than DeepGEMM MegaMoE (EP) and 2.0× faster than classic TP, yielding up to 1.11× higher end-to-end decode throughput in vLLM. It's inherently load-balanced (no EPLB), bit-identical across GPU counts, and covers both small- and large-batch regimes with one layout — directly relevant as FP4 MoE serving moves onto Blackwell. Score: 93 (was 95)

## [BraidKV: Bandwidth-Demand-Aware KV Cache Placement for Agentic LLM Serving](https://arxiv.org/abs/2612.16196)
BraidKV reframes hierarchical KV placement: under layerwise overlap, what matters is how *fast* a request must load its KV, not how *soon* it's reused — so it splits each request's blocks across HBM/DRAM/SSD to keep loading exactly in step with prefill. Tool-aware demand prediction (tool-call type → suffix length → load budget), stall-minimizing eviction, and fully-pipelined replica-free loading cut GPU stall time up to 90.7% and improve mean TTFT 1.1–5.9× on vLLM+LMCache+Mooncake. Tellingly, it beats even Belady's oracle while serving *fewer* tokens from fast tiers — maximizing fast-tier hit rate was the wrong objective all along. Score: 92 (was 92)

## [SwiftReboot: Fast LLM Inference Engine Restart through Fine-Grained Resource Reuse](https://arxiv.org/abs/2612.16000)
Restarts are now routine (model upgrades, failures, RSI tuning loops), yet a 284B restart burns ~114s re-doing init the previous process already finished. SwiftReboot decouples resource ownership from the engine process via a residency server, so KV pools, CUDA graphs, weights, and NCCL communicators outlive restarts and get selectively reused, repaired, or rebuilt by dependency. Integrated with SGLang, it restarts 7.1–8.3× faster than the best baseline (14.6–19.7× vs native) and returns first token 6.8–8.3× sooner under reconfiguration — an underexplored lever for anyone running tight tune-eval loops. Score: 91 (was 92)

## [PipeLilt: Reducing Bubbles in Pipeline-Parallel LLM Serving](https://arxiv.org/abs/2611.36722)
As trillion-param models outgrow NVLink domains, pipeline parallelism becomes unavoidable — and PipeLilt attacks all four bubble types (stage, microbatch, memory, P/D handoff) together, showing the levers (layer partition, chunk size, draft length, admission, prefill microbatching) interact and can't be tuned in isolation. Offline partitioning plus online joint chunk/draft scheduling under TTFT/TPOT guards lifts token throughput 17.5% (up to 32.6%) co-located and 19.2% disaggregated over SOTA, on real RTX PRO 6000 + Qwen3 coding-agent traces. Meta-authored, vLLM-integrated, with under 1.6% scheduling overhead. Score: 88 (was 92)

---

## Surge Watch

**KV-cache compression just took the citation crown from speculative decoding — and DeepSeek is driving it.** [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is the single fastest-climbing paper on the board: **335 → 364 citations (influential 24 → 27) since Dec 5**, extending a tear from 244 on Nov 22. Its disaggregated cousin [Mooncake](https://arxiv.org/abs/2407.00079) quietly crossed 360 in the same stretch — **343 → 360 since Nov 30 (influential 33 → 35).** By contrast last cycle's speculative-decoding leaders (DFlash, DSpark) have gone flat.

**Looped-transformer decoding is the sleeper subfield.** Two self-speculative papers roughly doubled in ten days: [LoopSpec](https://arxiv.org/abs/2609.17184) **12 → 27 citations (influential 3 → 9)** and [WaveFront Decoding](https://arxiv.org/abs/2609.23033) **10 → 20 (influential 3 → 8)** — small absolute numbers, but the steepest acceleration ratios outside the DeepSeek orbit.

**Quick hit:** [Nemotron 3.5 Super & Lightning](https://arxiv.org/abs/2610.38095) tripled off a low base — **8 → 26 citations (influential 2 → 9) since Nov 30** — as the hybrid Mamba-Transformer line starts getting referenced.

**HF upvotes remain dead** — zero community-vote movement worth flagging again. The whole signal story is citations this cycle.
