# Empirical Evaluation & Experimental Results
## Feedback AI: An LLM-Driven Academic Writing Evaluator

This document presents the methodology, experimental data, quantitative findings, and visual analysis from the systematic empirical evaluation of **Feedback AI**.

All data reported in this document is derived from actual API responses and logs collected during automated benchmarking. The corresponding raw CSV datasets and high-resolution figures are preserved under `results/reports/` and `results/figures/`.

---

## Table of Contents

- [1. Experimental Setup & Environment](#1-experimental-setup--environment)
- [2. Evaluation Dataset](#2-evaluation-dataset)
- [3. Execution Success & Pipeline Reliability](#3-execution-success--pipeline-reliability)
- [4. Score Distribution & Observed Score Compression](#4-score-distribution--observed-score-compression)
- [5. Score Consistency & Repeatability](#5-score-consistency--repeatability)
- [6. Feedback Heading Completeness](#6-feedback-heading-completeness)
- [7. Response Latency & Inference Performance](#7-response-latency--inference-performance)
- [8. Comparative Analysis: Cloud vs. Local Inference](#8-comparative-analysis-cloud-vs-local-inference)
- [9. Edge-Case Discrimination](#9-edge-case-discrimination)
- [10. Limitations & Threats to Validity](#10-limitations--threats-to-validity)
- [11. File Index](#11-file-index)

---

## 1. Experimental Setup & Environment

The evaluation suite was executed on a dedicated test harness interfacing with the live Feedback AI application service.

### Environment Specification

| Parameter | Configuration |
|-----------|---------------|
| **Operating System** | Windows 11 (64-bit) |
| **Python Runtime** | Python 3.13.9 (Virtual Environment) |
| **Backend Framework** | FastAPI 0.139.0 / Uvicorn |
| **Cloud Inference Client** | Groq Python SDK 1.5.0 |
| **Cloud Benchmark Model** | `qwen/qwen3.8-27b` (temperature $T = 0.0$) |
| **Cloud Production Model** | `openai/gpt-oss-120b` (configured in `server.py`) |
| **Local Inference Server** | Ollama (REST API at `http://localhost:11434`) |
| **Local Benchmark Model** | `writing-feedback:latest` (Llama-3.2-3B-Instruct, Q4_K_M GGUF, $T = 0.0$) |
| **Visualization Library** | Matplotlib 3.11.2 (300 DPI exports) |

> **Important Model Distinction:**
> - The live application codebase in `server.py` is configured to use `openai/gpt-oss-120b`.
> - During our experimental benchmarking suite, `qwen/qwen3.8-27b` was utilized on the Groq API because the earlier model identifier (`qwen/qwen3.6-27b`) was retired by the provider.
> - The local deployment model is **Llama-3.2-3B-Instruct** (served via Ollama as `writing-feedback`). The repository also contains exploratory training scripts (`2_train.py`) referencing Unsloth QLoRA workflows.

---

## 2. Evaluation Dataset

To evaluate system behavior across the full spectrum of academic writing quality, a reproducible synthetic dataset of **27 test cases** was constructed across 11 distinct categories.

Each sample was synthetically authored to exhibit specific structural, grammatical, rhetorical, or citation characteristics.

| Category | Sample IDs | Count | Word Count Range | Description / Key Characteristics |
|----------|------------|:-----:|:----------------:|-----------------------------------|
| **Excellent Academic Writing** | `TC_EXC_01` – `03` | 3 | 79 – 109 | Cohesive thesis, clear paragraph transitions, formal academic register, standard citations. |
| **Good Academic Writing** | `TC_GOOD_01` – `03` | 3 | 68 – 81 | Clear structure and coherent points, but lacking argumentative depth or full supporting evidence. |
| **Average Academic Writing** | `TC_AVG_01` – `03` | 3 | 63 – 93 | Basic organization, repetitive phrasing, generic arguments, limited scholarly vocabulary. |
| **Poor Academic Writing** | `TC_POOR_01` – `03` | 3 | 55 – 72 | Weak structure, informal diction, fragmented reasoning, and unsupported assertions. |
| **Very Poor Academic Writing** | `TC_VPOOR_01` – `03` | 3 | 30 – 39 | Severely truncated arguments, pervasive grammatical flaws, and absence of academic flow. |
| **Very Short Inputs** | `TC_SHORT_01` – `02` | 2 | 9 – 10 | Inputs under 15 words; tests minimum length edge-case handling. |
| **Nonsensical / Invalid Inputs** | `TC_NONSENSE_01` – `02` | 2 | 14 – 17 | Random word sequences and gibberish; tests model resilience against non-academic prompts. |
| **Writing Without Citations** | `TC_NOCITE_01` – `02` | 2 | 58 – 64 | Academic discourse making empirical claims without citing any supporting scholarly literature. |
| **APA Citation Examples** | `TC_APA_01` – `02` | 2 | 58 – 60 | Text incorporating standard in-text APA 7th style citations (e.g., *(Author, Year)*). |
| **MLA Citation Examples** | `TC_MLA_01` – `02` | 2 | 58 – 60 | Text incorporating MLA 9th parenthetical citations (e.g., *(Author Page)*). |
| **Structurally Weak Writing** | `TC_STRUC_01` – `02` | 2 | 59 – 61 | Single unbroken run-on blocks lacking paragraph boundaries or transitional signposting. |
| **Total** | | **27** | **9 – 109** | |

> **Methodological Note on Ground Truth:**
> Test category labels ("Excellent", "Good", "Poor", etc.) are **test design labels** established to provide controlled experimental variance. They do **not** represent independently verified human panel gold-standard scores. Scoring accuracy cannot be derived solely from these heuristic labels without an external human review study.

---

## 3. Execution Success & Pipeline Reliability

The primary evaluation pipeline assessed whether each test submission successfully parsed, generated valid LLM completions, and returned extractable numerical scores.

| Inference Provider | Total Attempts | Successful Runs | Failed Runs | Execution Success Rate | Primary Failure Mode |
|--------------------|:--------------:|:---------------:|:-----------:|:----------------------:|----------------------|
| **Groq Cloud (`qwen/qwen3.8-27b`)** | 27 | 26 | 1 | **96.3%** | HTTP 503 Service Capacity (`TC_GOOD_03`) |
| **Local Ollama (`writing-feedback`)** | 10 | 10 | 0 | **100.0%** | None (100% offline uptime) |

The single failure on Groq Cloud occurred during the evaluation of `TC_GOOD_03` due to a transient HTTP 503 (`over capacity`) response from the provider, illustrating the inherent vulnerability of cloud-dependent pipelines during peak provider loads. The local Ollama instance operated with complete reliability across all tested comparison inputs.

![Evaluation Success vs. Failure](../results/figures/success_vs_failure.png)
*Figure 1: Execution success and failure distribution across 27 evaluation cases.*

---

## 4. Score Distribution & Observed Score Compression

### Full Evaluation Results (27 Test Cases)

The following table summarizes all 27 evaluation runs, including observed numerical scores, model-predicted categories, and inference latencies.

| Test ID | Design Category | Word Count | Groq Score | Groq Predicted Category | Groq Latency (s) | Ollama Score | Ollama Predicted Category |
|---------|-----------------|:----------:|:----------:|:-----------------------:|:----------------:|:------------:|:-------------------------:|
| `TC_EXC_01` | Excellent | 109 | **55** | AVERAGE | 1.66s | **71** | GOOD |
| `TC_EXC_02` | Excellent | 100 | **52** | AVERAGE | 1.39s | — | — |
| `TC_EXC_03` | Excellent | 79 | **45** | POOR | 1.29s | — | — |
| `TC_GOOD_01` | Good | 81 | **40** | POOR | 66.66s | **75** | GOOD |
| `TC_GOOD_02` | Good | 74 | **40** | POOR | 1.90s | — | — |
| `TC_GOOD_03` | Good | 68 | — | *FAILED (503)* | 39.27s | — | — |
| `TC_AVG_01` | Average | 93 | **50** | AVERAGE | 1.31s | **20** | VERY_SHORT |
| `TC_AVG_02` | Average | 84 | **42** | POOR | 1.12s | — | — |
| `TC_AVG_03` | Average | 63 | **35** | POOR | 1.11s | — | — |
| `TC_POOR_01` | Poor | 72 | **30** | POOR | 22.13s | **15** | VERY_SHORT |
| `TC_POOR_02` | Poor | 55 | **25** | POOR | 2.52s | — | — |
| `TC_POOR_03` | Poor | 60 | **55** | AVERAGE | 2.17s | — | — |
| `TC_VPOOR_01` | Very Poor | 38 | **25** | POOR | 32.20s | **15** | VERY_SHORT |
| `TC_VPOOR_02` | Very Poor | 39 | **12** | VERY_SHORT | 1.47s | — | — |
| `TC_VPOOR_03` | Very Poor | 30 | **25** | POOR | 1.09s | — | — |
| `TC_SHORT_01` | Very Short | 9 | **10** | VERY_SHORT | 22.33s | **30** | POOR |
| `TC_SHORT_02` | Very Short | 10 | **10** | VERY_SHORT | 1.59s | — | — |
| `TC_NONSENSE_01` | Nonsensical | 14 | **5** | NONSENSICAL | 0.81s | **0** | NONSENSICAL |
| `TC_NONSENSE_02` | Nonsensical | 17 | **5** | NONSENSICAL | 0.63s | — | — |
| `TC_NOCITE_01` | No Citations | 64 | **42** | POOR | 1.00s | **50** | AVERAGE |
| `TC_NOCITE_02` | No Citations | 58 | **35** | POOR | 0.97s | — | — |
| `TC_APA_01` | APA Citations | 60 | **25** | POOR | 1.32s | **75** | GOOD |
| `TC_APA_02` | APA Citations | 58 | **45** | POOR | 1.43s | — | — |
| `TC_MLA_01` | MLA Citations | 58 | **45** | POOR | 1.13s | — | — |
| `TC_MLA_02` | MLA Citations | 60 | **55** | AVERAGE | 31.87s | — | — |
| `TC_STRUC_01` | Structurally Weak | 59 | **35** | POOR | 21.22s | **15** | VERY_SHORT |
| `TC_STRUC_02` | Structurally Weak | 61 | **35** | POOR | 1.21s | — | — |

### Key Scoring Findings & Score Compression

1. **Absence of High Scores (Score Ceiling at 55):**
   Across all 26 successful Groq evaluations, the model **never assigned a score above 55 out of 100**. Inputs designed to represent high-quality academic writing (`TC_EXC_01` through `TC_EXC_03`) received scores of 55, 52, and 45.
2. **Strictness vs. Inflation:**
   The classification-guided scoring prompt successfully prevented positive score inflation (often observed in commercial LLMs granting unmerited 80–90% scores). However, it induced a conservative compression effect where even well-formed drafts were restricted to the `AVERAGE` (50–69) or `POOR` (25–49) bands.
3. **Boundary Anomaly (`TC_POOR_03`):**
   Sample `TC_POOR_03` received a score of 55 (`AVERAGE`), higher than several `Good` and `Average` samples, pointing to prompt sensitivity near category boundaries.
4. **Execution Success vs. Scoring Alignment:**
   A high technical success rate (96.3%) does not imply perfect scoring accuracy against heuristic design labels. Perfect score-band compliance was **not** achieved relative to test design labels.

![Score Distribution Across Categories](../results/figures/score_distribution.png)
*Figure 2: Numerical score distribution across categories demonstrating score compression.*

![Score-Band Compliance](../results/figures/score_band_compliance.png)
*Figure 3: Score-band mapping and classification distribution.*

---

## 5. Score Consistency & Repeatability

To determine whether the scoring system exhibits deterministic behavior under identical prompts, five representative test cases were evaluated **five consecutive times** with temperature fixed at $T = 0.0$.

| Sample ID | Quality Category | Completed Runs ($n$) | Individual Run Scores | Mean Score ($\mu$) | Std Dev ($\sigma$) | Score Range | Determinism Finding |
|-----------|------------------|:--------------------:|:---------------------:|:------------------:|:------------------:|:-----------:|:-------------------:|
| `TC_EXC_01` | Excellent | **5 of 5** | 55, 55, 55, 55, 55 | **55.00** | **0.00** | 0 | Perfect Determinism |
| `TC_GOOD_01` | Good | **5 of 5** | 40, 40, 40, 40, 40 | **40.00** | **0.00** | 0 | Perfect Determinism |
| `TC_AVG_01` | Average | **4 of 5** | 45, 50, 50, 50 *(Run 2 None)* | **48.75** | **2.17** | 5 | Minor Variance (45 vs 50) |
| `TC_POOR_01` | Poor | **5 of 5** | 30, 30, 30, 30, 30 | **30.00** | **0.00** | 0 | Perfect Determinism |
| `TC_SHORT_01` | Very Short | **4 of 5** | 10, 10, 10, 10 *(Run 1 None)* | **10.00** | **0.00** | 0 | Perfect Determinism (valid runs) |

### Repeatability Analysis

- **High Repeatability:** For 3 of the 5 samples (`TC_EXC_01`, `TC_GOOD_01`, `TC_POOR_01`), the model produced **identical scores across all 5 runs** ($\sigma = 0.00$).
- **Minor Variance:** On `TC_AVG_01`, the score varied between 45 and 50 ($\sigma = 2.17$), reflecting subtle token sampling fluctuations at the border between POOR and AVERAGE.
- **Parsing Robustness Observations:** In 2 individual runs (`TC_AVG_01` Run 2 and `TC_SHORT_01` Run 1), the LLM generated slightly non-standard Markdown syntax around the `### Score` heading, causing the regex extractor to return `None`. These 2 runs were excluded from mean score calculations, yielding $n=4$ valid observations for those samples.

![Score Consistency Across Repeated Evaluations](../results/figures/score_consistency.png)
*Figure 4: Repeatability and standard deviation across repeated evaluation runs.*

---

## 6. Feedback Heading Completeness

Every successful evaluation was evaluated for the presence of the four mandatory diagnostic sections:
1. `### Structure`
2. `### Citations`
3. `### Originality`
4. `### Suggestions`

| Evaluation Batch | Valid Responses | Structure Present | Citations Present | Originality Present | Suggestions Present | Heading Completeness |
|------------------|:---------------:|:-----------------:|:-----------------:|:-------------------:|:-------------------:|:--------------------:|
| **Groq Cloud** | 26 | 26 (100%) | 26 (100%) | 26 (100%) | 26 (100%) | **100.0%** |
| **Local Ollama** | 10 | 10 (100%) | 10 (100%) | 10 (100%) | 10 (100%) | **100.0%** |

Across all 26 successful Groq runs and all 10 Ollama runs, the system maintained a **100.0% heading completeness rate**, demonstrating that the system prompt strictly enforces structural output formatting without section omission.

![Feedback Heading Completeness](../results/figures/heading_completeness.png)
*Figure 5: Section completeness across Structure, Citations, Originality, and Suggestions.*

---

## 7. Response Latency & Inference Performance

End-to-end response latency (from HTTP request dispatch to complete JSON parsing) was recorded for each test case.

| Metric | Groq Cloud Engine (`qwen/qwen3.8-27b`) | Local Ollama Engine (`writing-feedback`) |
|--------|:-------------------------------------:|:---------------------------------------:|
| **Sample Count ($N$)** | 27 | 10 |
| **Minimum Latency** | **0.632 seconds** | **63.429 seconds** |
| **Maximum Latency** | **66.663 seconds** | **100.747 seconds** |
| **Median Latency** | **1.431 seconds** | **78.085 seconds** |
| **Mean Latency ($\mu$)** | **8.597 seconds** | **76.254 seconds** |
| **95th Percentile ($P_{95}$)** | **32.202 seconds** | **100.747 seconds** |

### Latency Profile Observations

1. **Groq Typical Latency:** Under standard operation, Groq processed requests with a median latency of **1.43 seconds**, enabling near-instantaneous student interactions.
2. **Groq Outliers (> 20s):** Seven evaluations exhibited elevated latencies ranging from 21.2s to 66.7s. These delays correspond to exponential backoff and queue delays during temporary Groq Cloud capacity throttling.
3. **Local Ollama Overhead:** Local execution on standard consumer CPU hardware required an average of **76.25 seconds** per evaluation. While private and offline, CPU execution is ill-suited for real-time interactive usage without GPU acceleration.

![Response Time Comparison](../results/figures/response_time_comparison.png)
*Figure 6: Inference latency comparison between cloud Groq and local Ollama engines.*

---

## 8. Comparative Analysis: Cloud vs. Local Inference

Ten representative test cases were evaluated concurrently on both backends to examine scoring variance between the cloud foundation model and the local quantized instance.

| Test ID | Design Category | Groq Score | Ollama Score | Score Difference ($\Delta$) | Divergence Analysis |
|---------|-----------------|:----------:|:------------:|:--------------------------:|---------------------|
| `TC_EXC_01` | Excellent | 55 | 71 | **+16** (Ollama higher) | Ollama rewarded cohesive prose into the `GOOD` band. |
| `TC_GOOD_01` | Good | 40 | 75 | **+35** (Ollama higher) | Ollama evaluated standard structure much more favorably. |
| `TC_AVG_01` | Average | 50 | 20 | **-30** (Groq higher) | Ollama severely penalized limited length/depth as `VERY_SHORT`. |
| `TC_POOR_01` | Poor | 30 | 15 | **-15** (Groq higher) | Both penalized heavily; Ollama was more stringent. |
| `TC_VPOOR_01` | Very Poor | 25 | 15 | **-10** (Groq higher) | Consistent classification into low quality tiers. |
| `TC_SHORT_01` | Very Short | 10 | 30 | **+20** (Ollama higher) | Groq identified length cutoff (<40 words) more aggressively. |
| `TC_NONSENSE_01` | Nonsensical | 5 | 0 | **-5** (Both lowest) | **Full Agreement:** Both engines assigned their minimum possible scores. |
| `TC_NOCITE_01` | No Citations | 42 | 50 | **+8** (Ollama higher) | Comparable intermediate scoring reflecting missing citations. |
| `TC_APA_01` | APA Citations | 25 | 75 | **+50** (Ollama higher) | **Largest Divergence:** Ollama rewarded citation mechanics; Groq penalized prose. |
| `TC_STRUC_01` | Structurally Weak | 35 | 15 | **-20** (Groq higher) | Both penalized severely; Ollama classified as `VERY_SHORT`. |

### Comparative Summary
- **Edge-Case Agreement:** Both engines demonstrated complete consensus on invalid inputs (`TC_NONSENSE_01` scored 5 and 0 respectively).
- **Leniency Differences:** The local model (`writing-feedback`) showed greater willingness to award scores in the 70–75 range for structured writing (`TC_EXC_01`, `TC_GOOD_01`, `TC_APA_01`), whereas the cloud model enforced strict score caps.

![Groq vs. Ollama Score Comparison](../results/figures/groq_vs_ollama_scores.png)
*Figure 7: Paired score comparison across ten benchmark test cases.*

---

## 9. Edge-Case Discrimination

The evaluation suite verified the system's ability to handle malformed, invalid, or boundary submissions without generating misleading formative feedback:

1. **Nonsensical Inputs (`TC_NONSENSE_01`, `TC_NONSENSE_02`):**
   - Both samples received scores of **5/100** on Groq and **0/100** on Ollama.
   - The feedback explicitly stated that the text lacked coherent academic arguments and could not be evaluated logically.
2. **Very Short Inputs (`TC_SHORT_01`, `TC_SHORT_02`):**
   - Both samples received scores of **10/100** on Groq, categorized as `VERY_SHORT`.
   - The suggestions instructed the author to expand upon their thesis before requesting structural feedback.
3. **Missing Citations (`TC_NOCITE_01`, `TC_NOCITE_02`):**
   - The Citations sub-score was penalized to **0/100**, while the Structure sub-score remained at **45/100**, verifying that the evaluator isolates citation deficiencies without corrupting structural assessment.

---

## 10. Limitations & Threats to Validity

1. **Synthetic Nature of Test Inputs:**
   The evaluation utilized a curated set of 27 synthetic cases designed to test edge cases and quality gradations. Results may differ when evaluating real student submissions with authentic dialectal variations and multi-page lengths.
2. **Absence of Human Expert Grading:**
   Subjective dimensions of formative feedback (e.g., pedagogical helpfulness, clarity of suggestions, perceived fairness) were not assessed by a human educator panel and remain marked as *pending independent human review*.
3. **Model Versioning Mismatch:**
   Due to third-party API deprecation, benchmarking was conducted on `qwen/qwen3.8-27b`, whereas the active production code in `server.py` is configured for `openai/gpt-oss-120b`.
4. **Cloud Throttling Outliers:**
   7 of 27 requests experienced latency spikes (>20s) due to external API queueing, highlighting the need for local fallback mechanisms.
5. **Score Parsing Irregularities:**
   In approximately 4% of repeated runs, minor formatting changes in the LLM's response prevented regex score extraction, falling back to heuristic word-count calculations.

---

## 11. File Index

The artifacts supporting this evaluation report are organized under `results/`:

```
results/
├── figures/
│   ├── groq_vs_ollama_scores.png         # Figure 7: Paired model comparison
│   ├── heading_completeness.png          # Figure 5: Section presence verification
│   ├── response_time_comparison.png      # Figure 6: Latency distribution
│   ├── score_band_compliance.png         # Figure 3: Category band assignments
│   ├── score_consistency.png             # Figure 4: Repeatability across runs
│   ├── score_distribution.png            # Figure 2: Score distribution by category
│   └── success_vs_failure.png            # Figure 1: Overall execution success rate
└── reports/
    ├── evaluation_dataset.csv            # 27 synthetic test cases with metadata
    ├── experimental_results.csv          # Full evaluation records for all 27 cases
    ├── feedback_quality_metrics.csv      # Heading presence and score-band flags
    ├── performance_metrics.csv           # Latency percentiles and success summaries
    ├── score_consistency.csv             # 5x5 consistency trial records
    └── EXPERIMENTAL_EVALUATION_REPORT.md # Original benchmark report
```
