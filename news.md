All five featured papers' exact titles are confirmed from the PDFs. All 8 PDFs were read; I've rescored each on full text and selected the top 5 (all ≥ 70). Here is the bulletin.

# Inference Ecosystem — Flash News — 2026-12-24

*Top 5 of today's crop · New papers scanned: 317*

## [Atrium: Toward Oracle-Level KV Cache Management](https://arxiv.org/abs/2612.38356)
NVIDIA's fix for KV-cache waste in disaggregated agentic serving: make the copy decode *already* receives at hand-off the single main copy, so storing a turn moves zero bytes, and let one directory manage HBM + host across both phases with spare prefill HBM as the last tier. On GB300 NVL72 it lifts TensorRT-LLM throughput 1.48× (115.7K tok/s/GPU); on Vera Rubin NVL72 it lifts SGLang 1.68× (269K tok/s/GPU) at 0.82 of the prefill bound, reaching 99.1–100% of the oracle hit rate while perturbing the decode step <1%. Ships as an SGLang plugin (no source patch) and a TensorRT-LLM hook interface — the most consequential serving-systems paper in this batch. **Score: 95 (was 92)**

## [Linear Indexer: Understanding and Accelerating DeepSeek Sparse Attention](https://arxiv.org/abs/2612.38694)
Tencent (ICLR 2027) shows DeepSeek's Lightning Indexer barely needs its ReLUs: remove the head-wise ReLU and the 64 weighted query heads fold *exactly* into one, collapsing 64 dot-products per key to a single scan — training-free. On DeepSeek-V4-Flash at 256K that's a 10.4× indexer speedup and 1.39× TTFT; on V3.2 at 128K it hits 1.73× TTFT while beating HISA and MISA on both quality *and* latency, LongBench-v2/RULER intact. A rare free lunch for anyone already running DSA/CSA sparse attention. **Score: 93 (was 93)**

## [Understanding and Preventing KV Capacity Driven Metastability in Agentic LLM Serving](https://arxiv.org/abs/2612.38927)
Georgia Tech formalizes why agentic servers fall off a cliff: active KV demand grows superlinearly as ρ/(1−ρ), so a burst exhausts the pool, evicts prefixes, and ignites a recompute feedback loop that keeps the server collapsed long after the burst ends — raw KV occupancy never sees it coming. Their RampMeter admission controller estimates open-session KV demand (freeway ramp-metering style) and delays new sessions, restoring ~90% TTFT-SLO attainment on FreeInference and Azure Copilot traces, validated on real vLLM/H200/Qwen3-30B-A3B. Essential as agentic traffic becomes the common case. **Score: 93 (was 93)**

## [KVQSA: Lightweight Query-Selective Attention Heads for Zero-Backbone-Training Local Long-Context LLM Acceleration](https://arxiv.org/abs/2612.38596)
A zero-backbone-training retrofit that bolts lightweight query-selective block-routing heads onto *frozen* quantized GGUF models — 100% of weights frozen, <0.2% param overhead, distilled in 20.2s on 8×A100 from six unlabeled docs. In llama.cpp with fused block-sparse Q4_0/Q8_0 kernels, Muse-Glimmer-1.5-30B holds near-flat decode from 8K→1M (5.18× decode, 1.63× prefill at 1M in 24.4 GB) and reaches 48.89× under PCIe host-KV offload at 512K, at 99.3–99.5% accuracy retention. The most practical long-context win for consumer/single-GPU deployment this cycle. **Score: 93 (was 93)**

## [Locating the Errors That Matter in a Quantized KV Cache](https://arxiv.org/abs/2612.38796)
A sharp diagnostic: FP8 KV cache silently tanks Qwen2.5-7B from 84 to 2 on GSM8K, and the culprit is layer-0 keys, whose shared offset (99.87% of key energy, straight from the key-projection bias) cancels in exact attention but warps the FP8 rounding grid. Their KeepL0 fix keeps only first-layer keys in BF16 — 1.79% extra bytes, 98.25% of FP8 capacity retained, <1% throughput hit — recovering 169/200 answers vs 8 for protecting the last layer. Cheap, counter-intuitive, and immediately actionable for anyone shipping FP8 cache in vLLM. **Score: 90 (was 92)**

---

## Surge Watch

**The plateau didn't hold: [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) has reignited.** After three flat days at 398, citations leapt to **462 (+64) in a single day (Dec 23 → 24)**, influential citations 32 → 39. The KV-cache-compression run I'd written off is back on top — it's now comfortably the most-cited paper in the set.

**Speculative decoding's citation juggernaut is [DFlash](https://arxiv.org/abs/2602.06036):** block-diffusion drafting spiked **257 → 294 citations in one step (Dec 21)**, with influential citations now at 125 — an unusual depth of adoption for a method this young.

**Quiet but relentless — [FlashAttention-4](https://arxiv.org/abs/2603.05451):** it's compounded **120 → 158 citations since Nov 20** (influential 22 → 31) on essentially zero community buzz (2 HF upvotes). A pure reference-grade climb that never trends but keeps getting built on.
