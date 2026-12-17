All 8 PDFs read. Based on the full texts, here is my rescoring and the flash-news bulletin.

# Inference Ecosystem — Flash News
### 2026-12-17 · Top 5 of 274 new papers scanned

KV cache is the bottleneck everywhere this batch — eviction, capacity, sparsity, and placement — with agentic workloads and frontier MoE serving driving nearly all of it.

[Rethinking KV Cache Eviction for Agentic LLM Serving](https://arxiv.org/abs/2611.00391)
Penelope flips eviction on its head: instead of dropping recent tokens, it evicts from the *beginning* of private history and retains the cached suffix, since later tokens cost more to recompute under causal attention. Co-designed with phantom-request recomputation and a unified GPU–CPU cache on SGLang, it cuts mean TTFT up to 60% (76% two-tier) and JCT up to 37% on real Claude Code / FreeInference traces with Qwen3-8B/32B/235B — bit-identical output. The most directly deployable agentic-serving win here. Score: 96 (was 96)

[PD Next: Reconciling Prefill and Decode for High-Goodput Sparse-Attention MoE Serving](https://arxiv.org/abs/2612.26609)
For long-context agentic MoE, effective KV *capacity* — not FLOPs — is the wall. PD Next adds a global unified KV pool with sparse access plus kernel-unmodified preemptive expert sharing at the CUDA-Graph boundary, backed by a capacity-inversion phase-transition law. On GLM-5.3 744B it beats cache-aware 1P1D by 1.73× on AgentX; DeepSeek-V4-Pro 1.6T hits 5.77× over DP8+EP8 at ≤20ms TPOT. Score: 95 (was 95)

[CP-KV Sharding: Breaking the KV Capacity Wall in Context Parallelism](https://arxiv.org/abs/2612.26616)
Native context parallelism replicates the KV cache Ncp× — a brutal capacity tax. CP-KV shards MLA latent KV, DSA index_k, and MTP draft states under one B=16 page-orthogonal map, recovering 6.68× HBM (TP8+CP8) while composing with pipeline parallelism and HiCache. On 256K–512K NIAH it cuts L1 TTFT 2.28–2.43× vs SGLang LAYER-SPLIT and lifts SLA multi-turn concurrency 3.5×. Score: 94 (was 95)

[RetroInferV2: A Faster and More Accurate Sparse Attention Engine](https://arxiv.org/abs/2612.25912)
Microsoft's training-free sparse-attention engine gains a second-order Taylor correction (diagonal cluster variance) that closes the accuracy gap to full attention by 31.8% on RULER, plus a GPU-side CLOCK kernel and a fused sparse-attention kernel that cut attention latency up to 81.7%. Net: 30–67% higher decode throughput than RetroInfer and 6.4× over FlashAttention on Llama/Qwen — and the code is already public. Score: 94 (was 92)

[Zero Entropy Speculative Decoding](https://arxiv.org/abs/2612.25280)
Stanford (Ré, Liang) fix the random seed to make the target rollout deterministic, then speculate against it: exact ZE reaches 1.15× throughput while monotonicity-relaxed MZE hits 1.32× end-to-end within 0.85pp accuracy, lifting acceptance length from 3.56 to 5.79. A genuinely novel angle on spec decoding — gains over strong drafters are modest today, but the framing has real legs. Score: 90 (was 95)

---

## Surge Watch

**[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is about to break 400** — **389 → 398 citations Dec 16–17, influential 31 → 32** — still the set's fastest mover and now ~28 clear of [Mooncake](https://arxiv.org/abs/2407.00079) (370). The KV-compression paper everyone is building on.

**New surge: [Gated DeltaNet-2](https://arxiv.org/abs/2605.22791) jumped 62 → 82 citations since Dec 11 (influential 12 → 16)** — NVIDIA's linear-attention follow-up is suddenly getting picked up fast.

**[HiSparse](https://arxiv.org/abs/2608.07009) is compounding quietly — 19 → 27 citations since Dec 9, influential 7 → 10** — hierarchical-KV sparse decoding building steady traction.

**[REAP the Experts](https://arxiv.org/abs/2510.13999) keeps climbing with a rare ~48% influential ratio — 77 → 87 in a week, influential 36 → 42** — MoE pruning people actually build on, not just cite.

**Last week's star cooled:** [HERMES](https://arxiv.org/abs/2601.14724) ran 54 → 83 through Dec 16 but added just 2 (→85) since, influential flat at 15 — the streaming-video KV burst has plateaued.
