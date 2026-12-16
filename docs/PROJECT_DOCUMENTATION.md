# Project Documentation: Mathematical Theorem Prover AI

## 1. Abstract
Mathematical Theorem Prover AI is an automated mathematical proof generation and formal verification system built for third-year B.Tech CSE (AIML) coursework at GLA University, Mathura. Unlike conventional AI chatbots that may produce plausible-looking but logically invalid proofs, this system combines Natural Language Processing (NLP), Machine Learning (TF-IDF + Logistic Regression), Semantic Retrieval (`all-MiniLM-L6-v2` embeddings), and Google Gemini / Offline Tactic Search with **Lean 4 formal verification**. A proof is labeled `VERIFIED` only after Lean 4 independently typechecks it without `sorry`, `admit`, or unauthorized axioms.

## 2. Introduction
Automated theorem proving bridges artificial intelligence and formal methods. While Large Language Models excel at informal reasoning and tactic suggestion, formal proof assistants like Lean 4 guarantee mathematical soundness through a small trusted kernel.

## 3. Problem Statement
1. LLMs frequently hallucinate invalid algebraic or logical steps.
2. Users need a unified interface that accepts both natural-language math questions and Lean 4 propositions, retrieves relevant lemmas, generates candidate proofs, verifies them formally, and refines failed attempts using real compiler errors.

## 4. Objectives
- Collect and preprocess a real Lean 4 mathematical benchmark dataset (`MiniF2F`).
- Implement an ML domain classifier and semantic retrieval pipeline.
- Integrate Google Gemini AI (with a functional offline tactic search fallback).
- Enforce strict Lean 4 formal verification with security/soundness guards.
- Persist all theorem runs and proof attempts in SQLite and evaluate on a held-out test sample.

## 5. Dataset
- **Source:** `google-deepmind/miniF2F` (Apache-2.0, commit `f0a20e14c1eeccd859d51bb4c2b3ee487889c303`).
- **Size:** 250 processed records (125 `valid`, 125 `test`), parsed from 500 declarations in `MiniF2F/Valid.lean` and `MiniF2F/Test.lean`.
- **Files:** `data/processed/theorems.csv`, `data/processed/theorems.jsonl`, `data/dataset_metadata.json`, `data/knowledge_base.json`.
- **Leakage Control:** `test` split problems are excluded from the semantic retrieval index.

## 6. Data Preprocessing
`scripts/download_dataset.py` uses Pandas to drop missing `theorem_name`/`formal_statement` rows, deduplicate by `theorem_name`, normalize whitespace, leave `reference_proof` empty (never treating `sorry` as a proof), and assign transparent weak domain labels.

## 7. Exploratory Data Analysis
Weak-label domain distribution across the 250-record MiniF2F subset:
- Number Theory: 102
- Algebra: 85
- Inequalities: 55
- Arithmetic: 6
- Logic: 2

Difficulty tiers (rule-derived from competition prefix): Introductory (153), Intermediate (68), Competition (29).

## 8. Machine Learning Model
`backend/classifier.py` trains a Scikit-learn `Pipeline` (`TfidfVectorizer(ngram_range=(1,2), max_features=3000)` + `LogisticRegression(class_weight="balanced")`) on an 80/20 stratified split (200 train / 50 test).
- **Observed Metrics (on weak rule-based labels):** Accuracy = `0.76`, Weighted Precision = `0.827`, Weighted Recall = `0.76`, Weighted F1 = `0.7799`.
- **Disclosure:** These metrics reflect agreement with rule-derived weak labels, not manually verified ground truth.

## 9. Semantic Retrieval
`backend/retriever.py` encodes 139 documents (14 knowledge base entries + 125 `valid` split theorems) using `sentence-transformers/all-MiniLM-L6-v2` (with automatic TF-IDF cosine similarity fallback) and persists the index in `models/retriever_index.joblib`.

## 10. Retrieval-Augmented Generation (RAG)
Top-5 retrieved knowledge base entries and `valid` theorems are passed to `backend/ai_generator.py` (when `GEMINI_API_KEY` is set) or `backend/proof_search.py` (in Offline Retrieval and Tactic Search mode) to rank and generate Lean 4 tactics.

## 11. Lean 4 Verification
`backend/lean_verifier.py` uses Lean `v4.36.0` via `subprocess.run(..., shell=False)` on temporary `.lean` files. Before execution, it rejects `sorry`, `admit`, `sorryAx`, `axiom`, `unsafe`, `IO`, `import`, `#eval`/`#check`, and extra `theorem`/`lemma` declarations. The proposition is frozen before proof generation.

## 12. System Architecture
```mermaid
flowchart LR
    U["User Input"] --> NLP["NLP Processor"]
    NLP --> CLF["TF-IDF + LogisticRegression"]
    CLF --> FORM["Formalizer (Frozen Statement)"]
    FORM --> RET["Semantic Retriever (MiniLM)"]
    RET --> GEN["Gemini RAG / Offline Search"]
    GEN --> LEAN["Lean 4 Verifier"]
    LEAN -->|"Error"| GEN
    LEAN -->|"Result"| DB["SQLite & Dashboard"]
```

## 13. Implementation
- Backend: `main.py`, `config.py`, `backend/{nlp_processor,formalizer,classifier,retriever,ai_generator,proof_search,lean_verifier,proof_engine,database,evaluator}.py`
- Frontend: `frontend/{index.html,style.css,script.js}`
- Scripts: `scripts/{download_dataset,train_model,build_index,evaluate}.py`

## 14. Testing
16 PyTest unit and integration tests in `tests/` (`test_formalizer.py`, `test_retriever.py`, `test_verifier.py`, `test_api.py`) — all 16 passed.

## 15. Actual Results
- **Benchmark Evaluation (`seed=42`, `n=12` from `test` split, Lean 4 Core offline mode):**
  - Proof Success Rate: `0.0%` (0/12 verified, 12 failed typechecking due to Mathlib dependencies like `Real`, `Complex`, `Finset`, `answer`)
  - Avg Proof Time: `5.024s`, Avg Attempts: `3.0`
- **Core Undergraduate Demonstration Theorems (Lean 4 Core):**
  - Sum of two even integers is even -> `VERIFIED`
  - Sum of two odd integers is even -> `VERIFIED`
  - Addition of natural numbers is commutative -> `VERIFIED`
  - If P and Q are true, then Q and P are true -> `VERIFIED`
  - Square of a non-negative integer (`∀ x : Int, x ≥ 0 → x * x ≥ 0`) -> `VERIFIED`
  - False statement (`∀ n : Nat, n + 1 = n`) -> `NOT VERIFIED`

## 16. Limitations
- Full Mathlib4 cache (~3–5 GB) is not installed locally, so Mathlib-dependent MiniF2F problems fail in Lean 4 Core mode.
- Offline natural-language formalization uses curated templates; arbitrary NL statements require a configured Gemini API key or direct Lean 4 formal syntax.

## 17. Conclusion
The project delivers an end-to-end, honest, reproducible AI + Formal Verification system suitable for undergraduate AIML study and live demonstration.

## 18. References
1. Google DeepMind MiniF2F: https://github.com/google-deepmind/miniF2F
2. Lean 4 Manual: https://lean-lang.org/
3. Mathlib4: https://github.com/leanprover-community/mathlib4
4. Sentence-Transformers (`all-MiniLM-L6-v2`): https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
