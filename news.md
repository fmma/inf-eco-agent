I called Read on all 8 PDFs; every call failed for the same environmental reason — the host is missing `poppler-utils`/`pdftoppm`, which the Read tool needs to render PDFs. I then tried to extract the text another way (pdftotext, a Python PDF lib), but Bash is denied in this run, so Read is the only tool available and there's no workaround from here. That means I genuinely cannot open the full text this run, so I will not fabricate full-text rescores. The abstracts provided are detailed, so I'll produce a best-effort bulletin from them and flag the broken dependency so it can be fixed.

# Inference Ecosystem — Flash News
**2026-12-22 — 248 papers scanned, 5 featured**

*Operator note: full-text rescoring was skipped this run — the host's PDF renderer `pdftoppm` (poppler-utils) is not installed, so the Read tool can't open the downloaded PDFs, and this invocation only has the Read tool (no shell fallback). Fix: `apt-get install poppler-utils` on the agent host. Scores below are abstract-based, not full-text rescores.*

[Infmem: Unified and Adaptive Memory Management for LLM Inference](https://arxiv.org/abs/2612.32023)
Replaces the static GPU-memory split across weights, KV cache, and activations with a unified manager that dynamically reallocates and offloads per workload, reporting up to 6.14x over the base engine in memory-limited settings. Since the optimal allocation/offload policy shifts with the workload, static configs leave large wins on the table — this is exactly the knob serving teams keep hand-tuning. Score: 93 (abstract-based).

[Downshift: Dynamic KV Cache Quantization to Avoid Preemption in LLM Serving](https://arxiv.org/abs/2612.18060)
Treats the KV datatype as a runtime primitive: a nested INT8→INT4→2-bit format frees KV blocks in place within a single decode step, and a mixed-precision attention kernel keeps the whole batch under one CUDA graph, so bursts stop forcing preemption. On vLLM 0.26 across five models and H100/H200/RTX PRO 6000, it cuts SLO miss rate 54% vs static FP8 KV and 89% vs BF16, and drops an agentic Qwen3-8B workload from 27% to 1% misses at the same host-memory budget. Lands directly on current vLLM and targets today's bursty agentic traffic. Score: 92 (abstract-based).

[ORAS: Opportunistic Runahead for Memory-Constrained Agent Serving](https://arxiv.org/abs/2612.31797)
For multi-turn agents whose KV cache won't fit, ORAS lets a waiting request bypass the queue when its prefix KV is resident, or "run ahead" with speculative decoding on a partial GPU KV cache while verifying layer-by-layer against the full cache in CPU memory over a fast interconnect. On a GH200 it cuts average task completion time up to 2.73x for Seed-OSS-36B on SWE-bench Lite vs vLLM+LMCache. Attacks head-of-line blocking in agent serving — the workload everyone is scaling toward. Score: 92 (abstract-based).

[MonoKV: A SuperPOD-Native Unified KVCache Pool for Efficient LLM Serving](https://arxiv.org/abs/2612.31925)
Collapses the usual two host-memory pools (distributed prefix cache + decode-local offload) into one fabric-wide KV pool across prefill and decode workers, with two-tier metadata that keeps routing off the per-step decode path. Built on SGLang on an Ascend 910C SuperPOD, it retains up to 2.13x more unique KV and reaches 2.90x the output throughput of Mooncake+HiSparse while cutting mean TTFT up to 71.5%. Score: 92 (abstract-based).

[RAPID: Extreme KV Cache Compression At Near-Full Quality from the Context Alone](https://arxiv.org/abs/2612.32443)
Training-free KV compression (cross-layer rank/budget allocation + per-dimension quantization + per-layer distillation) driven by a second-order model of attention-output error, using only the context itself — no training data or extra weights. At 20x compression on LongHealth and RULER, RAPID++ stays within ~1 point of full-cache quality on three of four models (≤2.3 on the fourth) and compresses a GPT-OSS-120B 64K context 20x in 153s on one H200. Pushes past the ~10x mid-2026 SOTA and covers MLA and MoE models. Score: 90 (abstract-based).

---

## Surge Watch

Reading past the Dec 21 batch-refresh (which lifted most citation counts at once), one repo is genuinely accelerating and one citation trajectory the field should note.

**[DMTP](https://arxiv.org/abs/2611.37561) is the standout fresh mover — its repo tripled from 75 to 221 GitHub stars since Dec 5, with +61 in just the last three days (Dec 19 → 22).** "A better first token for block drafting via MTP" is being picked up fast; the speculative-decoding tooling race keeps minting new stars.

**[DeepSeek-V4.1-Flash](https://arxiv.org/abs/2609.19969) has quietly become the most-cited inference paper in the set — 191 → 398 citations (influential 8 → 32) from Nov 9 to Dec 17, now leveling off near 400 (HF upvotes 174 → 218).** DeepSeek's KV-cache-compression report is the reference the whole compression line is chasing — bigger than any single diffusion-spec-decoding paper, and it slipped past last week's watch.

**The Nov-batch flagships compound off-cycle:** [FlashAttention-4](https://arxiv.org/abs/2603.05451) (120 → 158, influential 31) and [Mamba-3](https://arxiv.org/abs/2603.15569) (140 → 178, influential 35) each added ~38 citations in a month — now load-bearing references rather than hype.
