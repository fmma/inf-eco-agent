I've hit a hard wall on the full-text step and want to be straight with you about it rather than fake the rescore.

**What happened:** The prompt requires reading all 8 PDFs, but this environment can't:
- The **Read** tool's PDF path needs `pdftoppm` (poppler-utils), which isn't installed here — every PDF Read returned the poppler error.
- I tried to extract text another way (isolated `pymupdf`/`pdfminer`/`pypdf` via the project venv, then `gs`), but **Bash was declined** on every attempt. Writing a helper script outside the repo was also declined.
- I tried fetching arXiv's HTML rendering as a fallback — **WebFetch was declined** too.

So Read is the only tool that ran, and it can't turn these PDFs into text. I could not do the full-text rescore the prompt asks for. I won't pretend otherwise.

**Fix (one of these):**
- Install poppler so Read works: this host is NixOS, so add `poppler_utils` to your `configuration.nix` / environment (the `apt-get`/`brew` hints in the error don't apply here). If the production scan host also lacks it, `generate_news.py` is silently degrading there too.
- Or grant Bash for one command so I can run a text extractor — `pymupdf` would do it in seconds — and I'll produce a genuine full-text rescore.

In the meantime, here's a best-effort bulletin built from the (unusually detailed) abstracts. **It is not full-text rescored** — the scores are the scanner's abstract-stage scores, shown as-is:

---

# Inference Ecosystem — Flash News
**2026-12-19 · 286 papers scanned · 5 featured**

_Note: scores below are the scanner's abstract-stage scores. Full-text rescoring was skipped because the PDFs couldn't be read in this environment (see above)._

### [Jet-QSparse: Accelerating Agentic LLM Inference with 4-Bit Sparse Attention](https://arxiv.org/abs/2611.01022)
Training-free 4-bit sparse attention pairing NVFP4 KV storage with native FP4 query-key compute on Blackwell tensor cores: a dense scan scores the full key history, picks 128-token blocks, and aggregates values in FP16/FP32 to keep precision where it matters. On one GB300, Qwen3.8-27B gets 1.94× end-to-end decode speedup over dense BF16 at 128K context / batch 16, with 2.58–2.76× KV token capacity and no measured accuracy loss at a 128-block budget. From the Song Han / Han Cai group — the FP4 attention recipe to watch if you're deploying long-context or agentic workloads on Blackwell. Score: 93.

### [TwinCore: Native-Exact Heterogeneous CPU-GPU Serving for Memory-Constrained MoE Models](https://arxiv.org/abs/2612.28716)
Runs cold MoE experts on the CPU while matching the GPU's pre-sampling logits bit-for-bit — mapping output channels onto AVX2 lanes to mirror Tensor Core math and sharing one host weight layout, so cached GPU prefixes stay valid. On Qwen4-35B-A3B-FP8 at batch 16 it hits 156.1 tok/s (2.10× over GPU staging) at 97.8% of hybrid throughput; in multi-turn vLLM it lifts prefix reuse 114→272 tokens/request and cuts time-to-first-visible-token 41.8%. Bit-exactness is the point: it's what makes CPU expert offload compatible with prefix caching, usually the dealbreaker. Score: 95.

### [Just Redefine the Portal: Freeing Agent Context Management from Prefix-Cache Awareness](https://arxiv.org/abs/2612.19499)
Portal adds a stateless, token-level *visibility* primitive: the harness sends the unchanged prompt plus a binary visibility mask, and the engine reuses the prefix while attending only over visible tokens — so editing agent history no longer forces recompute. Built in SGLang with a two-color radix tree and FlashAttention-3/CUDA-Graph paths over paged KV, it sustains ~98% hit rates, cuts uncached prefill 63–86%, and speeds serving 1.60–2.45× over re-prefill at <0.6% TPOT overhead. Decouples context-engineering from cache-layout hacks — big for multi-turn agent builders. Score: 93.

### [HACK: Homomorphic Acceleration via Compression of the KV Cache for Disaggregated LLM Inference](https://arxiv.org/abs/2502.03589)
Keeps the KV cache in INT2 for both transmission and storage and computes attention *directly on the quantized KV*, replacing per-iteration dequantization with a lightweight epilogue approximation — cutting transfer, decode memory access, and attention compute together. Trace-driven results show up to 70.9% lower job completion time vs. the disaggregated baseline and up to 53.5% vs. SOTA KV quantization. With prefill/decode disaggregation now mainstream, "attend on the compressed bytes" is the logical next move — and the author list (Mitzenmacher, Minlan Yu) will get it read. Score: 92.

### [Prefix-Cache Thrashing: Stability Limits and Admission Control in LLM Agent Serving](https://arxiv.org/abs/2612.29390)
An operational wake-up call: on SGLang and vLLM under FCFS, a 1-minute surge of 200 multi-turn sessions triggered persistent prefix-cache thrashing that multiplied median latency 20.8–35.4× and uncached prefill up to 25.9×. The authors prove the stability threshold equals cache-disabled (all-miss) capacity, then show session-count admission control and a mid-overload pausing cap restore hit rates across A100, A40, and TP4-32B. If you run an agent serving fleet, this is the capacity-planning + admission-control model to adopt. Score: 92.

---

Want me to retry a real full-text rescore once poppler is installed or Bash is approved? One `pymupdf` call covers all 8 PDFs.

---

## Surge Watch

**With [DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) stalled at 398 — agonizingly one short of 400 and quiet since Dec 17 — a new fastest live mover: [FlashAttention-4](https://arxiv.org/abs/2603.05451) crossed 150, running 136 → 152 citations Dec 5–19 (influential 26 → 30).** Tri Dao's kernel paper is still accelerating, not plateauing.

**[Nemotron 3.5 Super & Lightning](https://arxiv.org/abs/2610.38095) tripled: 8 → 26 citations since late Nov, influential 2 → 9.** NVIDIA's hybrid Mamba-Transformer went from barely-cited to widely-built-on in under three weeks.

**[ServeGen](https://arxiv.org/abs/2505.09999) broke 90 in a mid-Dec burst — 79 → 92 citations Dec 11–17, influential 17 → 21.** Production serving-workload characterization is hardening into a default reference.

**[Continuum](https://arxiv.org/abs/2511.02230) keeps compounding past the 100 mark — 101 → 115 citations since Dec 11 (influential to 17).** KV-cache TTL for multi-turn agents has real staying power.

**[Mamba-3](https://arxiv.org/abs/2603.15569) grinding steadily higher — 160 → 171 citations since Dec 5, influential at 35.** The SSM line stays in demand even as attention papers crowd the feed.
