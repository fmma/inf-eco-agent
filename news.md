All 8 PDFs read. After rescoring on full-text contribution, novelty, and practical impact for inference engineers, here is the bulletin (top 5 by rescored relevance):

# Inference Ecosystem — Flash News
**2026-12-01 · 5 papers from 533 scanned**

Long-context attention kernels and speculative decoding dominate this batch, with a sharp tilt toward unified prefill+decode layouts and agentic serving.

### [ZenMargin: Margin-Refined Two-Limb FP4 Attention for Long-Context Language Models](https://arxiv.org/abs/2611.39144)
Splits every KV pair into two nested NVFP4 "limbs" under a shared scale and uses an online logit-margin gate to refine only the 1–5% of near-peak blocks — eliminating the FP16 backup that crippled prior selective-FP4 schemes like ThriftAttention. On an RTX 5090 it hits 867–967 TFLOPS (4.0–4.4× FlashAttention-2, 1.5–1.6× SageAttention2++), cuts KV memory 44% below BF16, and lifts 32-layer serving 2.1–2.9× over FlashInfer BF16 while matching BF16 on full 13-task RULER and LongBench. The single layout serving both prefill and decode with zero repacking is the real systems win, and the kernels are open-sourced. Score: 95 (was 95)

### [SplitVerify: CPU-GPU Speculative Verification for Exact Long-Context Decoding](https://arxiv.org/abs/2611.39543)
When the KV cache is offloaded to host memory, SplitVerify runs part of each verification layer's attention on CPU cores (which read DRAM 6–12× faster than PCIe can move it) and streams the rest to the GPU, merging the two exactly via log-sum-exp with a runtime cost model balancing the split. It decodes up to 2.5× faster than SpecStream and 4.3× faster than TriForce at 128K context while matching full-KV RULER accuracy. The insight — speculative verification's γ+1 query rows make CPU attention compute-efficient, not memory-bound — is clean and exact; caveats are that it needs otherwise-idle host cores and a second NUMA-sharded cache copy. Score: 94 (was 96)

### [Parallel-Parallel Speculative Decoding](https://arxiv.org/abs/2611.37439)
PaPaSpec runs a tightly latent-conditioned parallel drafter (DFlash-style) *concurrently* with verification via prefix-and-depth-causal conditioning that reads only target latents computed so far, hiding drafting latency entirely — then spends the freed budget looping intermediate drafter layers to grow acceptance length at constant parameter count. It reaches 3.44–5.98× over autoregressive decoding (19–31% over DFlash, 9–18% over D-PACE) on H100s, with gains carrying to vLLM single- and multi-batch serving. A real step toward the emerging drafting-accelerator era (Groq LPX, d-Matrix), though today it leans on a second GPU for the drafter. Score: 91 (was 92)

### [WEAVE: Compressing State Changes Along Native Evolution in Linear Attention LLMs](https://arxiv.org/abs/2611.36893)
Hybrid linear-attention models (Qwen3.5-35B, Kimi-Linear-48B) swap KV growth for fixed-size recurrent states, but agentic prefix reuse turns those states into an expensive checkpoint store. WEAVE encodes low-rank state *changes* from a shared anchor using the recurrence's own structured updates — no dense SVD — hitting 4.26× compression (beating INT4 quality) and, wired into vLLM's prefix cache, up to 6.96× lower TTFT and 3.14× higher goodput under memory pressure. Training-free, fused Triton kernels, under 3.5% interference: the right primitive for serving the new wave of hybrid models. Score: 91 (was 90)

### [JS²: Joint Scheduling and Speculative Decoding for Efficient Agentic LLM Inference](https://arxiv.org/abs/2611.38629)
JS² jointly schedules agent tasks and toggles speculative decoding at iteration granularity, exploiting that prioritizing tasks with fewer remaining LLM calls shortens high-batch periods and reopens SD's beneficial regime. Separate CUDA graphs for native-SD and non-SD paths cut disabled-SD overhead from 4.9–34.9% down to 0.6–3.7%, yielding up to 2.10× lower average JCT on vLLM and SGLang across three LLMs and two real traces. Pragmatic, orthogonal to existing adaptive-SD policies, and the code is released. Score: 89 (was 93)

---

## Surge Watch

**Speculative decoding is the third line compounding on the citation graph.** After the attention-kernel and SSM drops, spec-dec is now indexing just as fast: [DFlash](https://arxiv.org/abs/2602.06036) ran 127 → 235 citations and 53 → 98 influential between Nov 9 and 29 — one refresh from breaking 100 influential — while [DSpark](https://arxiv.org/abs/2607.05147) roughly doubled across November, 42 → 99 citations (19 → 49 influential). And it's not just those two: SpecForge, LK Losses and DFlare all stepped up on the same refresh. The whole spec-dec cohort is citing itself into a cluster.

**Serving work crosses the century.** [Continuum](https://arxiv.org/abs/2511.02230) — KV-cache TTL for multi-turn agents, relevance 95 — broke 100 citations, 69 → 101 (influential 10 → 16) between Nov 9 and 27. Agent-scheduling infra is starting to compound like the kernels do.

**Fresh traction:** [Multi-Branch Transformer](https://arxiv.org/abs/2611.19800) tripled its HF upvotes in ten days, 17 → 51 (Nov 18 → 28) off a standing start — a rare community pull for a new-architecture drop this cycle.
