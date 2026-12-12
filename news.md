I now have the full picture. The pipeline downloads PDFs and lists them under a "Full-Text PDFs" section **only** for papers scoring ≥70 (`SCORE_THRESHOLD`). Today's single paper scored 3, so no PDF was staged and none is listed to read — the "MUST read every PDF path listed" instruction has zero paths in scope, and the remote `pdf_url` isn't something the Read tool can open. The abstract is unambiguous: this is an AI-safety governance paper (operator shutdown timing, a finite-state Markov oversight model, survival projections to 2100), with no connection to LLM inference/serving. It correctly sits far below the 70 relevance bar, so there's no qualifying paper to feature.

My output replaces `news.md`; `scan.sh` appends the Surge Watch section afterward, so I end the bulletin before any separator. Here is the bulletin:

# Inference Ecosystem — Flash News
**2026-12-12** · 1 paper scanned · nothing cleared the relevance bar

Quiet wire today. A single new paper came through the scan, and it lands well outside our beat — so there's no featured reading this cycle.

For the record: [Recoverability and Intervention Timing When AI Capabilities Outpace Oversight](https://arxiv.org/abs/2612.16820) is an AI-safety governance paper. It proves two results about an operator's ability to shut down an autonomous system in a finite-state Markov model, with synthetic survival-probability projections running out to 2100. Zero contact with serving systems — no scheduling, KV cache, kernels, quantization, batching, or throughput — so nothing here moves the needle for an inference engineer. Judged on the abstract (no PDF was staged, since it fell below the relevance threshold), it holds well under our cutoff. Score: 3 (unchanged).

No new inference-systems work to flag today — back tomorrow.

---

## Surge Watch

**Citation momentum rotated to attention architectures this week.** [FlashAttention-4](https://arxiv.org/abs/2603.05451) has quietly become a heavyweight — **77 → 149 citations (influential 11 → 29) since mid-November**, one of the fastest steady climbers on the board.

**Linear/SSM attention is the fresh acceleration thread** (last cycle it was looped transformers): [Mamba-3](https://arxiv.org/abs/2603.15569) ran **105 → 168 citations (influential 18 → 35) since October**, now among the highest-cited papers tracked, and [Gated DeltaNet-2](https://arxiv.org/abs/2605.22791) jumped **48 → 80 (influential 9 → 15) since Nov 12.**

**Serving-systems papers are climbing too:** [ServeGen](https://arxiv.org/abs/2505.09999) **53 → 90 (influential 11 → 21)**, [Continuum](https://arxiv.org/abs/2511.02230) pushed past 100 to **112**, and [HERMES](https://arxiv.org/abs/2601.14724) spiking **54 → 78** on streaming-video KV cache.

By contrast last cycle's KV-cache leaders have stalled — [Mooncake](https://arxiv.org/abs/2407.00079) inched 360 → 363, [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) flat since Dec 11. **HF upvotes stay dead; citations are the whole story again.**
