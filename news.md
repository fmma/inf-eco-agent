All 8 PDFs read. Based on the full texts I rescored each paper for relevance to inference engineers (weighting measured-system impact, novelty, and deployability over abstract promise). Notable moves: **Page Parcels** drops sharply (90→73) — its speedups are explicitly roofline *projections*, "not measurements of an integrated system," requiring unbuilt OS+hardware support; **BigRabbit** eases down (95→90) for its narrower consumer-MoE niche and anonymization artifacts; the deployed, bit-exact systems (**ZipFusion**, **CoKV**, **Coda**) and **SoloSpec** hold at the top. Top 5 (all ≥70) below.

# Inference Ecosystem — Flash News

*2026-12-16 · 536 papers scanned*

Lossless is having a moment: this batch turns bit-exact compression and smarter KV movement into *measured* decode speedups, not just capacity wins.

### [ZipFusion: From Memory Savings to Decoding Speedups](https://arxiv.org/abs/2610.33719)

The standout. It losslessly compresses *both* weights (~25%) and KV cache (~22%) bit-exact, then cracks the real bottleneck everyone else hit: fused decompressors saturate INT32 units on HBM GPUs. Its 4-bit "nibble" codewords ("one more bit is faster") decode 8 BF16 values in 12 instructions via fused NibbleGEMM/NibbleAttention, hitting 3.33× (H100) / 2.40× (GB200) peak decode throughput over SGLang and 2.6–13.7× online SLO goodput. Score: 96 (was 95)

### [CoKV: Accelerating Multi-Agent Serving with KV Page Ownership](https://arxiv.org/abs/2612.23532)

Cooperative KVCache where all data-parallel ranks jointly own pages via deterministic hashing, pooling every GPU's PCIe bandwidth over NVLink and deduplicating storage. On GLM-5.3 753B (8×B200/H200, DP+EP) it lands up to 37% higher prefill throughput and 5× lower p95 TTFT vs SGLang HiCache, with 4.7–6.7× transfer bandwidth. The right architecture for agentic, prefix-heavy serving. Score: 95 (was 95)

### [Coda: Lossless KV Cache Offloading for Long-Context Serving](https://arxiv.org/abs/2612.22688)

Co-designs self-speculative sparse-attention drafting with hierarchical KV caching: keep a small KV subset on GPU to draft, load the full KV once per verification, stays bit-exact. A log-structured cache plus a bandwidth-aware LPT scheduler yields 1.30–2.79× (H100 NVL) and 2.16–3.44× (GH200) over vLLM — 23–48% over SOTA lossless VeriCache. Score: 94 (was 95)

### [SoloSpec: Turning Any LLM into Its Own Diffusion Drafter](https://arxiv.org/abs/2612.23239)

NVIDIA trains only an attention LoRA so a frozen model drafts a block bidirectionally (LoRA on) and verifies causally (LoRA off) — no draft model, no extra KV cache, 19× fewer params than released drafters. Up to 3.7× over AR and 1.5× over DFlash at batch 1, accepting 1.3–2.3× more tokens per verification across seven dense/MoE/hybrid/looped targets. The cleanest lossless spec-decoding story this year. Score: 93 (was 92)

### [BigRabbit: Concurrent Local MoE Serving with Right-Sized Batching](https://arxiv.org/abs/2612.22935)

For offloaded MoE on consumer GPUs, it proves a unique "concurrency peak" where decode throughput maxes as expert cache fights KV cache, then rides it with an online learner (within 1.4% of the offline LP) over a CUDA VMM unified pool. Up to 1.75× decode throughput over Strata and 6.58× over FreeToken/llama.cpp/Ollama on 125B-class models. Score: 90 (was 95)

---

## Surge Watch

**[HERMES](https://arxiv.org/abs/2601.14724) is the week's sharpest citation accelerator** — the streaming-video KV-cache paper ran **54 → 83 citations in five days (Dec 11–16), influential 10 → 15**, the biggest jump in the set. Multimodal KV reuse is suddenly getting built on.

**[FlashAttention-4](https://arxiv.org/abs/2603.05451) crossed 150 — 126 → 152 since Nov 30, influential now 30 — on just 2 HF upvotes.** A pure citation paper: the kernel crowd builds on it while HuggingFace shrugs.

**[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is closing on 390** — **382 → 389 in a single day (Dec 15–16), influential 28 → 31** — now ~20 clear of [Mooncake](https://arxiv.org/abs/2407.00079) (368) and still the fastest-moving top-tier paper.

**Under the radar: looped-transformer decoding is compounding** — [LoopSpec](https://arxiv.org/abs/2609.17184) ran **12 → 30 citations since Dec 1** and [Memory-Efficient Looped Transformer](https://arxiv.org/abs/2605.07721) **29 → 40 (Dec 11–16)** — a quiet cluster forming around latent-recurrent inference.
