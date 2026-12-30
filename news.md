I've read all eight PDFs in full. Here is the rescored flash-news bulletin.

# Inference Ecosystem — Flash News
**2026-12-30 · 536 papers scanned · 5 picks**

The headline is a standalone engine that makes a frontier model run on a gaming card. The rest is a strong week for long-context serving — speculative decoding, MoE agent dispatch, KV quantization, and position-independent caching all post real speedups on real engines (SGLang shows up in four of five).

### [ZeroLattice: Running a 95B Language Model at 2M Context on a Single 32 GB RTX 5090](https://arxiv.org/abs/2612.47041)
A zero-PyTorch C++20/CUDA engine fits all 95B params of Mistral 5 Nano in 32 GB with no host offload, hitting 320–333 tok/s decode (1.58–1.64× llama.cpp), 10k tok/s prefill, and 2M-token single-GPU residency via 2-bit sparse KV. It co-designs the whole stack — 2-stream MoE overlap (+18% at B=8), a 4-bit lm_head shortlist, exact recurrent-state rollback for speculation — and scores 93.3% AIME 2025 / 89.3% LiveCodeBench v6 while open-sourcing engine, kernels, and weights. The "87.7% of bytes are non-MoE" framing alone reframes how to serve these hybrid MoE+recurrence models. Score: 96 (was 96)

### [LEND: Ultra-Long-Context Speculative Decoding Needs Only One Reader](https://arxiv.org/abs/2612.45079)
Instead of keeping its own growing KV cache, the drafter borrows one group of the target's attention heads (a retrieval head) to read the target's cache for far context, learning only a 128-token near window. Trained on just 4K tokens it holds to 1M: LendSpark averages 4.91 accepted tokens/step from 32K–1M (vs 1.87 for DSpark), decodes 3.1–3.4× faster in SGLang, and keeps a fixed 2.5 MiB cache against 20 GiB for the baseline. Code is out — the cleanest long-context drafting result in a while. Score: 94 (was 93)

### [Efficient Serving of LLM Agents on MoE Models](https://arxiv.org/abs/2612.44757)
Introduces the "slice" (a request's stage × phase in an agent workflow) and shows each slice activates its own expert block — hot-expert Jaccard 0.72 within-slice vs 0.32 across. Slice-aware dispatch plus pre-provisioned expert caches/placement in SGLang lift decode throughput at equal TBT by up to 1.40× (expert parallelism), 1.45× (CPU-DRAM offload), and 1.39× (single GPU). It needs only a one-line stage field in the API — a cheap, deployable win for anyone serving agentic MoE traffic. Score: 94 (was 95)

### [KV-Kashin: Codebook-Free Two-Bit KV-Cache Compression](https://arxiv.org/abs/2612.44913)
Encodes each key as two ±1 sign vectors plus packed gains in fixed randomized-DCT bases (2.125 bits/elem), with query-weighted sign refinement and a closed-form error-aware per-head transform — no codebook, zero decode-time lookups. In packed SGLang on one H200 it gives 6.9× BF16 KV capacity and 2.26× steady-state decode while matching codebook-based NOVA-KV on 32K RULER retrieval (90.8% vs 90.1%). The lookup-free design plus honest serving caveats (higher cold TTFT, no radix reuse yet) make it a practical 2-bit KV option. Score: 92 (was 95)

### [SpliceServe: Making Position-Independent KV Caching Pay Off for Concurrent Reasoning](https://arxiv.org/abs/2612.45125)
Position-independent caching finally pays off under concurrency: SpliceServe slices the cross-document KV "repair" into layer groups interleaved with decode steps rather than token chunks, so reused documents stop stalling active decoders. Across five reasoning models (8B–235B) on H20s it reaches 1.60–3.00× SGLang HiCache throughput on dense models (1.19–1.43× MoE) while holding p90 decode pause to 0.11–0.22s at full-prefill answer quality. For RAG/multi-doc QA where documents recur in changing orders, this is the serving piece that was missing. Score: 92 (was 95)

---

## Surge Watch

**DeepSeek-V4.1-Flash is the citation monster of the week.** [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) sat frozen at 398 citations for a week (Dec 17–23), then detonated to **485 by Dec 28 (+87)**, influentials **32 → 40**. The KV-cache-compression flagship is now the fastest-accumulating paper in the whole set, closing on 500 — nothing else is in its league.

**Serving-workload characterization is quietly having a moment.** [TraceLab](https://arxiv.org/abs/2606.30560) jumped **52 → 75 citations (+23)** over Dec 20–27 (the bulk, +19, landing Dec 21), influentials 16 → 20. [ServeGen](https://arxiv.org/abs/2505.09999) rode the same lane — **79 → 104 (+25)** by Dec 26, influentials 17 → 22. Measuring real traces is suddenly load-bearing.

**Last week's spec-decode/sparse wave has stalled.** [DFlash](https://arxiv.org/abs/2602.06036) (312), [DSpark](https://arxiv.org/abs/2607.05147) (138) and [MiniMax Sparse Attention](https://arxiv.org/abs/2606.13392) (83) have all been dead flat since Dec 26 — the year-end citation dump looks fully digested.
