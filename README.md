<div align="center">

# π MathProof AI — Mathematical Theorem Prover AI

**An AI-Based Automated Mathematical Proof Generation and Formal Verification System**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Lean 4](https://img.shields.io/badge/Lean%204-v4.36.0-6366F1)](https://lean-lang.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)

*Understand Mathematics. Generate Proofs. Verify Results.*

</div>

---

## Overview & Problem Statement

Conventional AI math chatbots generate fluent natural-language derivations probabilistically, making them prone to subtle algebraic errors, missing domain assumptions, and hallucinated lemmas. Conversely, standalone formal proof assistants such as **Lean 4** guarantee absolute mathematical soundness via dependent type theory, but require manual tactic scripting.

**MathProof AI** bridges this gap with a neuro-symbolic pipeline that separates **proof generation** from **formal verification**:
- A theorem receives a **`VERIFIED`** status **only** after the **Lean 4** kernel typechecks the exact frozen formal proposition without `sorry`, `admit`, `sorryAx`, or unauthorized axioms.
- The current default runtime operates **100% locally and offline** using **Offline AI-assisted Proof Search** (SymPy + NLP formalization, `all-MiniLM-L6-v2` + `FAISS IndexFlatIP` semantic retrieval, and dynamic Lean 4 tactic synthesis), with optional Google Gemini API integration when configured.

---

## Key Features

- **Natural Language & Lean 4 Formal Input:** Accepts ordinary English theorems, algebraic equations, and direct Lean 4 propositions across `Basic`, `Intermediate`, and `Advanced` tiers.
- **Generalizable SymPy + NLP Formalization:** Handles unseen constants, multi-variable parity/divisibility rules, and algebraic identities while strictly separating premises from conclusions and preserving number types (`Nat`, `Int`, `Real`, `Prop`).
- **Semantic Knowledge Retrieval (RAG):** Indexes curated definitions/lemmas and non-test dataset theorems using `sentence-transformers/all-MiniLM-L6-v2` and `faiss.IndexFlatIP` (with TF-IDF cosine similarity fallback).
- **Strict Lean 4 Soundness Guard:** Freezes the formal proposition prior to proof search, runs `lean` in a sandboxed subprocess (`shell=False`), audits `#print axioms target_theorem`, and rejects `sorry`, `admit`, `axiom`, `unsafe`, `IO`, and extra declarations.
- **Error-Feedback Refinement Loop:** Captures Lean compiler diagnostics and iteratively retries candidate tactics (1–5 attempts).
- **Modern Student-Friendly Web UI:** Responsive Light/Dark interface with collapsible sidebar, vertical step-by-step proof timeline, Theorem Library (754 records), SQLite Proof History, Model Performance analytics (Chart.js), and one-click macOS Desktop launcher.

---

## System Architecture & End-to-End Pipeline

```mermaid
flowchart LR
    A["User Input (English / Lean 4)"] --> B["NLP Processor"]
    B --> C["Domain Classifier (TF-IDF + Logistic Regression)"]
    C --> D["SymPy + NLP Formalizer (Frozen Proposition)"]
    D --> E["FAISS Retriever (all-MiniLM-L6-v2)"]
    E --> F["Dynamic Proof Generator (Offline Search / Optional Gemini)"]
    F --> G["Lean 4 Kernel + Axiom Check"]
    G -->|"VERIFIED"| H["Step-by-Step Explainer + SQLite Log"]
    G -->|"NOT VERIFIED (Diagnostics)"| I{"Attempts < Max?"}
    I -->|"Yes"| F
    I -->|"No"| H
```

---

## Technology Stack

| Layer | Technology | Role |
|---|---|---|
| **Backend & API** | Python 3.11+, FastAPI, Uvicorn, Pydantic | REST endpoints & static serving |
| **Formal Verifier** | Lean 4 (`v4.36.0`, Core mode) | Deterministic proof & axiom checking |
| **ML & NLP** | Scikit-learn (`TF-IDF` + `LogisticRegression`), SymPy, Pandas | Domain classification & symbolic parsing |
| **Vector Retrieval** | `sentence-transformers/all-MiniLM-L6-v2`, `FAISS (IndexFlatIP)` | Semantic lemma & theorem retrieval |
| **Optional LLM** | `google-genai` (optional via `GEMINI_API_KEY`) | Disabled by default; runs offline |
| **Database & UI** | SQLite (`sqlite3`), HTML5, CSS3, Vanilla JS, Chart.js | Audit history & interactive web app |
| **Testing** | PyTest, `httpx`, GitHub Actions CI | 62 automated unit, integration & soundness tests |

---

## Dataset Details & Licensing

The unified **754-record** dataset (`data/processed/theorems.csv` and `data/processed/theorems.jsonl`) combines:

| Source | Records | License | Notes |
|---|---|---|---|
| **Custom Undergraduate Benchmark (Section 3.4)** | 350 | MIT | Locally authored (`100` Arithmetic, `100` Algebra, `50` Number Theory, `50` Logic, `50` Induction) |
| **MiniF2F (Lean 4)** | 250 | Apache-2.0 | `125 valid`, `125 test` (`google-deepmind/miniF2F`) |
| **Mathematics in Lean (MIL)** | 65 | Apache-2.0 | `leanprover-community/mathematics_in_lean` |
| **NNG4 (Natural Number Game)** | 56 | Apache-2.0 | `leanprover-community/NNG4` |
| **Formal-IMO** | 33 | Apache-2.0 | `google-deepmind/formal-imo` |

- **Difficulty Split:** `Basic`: `305`, `Intermediate`: `319`, `Advanced`: `130`.
- **Leakage Control:** All `252` held-out `test` records are excluded from the `516`-document FAISS retrieval index (`0` overlap).

---

## Screenshots

| MathProof AI Home Workspace | Verified Step-by-Step Proof Result |
|---|---|
| ![Home Workspace](docs/screenshots/home.png) | ![Verified Proof Result](docs/screenshots/proof_result.png) |

---

## Installation & Setup

### 1. Prerequisites
- Python 3.11+ (`python3 --version`)
- Git
- [Elan / Lean 4](https://lean-lang.org/install/manual/):
  ```bash
  curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain stable
  ```

### 2. Clone & Install Dependencies
```bash
git clone <your-repo-url>
cd mathematical-theorem-prover-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Build Dataset, ML Classifier & FAISS Index
```bash
python scripts/download_dataset.py
python scripts/enrich_display_titles.py
python scripts/train_model.py
python scripts/build_index.py
```

### 4. Optional Environment Variables
```bash
cp .env.example .env
# Leave GEMINI_API_KEY empty to run in Offline AI-assisted Proof Search mode.
```

### 5. Run the Application
```bash
python start.py
```
Open **http://127.0.0.1:8000** in your browser.

---

## Actual Evaluation & Test Results

> **Metric Separation Note:** ML domain classification accuracy (evaluated on weak rule-derived domain labels) is reported separately from Lean 4 formal proof success rates. Unmeasured metrics (`Retrieval Precision@K`, `Explanation Quality`) are not fabricated.

- **Automated PyTest Suite (`pytest tests/ -v`):** **62 passed, 0 failed** (`103.05s`) using an isolated temporary SQLite database.
- **Domain Classifier (`TF-IDF + LogisticRegression`, `n=151` test, weak labels):** **82.78%** accuracy, **0.8357** weighted F1.
- **Held-Out Benchmark (`seed=42`, `Lean 4 Core` offline mode):**
  - **Basic (`n=10`, NNG4):** **80.0%** (`8/10` verified, `Pass@1 = 70.0%`, `Pass@3 = 80.0%`)
  - **Intermediate (`n=8`):** **12.5%** (`1/8` verified; `6/8` require Mathlib4)
  - **Advanced (`n=12`, MiniF2F):** **0.0%** (`12/12` require Mathlib4)
  - **Overall (`n=30`):** **30.0%** (`9/30` verified)
- **Unseen Theorem Evaluation (`n=13`, absent from dataset):**
  - **NL Formalization Success:** **100.0%** (`13/13`)
  - **Valid Proof Success:** **100.0%** (`10/10` verified; `Pass@1 = 90.0%`, `Pass@3 = 100.0%`)
  - **False Claim Rejection:** **100.0%** (`3/3` rejected as `NOT VERIFIED`)

---

## Current Limitations & Future Scope

- **Lean 4 Core vs. Full Mathlib4:** Full Mathlib4 (~3–5 GB cache) is not installed locally; theorems requiring `Real` (`ℝ`), `Complex` (`ℂ`), or Mathlib tactics (`ring`, `linarith`) return `UNSUPPORTED ENVIRONMENT` or fail typechecking rather than silently altering number types.
- **Offline Runtime:** Without a configured `GEMINI_API_KEY`, formalization uses SymPy + structured NLP patterns rather than generative LLM inference.
- **Future Scope:** Precompiled Mathlib4 cache integration (`lake exe cache get`), local/API LLM formalization, and Monte Carlo Tree Search over tactic states.

---

## Author & Academic Acknowledgements

- **Author:** Gagan Rajoria (University Roll No.: `2415500176`)
- **Course:** B.Tech CSE (AI & ML), 5th Semester — JOVAC Project (Session `2026–2027`)
- **Faculty Mentor:** Anushka Shukla Ma'am
- **Institution:** Department of Computer Engineering & Applications, IET, GLA University, Mathura
- **Acknowledgements:** Lean 4 & Mathlib communities, Google DeepMind (`MiniF2F`, `Formal-IMO`), `NNG4`, `Mathematics in Lean`, and `Sentence-Transformers` / `FAISS`.
