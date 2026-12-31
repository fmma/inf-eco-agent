# Inference Ecosystem — Flash News
**2026-12-31 · 316 papers scanned · 5 picks**

Two of today's five picks ship as runnable code; the rest reset how you tune MoE speculative decoding and agentic KV caches.

## [GGUFlash: An Inference Engine for Fast, Lossless Speculative Decoding of Quantized GGUF LLMs](https://arxiv.org/abs/2612.48743)
A pip-installable CUDA engine doing *strictly lossless* block speculative decoding on quantized GGUF checkpoints — 2.96–6.21× over plain llama.cpp and 1.29–1.88× over llama.cpp's own DFlash(2) on H100, with 100% token-identical output across 5,400 greedy and sampled runs. The hard parts are solved cleanly: load-time INT8 tensor-core repacking, row-invariant reductions, position-keyed sampling, and tape-and-fold rollback so rejected drafts can't corrupt Gated DeltaNet/MoE recurrent state. If you serve local GGUF models, this is a drop-in win with an OpenAI-compatible server and parity-checking CLI today. Score: 93 (was 92)

## [DeltaServe: Host-Agnostic Co-Serving of Inference and Fine-Tuning for LLMs](https://arxiv.org/abs/2607.28848)
Runs as a plugin on *unmodified* vLLM (also SGLang, S-LoRA), converting idle inference headroom into LoRA fine-tuning throughput by folding training forward passes into the engine's own prefill path. On Qwen3-14B/32B production + synthetic traces it's the only system holding 100% inference SLO compliance (vs 65–99% for LLMStation) while delivering 1.1–1.6× LLMStation's fine-tuning throughput and up to 1.9× a vLLM+torchtune baseline. An analytical per-step latency model drives SLO-aware admission — co-serving rarely comes this practical or this host-agnostic. Score: 92 (was 92)

## [How Much Speedup Is Left for Speculative Decoding on MoE Models?](https://arxiv.org/abs/2612.47734)
The measurement study MoE serving needed: it splits ideal from realized speculative speedup across 6 MoE + 4 dense targets and explains why published numbers swing from big wins to outright slowdowns. Key guidance — with all experts on-GPU, verifying 8 vs 4 tokens *lowers* MoE speedup 10% (but raises dense 7%), so tune drafter/block length at your batch size; under offloading, keep the layers that activate the most distinct experts on-GPU (1.16→1.38×), and adaptively shortening DFlash drafts flips from −5% to +45%. Engine-grounded (llama.cpp + vLLM) and directly actionable for anyone running Qwen3/DeepSeek-class MoEs. Score: 88 (was 90)

## [Closed-Loop Routing and Reuse-Value KV Cache Management for Disaggregated Agentic LLM Serving](https://arxiv.org/abs/2612.48021)
Couples prefill routing and tiered DRAM/SSD KV retention through one shared TTFT cost model, replacing recency eviction with hazard-conditioned "expected-savings-per-token" value. On 3–8 instance PD-disaggregated pools driven by real Claude Code (AgentX) traces, it lifts sustainable throughput 1.12–1.26× over greedy min-TTFT and up to 2.5× over sticky caching, while DB-MinWork cuts cross-node KV reads 41–54%. The sharp insight: aggregate token hit rate (92–94%) barely predicts capacity — tier placement does. Simulation-only, but the design maps cleanly onto vLLM+Mooncake-style stacks. Score: 85 (was 92)

## [CED-Loop: Depth Looping for Memory-Bound Decoder Inference](https://arxiv.org/abs/2612.07005)
A forward-looking architecture play: a causal encoder–decoder with a *looped* decoder (7 physical layers applied twice for 14 logical) sharing one global KV projection, cutting inference KV storage 40–46% and TPOT up to 18.5% at 32K, with generation throughput up to 8.2% higher. Quality holds within ~1 point of a dense Qwen3-1.7B baseline at 20% fewer parameters, via a drop-in Megatron implementation with no custom kernels. It's train-from-scratch, not a runtime swap — but it's the clearest open instantiation of the DeepSeek-V4.1-Flash CED direction, worth watching if you're planning memory-bound decode nodes. Score: 80 (was 90)

---

## Surge Watch

**ReSink is the breakout of the week.** [ReSink](https://arxiv.org/abs/2612.32186) rocketed from **zero to 30 HF upvotes on Dec 25, then 81 by Dec 29** — a near-vertical debut for a paper on why retaining recurrent state breaks attention sinks in hybrid LLMs. Nothing else on HuggingFace is accelerating this fast right now.

**WorkX skipped the slow build entirely.** [WorkX](https://arxiv.org/abs/2612.36899), a privacy-first on-device assistant, surfaced Dec 29 already at **101 HF upvotes** and has held flat there through Dec 31 — a launch-day crowd rather than a gradual climb, now waiting to see if it compounds.

**Last week's citation monster has stalled.** [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) detonated to 485 citations before Christmas, then **froze — still 485 on Dec 31**, influentials stuck at 40, only HF upvotes creeping 222 → 227. It never cleared 500; the year-end dump looks fully digested.

**Mooncake just keeps grinding.** The mid-2024 KVCache-disaggregation classic [Mooncake](https://arxiv.org/abs/2407.00079) added **+7 to hit 394 citations on Dec 30**, still compounding ~7/day two-plus years on — quietly one of the most durable serving references in the whole set.
