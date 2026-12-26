I've read the full paper. Now I'll write the flash-news bulletin with my rescored relevance.

Key assessment: The full text confirms solid, concrete systems work, but it's narrow to Qualcomm Hexagon (HVX/HMX) and largely incremental on T-MAN. The initial 93 (abstract-only) was generous for the broad inference audience — I'm adjusting down but it clears the bar comfortably.

# Inference Ecosystem — Flash News
**2026-12-26 · 1 paper**

The scanner surfaced a single new paper today — a deep, hardware-specific systems contribution worth a look if you touch edge or on-device deployment.

## [eTorch-QNN: An Open and Extendable Low-Bit LLM Deployment Framework with ExecuTorch and QNN on Qualcomm NPUs](https://arxiv.org/abs/2612.40642)

eTorch-QNN runs **external GPTQ W4 and GGUF FP8 checkpoints directly in compressed form** on Qualcomm Hexagon NPUs, pairing an HVX bit-serial W4 lookup path (built on T-MAN) with a hybrid HVX/HMX FP8 path — breaking the lock-in of Qualcomm's rigid Genie toolchain. The kernel work is the real meat: a 64-wide INT16 butterfly LUT construction plus groupwise integer combination and fused power-of-2 scaling cut INT32→float conversions 75% and scaling multiplies 81.3% versus T-MAN, while graph-level tricks (QKV/Gate-Up projection fusion, aligned KV8 AV partitioning, two-query GQA grouping, and four-way multi-capacity candidate switching at just 0.93% binary overhead) attack static-attention waste at long context. On SA8797 at CL4096, W4A16 Qwen3-1.7B decodes at 51.8–55.3 tok/s single-process and 186–198 tok/s across four cores — up to **11.0%/30.4% over Genie** (with/without native KV) and **37.4%** under 2:2 mixed-model concurrency; the FP8 path adds 6.7% decode throughput over native FP16 at matched multimodal accuracy.

Why care right now: if you ship LLMs to phones or automotive NPUs, this is a concrete blueprint for decoupling quantized-weight ingestion from hardware kernels and squeezing the Hexagon memory-bandwidth ceiling. The catch — and why it drops from the abstract score — is how narrow it is: Hexagon-only, incremental over T-MAN, and single-digit-to-11% gains over the strongest vendor baseline. Little transfers to datacenter GPU serving.

**Score: 78 (was 93)**

---

## Surge Watch

**[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is the citation juggernaut of the holiday week:** it jumped **398 → 462 citations (+64) on Dec 24** alone, influential citations climbing 32 → 39. Roughly three months past its September drop, it's now the single fastest-accumulating paper in the set — KV-cache compression getting cited at a pace usually reserved for flagship model reports.

**[DFlash](https://arxiv.org/abs/2602.06036) keeps proving speculative decoding's appetite for block diffusion:** citations went **257 → 312 (+55) since Dec 20**, but the real tell is influential citations — now **135, up from 110** six days ago. Nearly half its total citations are substantive build-ons, an unusually high ratio for a specdec paper.

**Agentic-serving groundwork is suddenly in demand:** [TraceLab](https://arxiv.org/abs/2606.30560), which characterizes coding-agent workloads, leapt **52 → 75 citations (+23) since Dec 20** (influential 16 → 20) — the kind of paper that maps real agent traffic is getting pulled into a lot of bibliographies at once.
