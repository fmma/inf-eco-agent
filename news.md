# Inference Ecosystem — Flash News
**2026-12-29 · 116 papers scanned · 5 picks**

[PanoSpec: Draft-as-Prior for Communication-Efficient Speculative Decoding with KV Cache Offloading](https://arxiv.org/abs/2612.42594)
Self-speculative decoding where the quantized draft KV cache does double duty: it also acts as side information to losslessly, bit-exactly reconstruct the offloaded BF16 history during each verification pass ("Draft-as-Prior"). On untruncated LongBench v2 it lifts single-GPU decode throughput 37.5%/55.9% over the QuantSpec baseline on Qwen3-8B and Qwen2.5-7B-Instruct-1M, more than halving per-token verification traffic, with output bit-identical to full BF16 across 30/30 requests. Why care: it opens million-token local inference on a single 24 GB RTX 3090 with zero precision loss — the draft you already pay for also shrinks your verification bandwidth. Score: 91 (was 90)

[CANest: Converting a Dense LLM into a Prefix-Nested Backbone for Multi-Budget Adaptive Inference](https://arxiv.org/abs/2612.42694)
A lightweight post-training recipe that reorders FFN channels and GQA groups into one shared *prefix-nested* backbone, so a single converted model serves many compute/memory budgets via contiguous slicing. On LLaMA-3 8B it reaches 1.48×/1.74× forward throughput and cuts K/V cache to 60%/52% at the 60%/50% budgets (1.41–1.44× single-request decode at 2K–8K), beating LoRA-repaired dense-to-MoE by up to 5.2 pts while holding routing/gather overhead to 1.6% of dense latency vs 9.9% for ToMoE. Why care: structuring the active set for contiguous execution — not just shrinking it — is what turns FLOP savings into real speedups, and one backbone covering all budgets is exactly what heterogeneous-device fleets need. Score: 89 (was 90)

[HAPC: History-Aware Probe Correction for Query-Agnostic KV Cache Compression](https://arxiv.org/abs/2612.42997)
A training-free fix for query-agnostic KV compression: run five generic probe questions over the full cache first, then use their attention to correct both the per-head budget split and token scores of a base method like KVzip. Across five models (3B–12B) and four benchmarks it raises KVzip's accuracy at a 20% budget from 80.4% to 89.2% for ~10% one-time compute, with the largest gains on long contexts. Why care: shared-context multi-query serving (one doc, many questions) is everywhere and this is a cheap drop-in accuracy recovery — just note the memory win still needs a variable-per-head kernel to realize physically. Score: 86 (was 90)

[SMoE: An Algorithm-System Co-Design for Pushing MoE to the Edge via Expert Substitution](https://arxiv.org/abs/2508.18983)
A third lane for edge MoE offloading beyond prefetch/prune — *expert substitution* — swapping low-gate-score active experts for functionally similar experts already resident in GPU memory. On consumer GPUs (3080 Ti/4060 Ti/A6000) it cuts decode latency up to 48% (batch=3, Qwen2-57B) with a >60% expert cache hit rate and near-lossless accuracy across GaoKao/MMLU/GSM8K/HumanEval. Why care: it largely erases the PCIe/CPU-compute tax that dominates TPOT for offloaded MoE and composes with prefetching rather than replacing it — a clean win for big MoE on constrained hardware. Score: 86 (was 88)

[S-GAP: Saliency-Stratified Group Alignment via Permutations for Efficient LLM Prefill with N:M Activation Sparsity](https://arxiv.org/abs/2612.42805)
Names the real failure of N:M activation sparsity — "saliency collisions," where fixed groups force salient channels out — and fixes it with absorbable saliency-stratified permutations plus attention-aware scoring (HGA/QCS), shipped as an actual CUTLASS dynamic-2:4 kernel. It ranks first among sparse methods in all 24 accuracy and 12 perplexity settings across LLaMA-3, Qwen2.5-7B/14B and a Qwen3 MoE, with 1.42–1.58× measured prefill speedup on an RTX 4090. Why care: as long-context and batched serving push compute into prefill, structured-sparse prefill that actually runs on today's Tensor Cores is one of the few real levers left. Score: 85 (was 88)

---

## Surge Watch

**Speculative decoding is where the year-end citations piled up.** [DFlash](https://arxiv.org/abs/2602.06036) led the pack, leaping **257 → 312 citations (+55) between Dec 20–26**, influentials surging **110 → 135** — the block-diffusion drafting reference is now well past 300. [DSpark](https://arxiv.org/abs/2607.05147) (115 → 138, influentials **56 → 66**) and [Domino](https://arxiv.org/abs/2605.29707) (70 → 82, influentials 17 → 21) rode the same wave.

**Sparse-attention serving keeps snapping plateaus.** [MiniMax Sparse Attention](https://arxiv.org/abs/2606.13392) sat frozen at 60 citations for two weeks (Dec 5–20), then jumped to **83 (+23) by Dec 26**. [StreamingVLM](https://arxiv.org/abs/2510.09608) did the same — stuck at 145, then **145 → 174 (+29)** over the identical window, influentials 15 → 18.

**Fresh cold start:** [ReSink](https://arxiv.org/abs/2612.32186), posted Dec 24 on why retaining recurrent state breaks attention sinks in hybrid LLMs, went **0 → 81 HF upvotes in five days** (30 on Dec 25, 81 by Dec 29) — the fastest community pickup of the week.
