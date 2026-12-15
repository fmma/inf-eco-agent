All 8 PDFs read. Rescoring against full text and composing the bulletin.

# Inference Ecosystem — Flash News
**2026-12-15 · 254 papers scanned · 5 picks**

Blackwell FP4, training-free MoE acceleration, and KV-cache quantization headline this week, with agent serving close behind.

### [ScaleShift: Shifting Block Scales to Accelerate Decode Attention on NVFP4 KV Caches](https://arxiv.org/abs/2612.20134)
NVFP4 decode attention on B200 turns out to be bottlenecked not by bandwidth but by the dequant dataflow and the softmax running-max. ScaleShift feeds raw E2M1 straight into mixed-precision MMAs (QK post-scaling, PV pre-scaling) and fixes the softmax max with a power-of-two probability scale, hitting 1.50× over trtllm-gen and 93% of peak bandwidth — 1.23× faster decode steps and 1.15× end-to-end in vLLM (Qwen3-8B/AIME25) at comparable accuracy. If you're deploying FP4 KV caches on Blackwell, this is the kernel to watch. Score: 95 (was 95)

### [Unified Expert Folding for Training-Free MoE Prefill-Decode Acceleration](https://arxiv.org/abs/2608.24938)
ExFold projects budget-excluded experts' contributions onto retained ones via calibrated scalar projectors, folded into router metadata so it reuses the existing fused MoE kernel — token-level folding for prefill, batch-level pool folding for decode. It ships as a plug-and-play vLLM plugin: up to 1.41× TTFT and 2.45× TPOT at ~99% quality, and on DeepSeek-V4-Flash (284B, Top-6) it lifts decode throughput from 5.22k to 6.72k tok/s. Zero retraining plus real large-MoE numbers is a rare combination. Score: 93 (was 92)

### [KVStripe: Load-Balanced Execution of Decode Attention in LLM Serving](https://arxiv.org/abs/2612.20395)
Rebalances decode-attention work across GPU workers with a per-step range map, and proves planning reduces to a backend-independent binary search over a common page limit. Across SGLang/FlashInfer (H20), vLLM-Ascend (910C), and vLLM (MetaX C550) it lifts goodput 3–12% and roughly halves the TPOT-90 deadline (~42→20 ms). Especially strong on domestic accelerators, where direct writeback alone adds ~10%. Score: 92 (was 95)

### [Your KV Cache Quantizer Forgot to Subtract the Mean: PRO-KV](https://arxiv.org/abs/2612.19709)
Root-causes the accuracy collapse of token-wise KV quantizers: a shared pre-RoPE key offset (53–78% of key energy) that wastes quantization range and survives Hadamard rotation. PRO-KV estimates one mean per layer/head from the first prompt chunk, subtracts it before RoPE and adds it back exactly — no training, no format change — taking Qwen2.5-7B GSM8K from 0%→78.9% under int4-style quant at only ~1.05× decode slowdown. The cleanest "why didn't we do this sooner" result of the batch. Score: 91 (was 90)

### [AOSpec: Action and Observation Co-Speculation for Low-Latency Agent Serving](https://arxiv.org/abs/2608.00881)
Co-speculates both tool actions and their observations across the disaggregated agent loop, using Expected-Value Decoding to target the few slow tool calls that dominate latency and sandboxed forks (JASV) for lossless long-range action lookahead. It cuts end-to-end latency 9.1–22.0% and p99 by up to 25.6% on Terminal-Bench across four harnesses and five actor models, with gains growing as decoding accelerates. Timely as tool execution — not generation — becomes the agent-serving bottleneck. Score: 89 (was 90)

---

## Surge Watch

**Model routing is the fresh citation thread this cycle.** [A Unified Approach to Routing and Cascading](https://arxiv.org/abs/2410.10347) has gained on every observation this month — **143 → 152 (Dec 9–15), +28 since Nov 12** — crossing 150 for the first time, and the [routing/cascading survey](https://arxiv.org/abs/2603.04445) is compounding alongside it (**37 → 46, Dec 2–15**). After weeks of attention and serving papers owning the ceiling, routing is the angle nobody flagged.

**[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) is now the only top-tier paper still moving at pace — 374 → 382 (Dec 13–15)** — quietly widening its lead over a stalled [Mooncake](https://arxiv.org/abs/2407.00079) (363 → 366). And [Attention Residuals](https://arxiv.org/abs/2603.15031) has plateaued at **107** after last cycle's climb into the top tier — the architecture surge has run its course.

**One outlier worth watching:** [REAP the Experts](https://arxiv.org/abs/2510.13999) ran **77 → 85 citations with influential 36 → 41** — a ~48% influential ratio that's unusually high for one-shot MoE pruning work.
