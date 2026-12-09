All 8 PDFs read. Rescoring on full-text contribution, novelty, and practical impact for inference engineers, then the top 5 (most-diverse, highest-relevance) bulletin:

# Inference Ecosystem — Flash News

**2026-12-09** · 592 new papers scanned · top 5 from full-text review

The serving stack is being rebuilt for everything that *isn't* a dense transformer on a GPU — overload survival, sparse attention, diffusion, CPUs, and hybrids. This week's picks:

### [SALT: Session Admission via Life Tables for Overload-Resilient Serving](https://arxiv.org/abs/2612.11196)
SALT bolts fail-fast admission onto prefix-cached vLLM, rejecting whole sessions at their boundary using a window sized from each session's lifetime-average KV footprint plus a Gaussian margin — zero tuning knobs. Across 23 overload runs it *never* collapses (vLLM's default collapses in 22), yielding 6.7× post-overload goodput over vanilla vLLM, +33% over Mooncake-style rejection, and 2.5–3.4× more sessions started on time than CONCUR/Basin parking. If you run multi-turn agents on vLLM, this is the metastable-collapse insurance you've been hand-rolling with ad-hoc rate limits. Score: 95 (was 95)

### [Sieve: Adaptive Late Materialization of FP8 KV for Sparse Attention](https://arxiv.org/abs/2612.11674)
Sieve (Tencent) hides FP8→BF16 KV conversion for DeepSeek-Sparse-Attention prefill inside a converter warp group of a persistent BF16 attention kernel, materializing only the per-step *union* of selected entries and staying bitwise-identical to whole-context conversion. In ~1700 lines of CUDA/CuTe on vLLM it hits 1.43× over whole-context+FlashMLA on append-only steps (56% of all steps), 1.32× on average, and up to 5.1× at 400K context. With DSA now shipping in DeepSeek-V3.2, late materialization is the kernel trick to watch. Score: 94 (was 95)

### [Sillage: Serving Block-Diffusion MoE Language Models](https://arxiv.org/abs/2612.10463)
Sillage (Samsung SDS) kills four per-denoising-step overheads in LLaDA-2.0/2.1 serving via a freeze-aware device-side block-decoding loop (whole step in one CUDA graph, frozen rows dropped, lm-head gathers 3 numbers/token) and an expert-parallel megakernel fusing dispatch/GEMM/combine with expert borrowing. Offline on 8×H100 it beats SGLang by 2.8–4.2× on a 16B model and 1.9–2.5× on 100B, with online gains of 2.2–7.8× at saturation. The most complete serving treatment of diffusion LLMs yet — bookmark it if they're on your roadmap. Score: 93 (was 92)

### [Rearchitecting the KV Cache for On-CPU LLM Serving (TileKV)](https://arxiv.org/abs/2612.12029)
TileKV rebuilds the KV cache for CPUs with AMX matrix engines, where cached-KV *read time*, not size, dominates: shared-read hit attention collapses 52 prefix passes to 2, engine-native INT8 KV is multiplied as-stored (no per-read dequant), and context-aware step formation bounds TPOT. On Intel Xeon in vLLM it reaches up to 48.3× goodput over stock vLLM while preserving 16-bit accuracy (+0.007 F1). For the growing "serve 8B models on CPUs" crowd, it dismantles GPU-era KV assumptions that silently break on CPUs. Score: 91 (was 92)

### [Run Exact, Rest Compressed: Recurrent-State Caching for Hybrid LLMs](https://arxiv.org/abs/2612.07603)
This separates precision for hybrid (Mamba-2/gated-delta) serving: one fp32 running state per active request (where errors would accumulate), every resting checkpoint an on-demand int8 per-channel copy (recurrence contracts the error), all sharing one elastic pool. On SGLang it preserves full fp32 accuracy — bf16 running state loses up to 11 pts on MATH-500 — while hitting up to 2.2× the throughput of the best exact baseline and 1.95× vs vLLM on agent workloads, with no calibration. The right default for anyone serving Qwen3.5 hybrids or Nemotron-Nano. Score: 90 (was 92)

---

## Surge Watch

**NVIDIA's hybrid Nemotrons are the new citation engine** now that DeepSeek-V4.1-Flash has gone quiet (no refresh since Dec 5). [Nemotron 3.5 Super & Lightning](https://arxiv.org/abs/2610.38095) roughly tripled on the Dec 9 tick — **8 → 26 citations, influential 2 → 9** since Nov 30 — the steepest fresh climb on the board. Its predecessor [Nemotron 3 Super](https://arxiv.org/abs/2604.12374) added **61 → 69** (influential 9 → 10) in the same window.

**Mooncake crossed 350.** The foundational [Mooncake](https://arxiv.org/abs/2407.00079) KVCache-disaggregation paper (relevance 97) ran **343 → 357 citations** since Nov 30 — still compounding 2+ years out.

**FlashAttention-4 is quietly piling up cites:** [FA-4](https://arxiv.org/abs/2603.05451) went **126 → 138 citations (influential 24 → 27)** Nov 30 → Dec 9 — well past the century and becoming canonical without ever trending on HF (stuck at 2 upvotes).

**One to watch:** [Visual Jev](https://arxiv.org/abs/2609.25845) leapt **18 → 32 citations** on the Dec 9 refresh — real traction or a Semantic Scholar backfill blip; worth a second look next cycle.
