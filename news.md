I've read all eight PDFs. Here's my rescored assessment and the bulletin — the top five by full-text relevance, output as raw markdown:

# Inference Ecosystem — Flash News
**2026-12-23 · 5 papers**

The HBM wall is under attack from every side this week — rack-scale pooling, learned sparse attention, batched retrieval reuse, MoE expert caching, and lossless KV compression.

### [StarInfer: Pooling Memory at Rack Scale for Inference in Large Scale-Up Domains](https://arxiv.org/abs/2612.35240)
Stoica and Shenker's Sky Lab argues that in NVL72/GB300 racks, inter-GPU bandwidth has so outpaced HBM capacity that engines should pool and dedupe KV *and* weights across replicas over NVLink instead of each replica hoarding its own copies. It introduces distributed reuse boundaries for replica-aware eviction (even for hybrid-attention state split across replicas), deadline-aware chunking to interleave transfers around latency-sensitive collectives, and asymmetric weights where prefill replicas keep a layer subset and fetch the rest. Built from scratch in ~70k lines of C++/CUDA, it holds a 96–99% prompt hit ratio (vs 35–71% for SGLang) and reaches up to 6.5× peak throughput on long-doc QA and 3.5× on SWE-bench Pro agent traces. Score: 96 (was 95)

### [DemandKV: Learned Sparse Attention with Tiered KV Caching for LLM Serving](https://arxiv.org/abs/2612.35756)
DemandKV packs a 68-byte-per-head INT8 routing index per token into HBM (6.6–13.3% of BF16 KV) via a RoPE-equivariant router that separates token meaning from position, keeping full KV in host DRAM and demand-paging only the <10% missed pages per decode step. Where prior sparse methods collapse to 13.5% of Full-KV on multi-turn needle tasks, it *matches* Full-KV macro-average accuracy at k̄=1K across all five benchmarks on 27B–109B models while staying inside CUDA graphs. On 4×H200 it lifts 90% Dual-SLO capacity up to 1.81× and delivers 1.23–3.39× higher goodput than SGLang-HiCache (4.4–36.4× over vLLM-Offload). Score: 95 (was 95)

### [StrideKV: Accelerating Batched Long-Context Decoding via Periodic Reuse of Retrieved KV Cache](https://arxiv.org/abs/2612.35527)
StrideKV exposes a bottleneck that per-request adaptive retrieval (FreeKV) hides: in synchronous batches of distinct requests, batch-level correction frequency balloons to ~89% at B=32 while speculative-recall overlap collapses from 71.5% to 3.6%. Its fix is almost embarrassingly simple — retrieve the working set once every s steps on a *batch-shared* schedule and reuse the GPU-resident set in between — yet it improves A100 decode throughput 34.4–66.0% over ShadowKV and 4.5–26.2× over LServe/TokenSelect/RefreshKV/FreeKV at 60K (B=48), within 0.60 points of ShadowKV accuracy. Rare case where the speedup *grows* with batch size. Score: 89 (was 93)

### [ZipBack: Agentic LLM Serving with Lossless KV Compression and Write-Back](https://arxiv.org/abs/2612.34404)
ZipBack first shows the default write-through host-KV policy makes the host tier inclusive of the GPU tier, forcing the costly recompute regime at up to 2× the host memory of write-back. It then folds a GPU-side fixed-length lossless code (per-channel-class tables, 1.4× on BF16 KV) into write-back, compressing during the eviction stall so stores/loads end up *faster* than native SGLang. Implemented in SGLang, it meets the Mooncake SLO with 2–2.9× less host DRAM — pointed, given DRAM contract prices nearly doubled in Q1 2026. Score: 88 (was 92)

### [H-OPT: Drafting Beyond Verification for Expert Caching in MoE Inference](https://arxiv.org/abs/2612.35846)
H-OPT's insight: for offloaded-MoE expert caching, useful speculation depth exceeds useful verification depth — draft Kd=6 tokens but verify only Kv=2, using the extra drafts purely to forecast future expert accesses for Belady-style next-use eviction (rejected drafts still share ~52% of the real token's experts). A learned forecaster plus budgeted prefetching, implemented in vLLM, cuts mean TPOT 3.3–17.5% over the fastest baseline across all 12 settings on Qwen3.5/Gemma4 and A40/4090, with the 2→6 drafting extension alone worth 9.6–13.6%. Score: 87 (was 93)

---

## Surge Watch

**[ESPA](https://arxiv.org/abs/2612.29160) — "trillion-parameter models on consumer devices" — is the fresh mover to watch.** It debuted strong and keeps climbing: 63 → 72 HF upvotes and 20 → 34 GitHub stars in four days (Dec 19 → 23). The efficient-and-secure on-device-assistant angle is resonating fast, and it's the standout new entry this cycle.

**[HiSparse](https://arxiv.org/abs/2608.07009) is steadily compounding into a reference worth noting** — sparse-attention decoding with hierarchical KV management has climbed 9 → 29 citations (influential 5 → 11) since Nov 12, one clean step per observation rather than a single batch spike. A genuine sleeper in the sparse-decoding systems line that hasn't gotten a mention yet.

The prior surge has cooled: **[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is now firmly plateaued at 398 citations (flat Dec 17 → 23)** — the KV-cache-compression citation run that dominated recent watches has run its course.
