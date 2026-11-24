# Feedback AI: An LLM-Driven Academic Writing Evaluator

[![FastAPI](https://img.shields.io/badge/FastAPI-0.139.0-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Groq](https://img.shields.io/badge/Groq-Cloud%20Inference-F05032.svg?style=flat)](https://groq.com)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20Inference-black.svg?style=flat)](https://ollama.com)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg?style=flat&logo=python)](https://python.org)

An intelligent, non-generative academic writing evaluation platform that delivers structured formative assessment across **Structure**, **Citations**, **Originality**, and **Actionable Suggestions**. Feedback AI combines cloud-based LLM inference via Groq with an offline local inference engine powered by Ollama, enforcing classification-guided scoring to prevent score inflation.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement & Objectives](#problem-statement--objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Folder Structure](#project-folder-structure)
- [Installation Guide (Windows)](#installation-guide-windows)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Models & Inference Engines](#models--inference-engines)
- [Local Ollama Setup (Llama-3.2-3B)](#local-ollama-setup-llama-32-3b)
- [Experimental Evaluation Summary](#experimental-evaluation-summary)
- [Application Screenshots](#application-screenshots)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [References & Software Acknowledgements](#references--software-acknowledgements)

---

## Overview

In academic instruction, providing thorough and actionable writing feedback is essential for student development. However, manual grading is time-intensive, prone to grading fatigue, and often delivered too late to support iterative drafting.

**Feedback AI** serves as an automated academic writing evaluator. It does **not** rewrite, ghostwrite, or paraphrase student submissions—thereby protecting academic integrity. Instead, it operates as an analytical diagnostic reviewer that evaluates structural coherence, checks citation mechanics, assesses the originality and critical depth of arguments, and provides concrete, itemized recommendations alongside calibrated numerical scores.

---

## Problem Statement & Objectives

### Problem Statement
1. **Delayed Formative Feedback:** Students frequently receive evaluation results weeks after drafting, hindering iterative improvement.
2. **Score Inflation & Central Tendency Bias:** Naive zero-shot LLM prompts tend to cluster scores within a narrow 70–80% range regardless of actual draft quality.
3. **Generative Overreach:** Many commercial AI writing tools rewrite student text directly, fostering academic dishonesty and masking learning deficits.
4. **Privacy & Offline Constraints:** Cloud-only evaluation platforms cannot operate in air-gapped or privacy-restricted educational environments.

### Objectives
- Deliver instantaneous, multidimensional diagnostic feedback without altering or paraphrasing student text.
- Implement **Classification-Guided Scoring** to force quality tier assignment before numerical scoring, eliminating central score clustering.
- Establish a **dual-engine architecture** supporting high-throughput cloud inference (Groq) and local offline inference (Ollama).
- Support multimodal document ingestion for plain text (`.txt`, `.md`), Microsoft Word (`.docx`), and Adobe PDF (`.pdf`), including embedded diagrams and figures.

---

## Key Features

- **Four-Dimensional Diagnostic Evaluation:**
  - **Structure:** Analyzes thesis development, organizational flow, paragraph transitions, and argumentative coherence.
  - **Citations:** Evaluates formatting adherence and consistency across major academic styles (APA 7th, MLA 9th, Chicago, IEEE, Harvard) or auto-detects citation conventions.
  - **Originality Assessment:** Evaluates student analytical voice, critical independence, and synthesis of ideas. *(Important: This evaluates rhetorical originality and argumentative depth; it does NOT perform web-crawling plagiarism detection or external database matching).*
  - **Actionable Suggestions:** Provides diagnostic, bulleted recommendations detailing how to address specific weaknesses without providing rewritten prose.

- **Classification-Guided Scoring:**
  - Prevents default base scores or arbitrary inflation by requiring the model to classify quality into predefined score bands before assigning a number:
    - `EXCELLENT`: 85–95 (Clear structure, strong reasoning, detailed arguments)
    - `GOOD`: 70–84 (Clear structure, reasonable clarity, lacks depth or strong support)
    - `AVERAGE`: 50–69 (Basic structure, limited depth, generic or repetitive points)
    - `POOR`: 25–49 (Weak structure, vague or confusing content, minimal explanation)
    - `VERY SHORT`: 10–30 (Inputs under 40 words, lacks development)
    - `NONSENSICAL`: 0–15 (Incoherent, random, or meaningless text)
  - Produces sub-scores (Structure, Citations, Originality out of 100) alongside an overall score.

- **Dual-Engine Execution & Dynamic Routing:**
  - **Groq Cloud Engine:** High-speed cloud evaluation leveraging `openai/gpt-oss-120b` (or `qwen/qwen3.8-27b`) with vision processing for embedded figures and support for custom rubrics.
  - **Local Ollama Engine:** Privacy-first, offline evaluation serving a quantized Llama-3.2-3B-Instruct model (`writing-feedback`).
  - **Automatic Fallback:** If the local engine is selected but the input contains extracted images or a custom rubric, the system automatically routes the request to Groq, preserving uninterrupted execution.

- **Multimodal Document Parsing:**
  - Native parser extracting text and up to 3 embedded figures from `.txt`, `.md`, `.pdf` (via PyMuPDF), and `.docx` (via python-docx), filtering out tiny icons and extreme aspect ratios.

- **Evaluation Customization:**
  - **Constructive Mode** (supportive writing mentor) vs. **Strict Mode** (demanding academic peer reviewer).
  - **Custom Rubric Mode:** Disables standard headings to evaluate the draft strictly against user-provided rubric criteria.

---

## System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend Client (Browser)"]
        UI["Web Interface (index.html, app.js, style.css)"]
        InputText["Draft Input / Textarea"]
        FileUpload["File Uploader (.pdf, .docx, .txt, .md)"]
        Settings["Settings: Strict Mode, Citation Style, Rubric, Engine Toggle"]
    end

    subgraph Backend["FastAPI Application Server (server.py)"]
        Parser["Document Parser (extract_text_and_images)"]
        Router{"Engine Router"}
        RegexExtractor["Regex Score & Section Extractor"]
        FallbackScorer["Heuristic Fallback Scorer"]
    end

    subgraph CloudEngine["Cloud Inference Pipeline"]
        GroqClient["Groq Python SDK"]
        GroqAPI["Groq Cloud API (openai/gpt-oss-120b)"]
    end

    subgraph LocalEngine["Local Inference Pipeline"]
        OllamaClient["Ollama REST Client (localhost:11434)"]
        OllamaModel["writing-feedback:latest (Llama-3.2-3B Q4_K_M)"]
    end

    subgraph Output["Output Response"]
        JSONResp["JSON Response (Score, Sub-scores, Structured Feedback, Engine Used)"]
    end

    InputText --> UI
    FileUpload --> UI
    Settings --> UI
    UI -->|POST /api/parse-file| Parser
    Parser -->|Extracted Text & Images| UI
    UI -->|POST /api/feedback| Router

    Router -->|Engine == 'local' & No Images & No Rubric| OllamaClient
    Router -->|Engine == 'groq' OR Has Images OR Has Rubric| GroqClient

    GroqClient --> GroqAPI
    GroqAPI --> RegexExtractor

    OllamaClient --> OllamaModel
    OllamaModel --> RegexExtractor

    RegexExtractor -->|Parsed Scores & Headings| JSONResp
    RegexExtractor -.->|Unparseable Score Block| FallbackScorer
    FallbackScorer -.-> JSONResp

    JSONResp -->|Render Evaluation Report| UI
```

---

## Technology Stack

| Layer | Technologies & Libraries | Purpose |
|-------|--------------------------|---------|
| **Backend Framework** | Python 3.10+, FastAPI, Uvicorn | Asynchronous REST API routing, request validation, and static asset serving |
| **Data Validation** | Pydantic | Request schema validation (`DraftRequest`) |
| **Document Processing** | PyMuPDF (`fitz`), `python-docx`, Pillow (`PIL`) | Text and embedded image extraction from PDF and DOCX documents |
| **Cloud Inference** | Groq Python SDK, Python-dotenv | Cloud LLM inference with zero temperature ($T=0.0$) |
| **Local Inference** | Ollama, Requests | Offline, local inference via HTTP POST requests to `localhost:11434` |
| **Fine-Tuning Pipeline** | Unsloth, Hugging Face TRL (`SFTTrainer`), PEFT, Datasets | Parameter-Efficient Fine-Tuning pipeline scripts (QLoRA) |
| **Model Quantization** | Llama.cpp / GGUF (Q4_K_M) | 4-bit quantized local model execution |
| **Frontend** | Vanilla HTML5, CSS3, JavaScript (ES6+) | Modern responsive interface with no external runtime bundle dependencies |

---

## Project Folder Structure

```
writing-feedback-assistant/
├── .env.example                      # Template for environment variables
├── .gitignore                        # Git exclusion rules (ignores .env, .gguf, .safetensors, venv)
├── 1_generate_dataset.py             # Synthetic training data generation script
├── 2_train.py                        # QLoRA fine-tuning pipeline script (Unsloth)
├── 3_export_gguf.py                  # GGUF export script for Ollama deployment
├── Modelfile                         # Ollama model definition referencing local GGUF weights
├── README.md                         # Project documentation
├── app.js                            # Frontend application logic and DOM handling
├── app.py                            # Streamlit exploratory prototype
├── dataset.jsonl                     # Synthetic training dataset (130 KB)
├── index.html                        # Application interface markup
├── requirements.txt                  # Python dependencies
├── server.py                         # FastAPI backend server with dual-engine routing
├── style.css                         # Application styling and responsive UI
├── docs/                             # Extended project documentation
│   └── experimental_evaluation.md    # Comprehensive empirical benchmark report & analysis
├── results/                          # Experimental artifacts and outputs
│   ├── figures/                      # Seven high-resolution evaluation figures (300 DPI)
│   └── reports/                      # Evaluation datasets (CSV) and summary reports
├── screenshots/                      # Verified UI evaluation screenshots
│   ├── 01_landing_page.png
│   ├── 02_academic_writing_evaluation.png
│   ├── 03_poor_writing_evaluation.png
│   └── 04_nonsensical_input_evaluation.png
└── lora_adapter/                     # Fine-tuning configuration & metadata (binary weights excluded)
    ├── adapter_config.json           # LoRA rank and module configuration (r=8, alpha=8)
    ├── chat_template.jinja           # Jinja chat formatting template
    ├── tokenizer_config.json         # Tokenizer configuration
    └── README.md                     # Adapter documentation
```

> **Exclusion of Large Model Binaries:** In accordance with standard Git repository best practices, large binary files (`*.gguf`, `*.safetensors`, `tokenizer.json`) and virtual environments (`venv/`) are excluded via `.gitignore`. The repository contains all configuration files, code, and prompts required to run the application immediately with Groq.

---

## Installation Guide (Windows)

The application can be run immediately using the **Groq Cloud** engine without needing local model weights.

### 1. Prerequisites
- **Operating System:** Windows 10 or 11 (64-bit)
- **Python:** Python 3.10, 3.11, 3.12, or 3.13
- **Git:** Git for Windows
- **Ollama (Optional):** Required only if running local offline inference ([ollama.com](https://ollama.com))

### 2. Clone the Repository
```powershell
git clone https://github.com/Mokshi051/Feedback-AI-Academic-Writing-Evaluator.git
cd Feedback-AI-Academic-Writing-Evaluator
```

### 3. Create and Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\activate
```

### 4. Install Dependencies
```powershell
# Core project dependencies:
pip install -r requirements.txt

# Optional: If you plan to run local GPU fine-tuning scripts:
# pip install torch --index-url https://download.pytorch.org/whl/cu121
```

---

## Environment Configuration

A Groq Cloud API key is required to use the cloud evaluation engine.

1. Create a `.env` file from the template:
   ```powershell
   copy .env.example .env
   ```
2. Open `.env` and set your API key:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```
   *(Obtain a free API key at [console.groq.com](https://console.groq.com)).*

---

## Running the Application

With your virtual environment activated:

```powershell
python server.py
```

Or using Uvicorn:
```powershell
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

Open your browser and navigate to:
```
http://127.0.0.1:8000
```

---

## Models & Inference Engines

Feedback AI is designed to support two distinct inference paths:

1. **Active Groq Cloud Engine (`server.py`):**
   - The application codebase is configured to use `openai/gpt-oss-120b` via the Groq API.
   - During our systematic 27-test benchmark evaluation, `qwen/qwen3.8-27b` was utilized to record baseline cloud metrics.
   - Operates with vision support (evaluates text and extracted diagrams simultaneously) and supports custom rubric mode.

2. **Local Model Engine (`Modelfile`):**
   - The local engine uses **Llama-3.2-3B-Instruct** quantized to 4-bit (`llama-3.2-3b-instruct.Q4_K_M.gguf`), registered under Ollama as `writing-feedback`.
   - Text-only inference with zero reliance on external network connections.
   - *Note on Fine-Tuning Scripts:* The repository includes exploratory scripts (`1_generate_dataset.py`, `2_train.py`, `3_export_gguf.py`) that demonstrate a QLoRA fine-tuning pipeline using Unsloth. In the absence of published training check-point logs, these scripts serve as reproducible research assets.

---

## Local Ollama Setup (Llama-3.2-3B)

To enable the "Local (fine-tuned)" option in the UI:

1. Install and start [Ollama](https://ollama.com).
2. Place the model weights file `llama-3.2-3b-instruct.Q4_K_M.gguf` in the repository root directory.
3. Build the Ollama model instance using the provided `Modelfile`:
   ```powershell
   ollama create writing-feedback -f Modelfile
   ```
4. Confirm model availability:
   ```powershell
   ollama list
   ```
5. Run `python server.py` and select **Local (fine-tuned)** from the model dropdown.

---

## Experimental Evaluation Summary

> 📊 **Detailed Empirical Report & Visualizations:**  
> For the complete 27-test empirical benchmark methodology, paired cloud vs. local latency profiles, and all seven high-resolution evaluation figures, see the dedicated [Experimental Evaluation Report](docs/experimental_evaluation.md). Raw CSV datasets and figures are cataloged under [`results/`](results/).

An empirical evaluation was conducted using a synthetic benchmark dataset of **27 test cases** across 11 distinct academic writing quality categories (ranging from published-grade excerpts to nonsensical word sequences).

### 1. Benchmark Execution & Latency

| Evaluation Metric | Groq Cloud (`qwen/qwen3.8-27b`) | Local Ollama (`writing-feedback:latest`) |
|-------------------|:-------------------------------:|:---------------------------------------:|
| **Total Test Inputs** | 27 | 10 (representative comparison subset) |
| **Execution Success Rate** | **96.3% (26 / 27)** | **100.0% (10 / 10)** |
| **API / Execution Failures** | 1 (HTTP 503 capacity error on `TC_GOOD_03`) | 0 (0.0%) |
| **Median Response Latency** | **1.43 seconds** | **78.09 seconds** |
| **Mean Response Latency** | **8.60 seconds** | **76.25 seconds** |
| **Latency Range (Min – Max)** | 0.63s – 66.66s | 63.43s – 100.75s |
| **Heading Completeness** | **100.0%** (26/26 successful runs) | **100.0%** (10/10 runs) |

### 2. Scoring Behavior vs. Test Design Labels

> **Distinction Between Execution Success and Scoring Accuracy:**
> While the evaluation pipeline achieved a **96.3% technical execution success rate** with 100% heading completeness, the model's numerical scores demonstrated significant grading strictness and compression:
> - Test categories such as "Excellent" and "Good" were heuristic **test design labels**, not independently validated human ground truth.
> - The cloud model strictly penalized inputs, with scores capped between **5 and 55 out of 100**.
> - Inputs designed as "Excellent" received scores of 45–55 (classified into `AVERAGE` or `POOR`), and "Good" inputs scored 40.
> - Consequently, **perfect score-band compliance was not observed against the design labels**. The system exhibited conservative, rigorous grading rather than lenient score inflation.

### 3. Score Consistency & Repeatability

Five representative samples across quality tiers were tested across repeated evaluation runs ($T=0.0$):

| Test Sample | Category Label | Completed Runs ($n$) | Scores Observed | Mean Score | Std Dev ($\sigma$) | Repeatability Finding |
|-------------|----------------|:--------------------:|:---------------:|:----------:|:------------------:|:---------------------:|
| `TC_EXC_01` | Excellent | **5 of 5** | 55, 55, 55, 55, 55 | **55.0** | **0.00** | Identical scoring across all runs |
| `TC_GOOD_01` | Good | **5 of 5** | 40, 40, 40, 40, 40 | **40.0** | **0.00** | Identical scoring across all runs |
| `TC_AVG_01` | Average | **4 of 5** | 45, 50, 50, 50 *(Run 2 unparseable)* | **48.75** | **2.17** | Minor variance (45 vs 50) |
| `TC_POOR_01` | Poor | **5 of 5** | 30, 30, 30, 30, 30 | **30.0** | **0.00** | Identical scoring across all runs |
| `TC_SHORT_01` | Very Short | **4 of 5** | 10, 10, 10, 10 *(Run 1 unparseable)* | **10.0** | **0.00** | Identical scoring across valid runs |

*Note: For `TC_AVG_01` and `TC_SHORT_01`, one run produced an irregular output format where the score block could not be extracted via regex, resulting in 4 completed observations rather than 5.*

### 4. Edge-Case Discrimination
- **Nonsensical Inputs (`TC_NONSENSE_01`, `TC_NONSENSE_02`):** Correctly identified and penalized with scores of **5/100** (Groq) and **0/100** (Ollama).
- **Very Short Inputs (`TC_SHORT_01`, `TC_SHORT_02`):** Assigned **10/100** (`VERY_SHORT`) by Groq.
- **Uncited Drafts (`TC_NOCITE_01`, `TC_NOCITE_02`):** Successfully isolated citation deficiencies, assigning $0/100$ in the Citations sub-score while evaluating Structure separately.

---

## Application Screenshots

The following verified screenshots demonstrate the running application:

### 1. Landing Interface & Draft Workspace
The interactive editor allows drafting or uploading documents (`.txt`, `.pdf`, `.docx`) alongside configurable evaluation parameters:
![Landing Page](screenshots/01_landing_page.png)

### 2. High-Quality Academic Evaluation
Evaluation of an empirical academic excerpt with citations, displaying overall score, sub-scores, and structured feedback:
![Academic Writing Evaluation](screenshots/02_academic_writing_evaluation.png)

### 3. Informal / Low-Quality Writing Evaluation
Diagnostic feedback on an informal, unsubstantiated claim receiving a 20% score with clear recommendations for improvement:
![Poor Writing Evaluation](screenshots/03_poor_writing_evaluation.png)

### 4. Edge-Case Handling (Nonsensical Text)
Robust edge-case detection handling random word sequences without crashing or inflating scores:
![Nonsensical Input Evaluation](screenshots/04_nonsensical_input_evaluation.png)

---

## Limitations

1. **Synthetic Evaluation Dataset:** The empirical results were gathered using synthetic test cases; evaluation on a diverse corpus of genuine student submissions is required for broader pedagogical validation.
2. **Local CPU Inference Latency:** Local Ollama inference requires 60–100 seconds per submission on standard consumer CPUs.
3. **Absence of Web Plagiarism Matching:** The originality dimension evaluates rhetorical depth and authentic voice; it does not crawl the web or query institutional databases for matching text.
4. **Cloud Rate Limits:** Cloud-based inference depends on Groq service availability and token rate allowances.
5. **Score Parsing Irregularities:** Variations in LLM response formatting can occasionally prevent regex score extraction, triggering fallback scoring routines.

---

## Future Enhancements

- **External Citation Verification:** Integrate Crossref, Semantic Scholar, and OpenAlex APIs for real-time bibliographic reference validation.
- **Optimized Local Inference:** Deploy local models using vLLM or TensorRT-LLM to achieve low-latency local execution on consumer GPUs.
- **Learning Management System (LMS) Integration:** Implement LTI 1.3 standards to integrate directly into platforms such as Canvas, Moodle, and Blackboard.
- **Multi-Turn Revision Mode:** Support interactive follow-up dialogues where students can ask clarifying questions regarding specific diagnostic feedback.

---

## References & Software Acknowledgements

- **FastAPI:** [https://fastapi.tiangolo.com](https://fastapi.tiangolo.com)
- **Groq Cloud Python SDK:** [https://github.com/groq/groq-python](https://github.com/groq/groq-python)
- **Ollama:** [https://ollama.com](https://ollama.com)
- **PyMuPDF:** [https://pymupdf.readthedocs.io](https://pymupdf.readthedocs.io)
- **python-docx:** [https://python-docx.readthedocs.io](https://python-docx.readthedocs.io)
- **Meta Llama 3.2:** [https://ai.meta.com/llama](https://ai.meta.com/llama)
- **Unsloth:** [https://github.com/unslothai/unsloth](https://github.com/unslothai/unsloth)

---

## License

This project is an academic research and final-year engineering prototype. All rights reserved by the author.
