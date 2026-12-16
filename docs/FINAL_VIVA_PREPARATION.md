# Final Viva Preparation Guide (52 Questions & Answers)

**Project:** Mathematical Theorem Prover AI (MathProof AI)  
**Student:** Gagan Rajoria (Roll No.: 2415500176, 5th Sem B.Tech CSE AI & ML)  
**Faculty Mentor:** Anushka Shukla Ma'am | **University:** GLA University, Mathura (2026–2027)

---

## Part A: Project Overview & Core Concepts (Q1–Q10)
1. **What is Mathematical Theorem Prover AI (MathProof AI)?**  
   It is an AI-powered automated mathematical proof generation and formal verification system that accepts theorems in English or Lean 4 syntax, generates step-by-step proofs, and formally verifies them using the Lean 4 kernel.
2. **What problem does this project solve?**  
   Conventional AI chatbots (like ChatGPT) generate fluent math text that can contain subtle algebraic errors or hallucinated lemmas. Conversely, Lean 4 is 100% sound but requires manual tactic scripting. MathProof AI bridges both.
3. **What is the difference between this project and ChatGPT?**  
   ChatGPT predicts text probabilistically without a proof checker and can falsely claim a wrong proof is right. MathProof AI never marks a theorem `VERIFIED` unless the deterministic Lean 4 kernel independently typechecks the formal proof without `sorry` or `admit`.
4. **What is the core design principle of the system?**  
   Strict separation of concerns: AI/search acts only as an untrusted *proposal generator*, while Lean 4 acts as the sole *verification authority*.
5. **What is formal verification?**  
   Checking a mathematical proof mechanically against formal logic and dependent type theory rules so no logical gaps or unstated assumptions can slip through.
6. **What is Lean 4?**  
   Lean 4 is a modern interactive theorem prover and functional programming language built on dependent type theory with a small trusted kernel.
7. **What is Mathlib?**  
   Mathlib4 is Lean 4's community mathematical library containing real numbers (`ℝ`), complex numbers (`ℂ`), and tactics like `ring`, `linarith`, and `norm_num`.
8. **What happens if a user enters a false mathematical statement?**  
   Every candidate proof fails Lean 4 typechecking, so the system returns `NOT VERIFIED` and never outputs a `VERIFIED` badge.
9. **Who are the intended users of MathProof AI?**  
   Undergraduate students, educators, and learners who want readable step-by-step proofs backed by real formal verification.
10. **Does the project require any paid API or GPU?**  
    No. It runs completely locally and offline on a standard student laptop (8–16 GB RAM) without any paid subscription or GPU.

## Part B: Dataset & Preprocessing (Q11–Q18)
11. **What datasets are used in this project?**  
    A unified **754-record** dataset combining:
    - **Custom Undergraduate Benchmark (Section 3.4):** 350 locally authored problems (100 Arithmetic, 100 Algebra, 50 Number Theory, 50 Logic, 50 Induction)
    - **MiniF2F (Lean 4):** 250 competition problems (125 `valid`, 125 `test`)
    - **Mathematics in Lean (MIL):** 65 intermediate problems
    - **NNG4 (Natural Number Game):** 56 basic natural number problems
    - **Formal-IMO:** 33 IMO formalizations
12. **How do you distinguish externally collected data from locally generated data?**  
    Every record has `source_name`, `source_url`, `source_revision`, and `annotation_origin`. The 350 undergraduate problems are explicitly labeled `locally_authored_undergraduate_benchmark`, never as external downloads.
13. **How was data preprocessing performed?**  
    `scripts/download_dataset.py` and `scripts/enrich_display_titles.py` use Pandas to drop missing declarations, deduplicate by `theorem_name`, normalize mathematical symbols, add human-readable `display_title` labels, and export clean CSV and JSONL files.
14. **Why are `sorry` and `admit` never stored as reference proofs?**  
    In Lean, `sorry` is a placeholder that skips proving a goal. Treating `sorry` as a valid proof would be dishonest, so `reference_proof` is left empty for unproved MiniF2F/Formal-IMO statements.
15. **How do you prevent data leakage between retrieval and evaluation?**  
    All `252` records with `evaluation_split == 'test'` are excluded from the FAISS retrieval index (`516` indexed documents have `0` overlap with the `test` split).
16. **Why did you add `display_title` to the dataset?**  
    Raw identifiers like `ug_nt_001` or `nng4_add_comm` are confusing for students. `display_title` shows readable titles (e.g., *Divisibility by 4 Implies Divisibility by 2*) while preserving raw IDs inside *View Details*.
17. **What are the three difficulty levels?**  
    `Basic` (305 records, default on Home & Library), `Intermediate` (319 records), and `Advanced` (130 records).
18. **What is `data/knowledge_base.json`?**  
    A curated set of 14 foundational Lean 4 Core and Mathlib definitions/lemmas (even/odd, divisibility, commutativity, associativity, distributivity, inequalities, logic, induction) used in retrieval.

## Part C: Machine Learning, NLP & Retrieval (Q19–Q28)
19. **How is NLP used in the pipeline?**  
    `backend/nlp_processor.py` normalizes English math phrasings (e.g., "adding" → "sum of", "whole numbers" → "natural number") and extracts variables, number types (`Nat`, `Int`, `Real`, `Prop`), quantifiers, operators, assumptions, and goals.
20. **What is TF-IDF?**  
    Term Frequency–Inverse Document Frequency converts theorem text into sparse numerical vectors that highlight words important to a specific theorem while down-weighting common words.
21. **How is Logistic Regression used?**  
    `backend/classifier.py` trains a Scikit-learn `TfidfVectorizer` + `LogisticRegression` pipeline on the 754-record dataset (603 train / 151 test) to classify theorems into 6 domains (`Arithmetic`, `Algebra`, `Number Theory`, `Logic`, `Induction`, `Inequalities`).
22. **Why is the classifier accuracy (`82.78%`) called "weak-label accuracy"?**  
    Because the original repositories do not provide unified domain labels, our preprocessing script derived domain labels using transparent keyword/naming rules. Thus the `82.78%` accuracy measures agreement with rule-derived weak labels, **not** mathematical proof accuracy.
23. **What are Sentence Transformers and embeddings?**  
    We use `sentence-transformers/all-MiniLM-L6-v2` to encode mathematical statements into 384-dimensional dense vectors where semantically similar theorems sit close together.
24. **What is FAISS and why is it used?**  
    FAISS (Facebook AI Similarity Search) performs fast vector similarity search. We use `faiss.IndexFlatIP` on L2-normalized embeddings, which computes exact cosine similarity in milliseconds.
25. **What is cosine similarity?**  
    The dot product of two unit-normalized vectors, measuring directional similarity from `-1` to `1`. A high score means high semantic relevance, **not** mathematical validity.
26. **What happens if Sentence Transformers or FAISS is unavailable?**  
    `backend/retriever.py` automatically falls back to NumPy cosine similarity or Scikit-learn TF-IDF cosine similarity.
27. **What is RAG (Retrieval-Augmented Generation) in this project?**  
    Top-5 retrieved lemmas and similar non-test theorems are passed into both the Gemini prompt (when configured) and the offline tactic ranker (`recommended_tactics`) to guide proof search.
28. **How does retrieved knowledge actually influence offline proof generation?**  
    `backend/proof_search.py` extracts `recommended_tactics` from the top-3 retrieved knowledge base entries and tests them alongside domain-specific tactics.

## Part D: Formalization, Proof Search & Lean 4 Verification (Q29–Q40)
29. **How does natural-language formalization work without an API key?**  
    `backend/formalizer.py` uses structured semantic patterns that recognize equivalent English phrasings, preserve variable names and number types (`Nat` vs `Int` vs `Real`), and translate equations like `(a+b)^2 = a^2+2ab+b^2`.
30. **Why is "freezing the formal statement" critical?**  
    Once the input is translated into a Lean 4 proposition, it is locked. The proof generator can only supply tactics after `:= by` and cannot alter the theorem statement to cheat.
31. **What bug did you discover and fix in `Real` vs `Int` formalization?**  
    Legacy history record `#5` silently substituted `Int` for `Real` in *"Square of a non-negative real number is non-negative"*. We fixed `formalizer.py` to preserve `Real` and return `UNSUPPORTED ENVIRONMENT` in Lean 4 Core mode, and flagged the legacy DB record.
32. **What is Offline AI-assisted Proof Search?**  
    When no `GEMINI_API_KEY` is configured, `backend/proof_search.py` inspects the formal goal structure, incorporates retrieved knowledge tactics, and iteratively tests Lean 4 Core tactics (`omega`, `simp`, `decide`, `rfl`, `ac_rfl`, `induction`, `Int.mul_add`, etc.).
33. **How does the error feedback loop work?**  
    If Lean 4 rejects a candidate, `backend/lean_verifier.py` captures `stdout`/`stderr` compiler diagnostics (e.g., type mismatch, unsolved goal) and feeds them into the next attempt (up to 3–5 attempts).
34. **How does the verifier block cheating like `sorry` or `axiom`?**  
    `validate_candidate_tactics()` rejects `sorry`, `admit`, `sorryAx`, `axiom`, `unsafe`, `IO`, `import`, `#eval`/`#check`, and extra `theorem`/`lemma`/`def` declarations before Lean runs, and `verify_lean_proof()` also checks Lean output for `'sorry'` warnings.
35. **Why use `subprocess.run(..., shell=False)` with `TemporaryDirectory`?**  
    `shell=False` prevents shell injection attacks, temporary directories isolate each verification run, and `timeout=30` prevents infinite loops.
36. **What is the current status of Gemini / LLM integration?**  
    `backend/ai_generator.py` implements `google-genai` structured JSON prompting, but since no `GEMINI_API_KEY` is configured in `.env`, the active runtime mode is truthfully labeled **Offline AI-assisted Proof Search**.
37. **What is the current status of Lean 4 and Mathlib?**  
    Lean `v4.36.0` Core is installed and operational. Full Mathlib4 (~3–5 GB cache) is not installed locally, so Mathlib-dependent MiniF2F/Real problems are labeled `Mathlib Required` / `UNSUPPORTED ENVIRONMENT`.
38. **How is the "Sum of first n natural numbers" proved in Lean 4 Core?**  
    Formalized as `∀ n : Nat, 2 * (List.sum (List.range (n + 1))) = n * (n + 1)` and proved using `induction n` with `List.range_succ` and `omega`.
39. **How do you generate human-readable explanations?**  
    `backend/explainer.py` generates structured `Given`, `To Prove`, `Step 1..N`, and `Conclusion` explanations consistent with the formal statement and actual verification outcome.
40. **Why shouldn't an unverified proof ever have a "Hence proved" explanation?**  
    If `final_status != "VERIFIED"`, `explainer.py` explicitly states that formal verification did not succeed so the user is never misled.

## Part E: Architecture, Files, Data Flow & Evaluation (Q41–Q52)
41. **Explain the responsibility of each main backend file:**
    - `main.py`: FastAPI REST API routes and static frontend serving.
    - `config.py`: Central paths, environment variables, and Lean binary discovery.
    - `backend/nlp_processor.py`: Tokenization, entity/type/assumption extraction.
    - `backend/classifier.py`: TF-IDF + Logistic Regression domain predictor.
    - `backend/formalizer.py`: NL-to-Lean 4 translation and proposition freezing.
    - `backend/retriever.py`: `all-MiniLM-L6-v2` + FAISS `IndexFlatIP` semantic search.
    - `backend/ai_generator.py`: Optional Google Gemini API integration.
    - `backend/proof_search.py`: Offline retrieval-guided tactic candidate generator.
    - `backend/lean_verifier.py`: Sandboxed Lean 4 subprocess runner + security guards.
    - `backend/explainer.py`: Step-by-step human-readable mathematical explanation generator.
    - `backend/proof_engine.py`: End-to-end orchestrator + retry loop.
    - `backend/database.py`: SQLite persistence (`theorems`, `proof_attempts`, `evaluation_results`).
    - `backend/evaluator.py`: 3-tier held-out benchmark evaluator + Matplotlib charts.
42. **Trace the complete data flow for "Sum of two odd integers is even":**
    1. User submits text on Home → `POST /api/prove` in `main.py`.
    2. `nlp_processor.py` detects `Int`, parity assumptions, and addition.
    3. `classifier.py` predicts domain `Number Theory`.
    4. `formalizer.py` freezes `∀ a b : Int, (∃ k : Int, a = 2 * k + 1) → (∃ m : Int, b = 2 * m + 1) → ∃ s : Int, a + b = 2 * s`.
    5. `retriever.py` queries FAISS for top-5 similar lemmas (e.g., *Sum of Two Odd Integers is Even*).
    6. `proof_search.py` generates `intro a b ⟨k, hk⟩ ⟨m, hm⟩; exact ⟨k + m + 1, by omega⟩`.
    7. `lean_verifier.py` runs `lean` (`exit_code == 0`, zero `sorry`) → `VERIFIED`.
    8. `explainer.py` builds the 4-step algebraic proof; `database.py` saves the run to `theorem_prover.db`; UI renders the timeline.
43. **Why did you use FastAPI and SQLite instead of React/PostgreSQL?**  
    FastAPI + HTML/CSS/JS + SQLite keeps the stack lightweight, zero-config, fast on a student laptop, and easy to explain without Node.js or database server setup.
44. **What are `Pass@1` and `Pass@3`?**  
    The percentage of benchmark problems verified on the first attempt (`Pass@1`) or within at most 3 attempts (`Pass@3`).
45. **What were your actual 3-tier benchmark results (`seed=42`, `n=30`)?**  
    - **Basic (`n=10`, NNG4):** `70.0%` (`7/10` verified, `Pass@1 = 70.0%`)
    - **Intermediate (`n=8`):** `0.0%` (`6/8` require Mathlib)
    - **Advanced (`n=12`, MiniF2F):** `0.0%` (`12/12` require Mathlib)
    - **Overall (`n=30`):** `23.33%` (`7/30` verified)
46. **Why did Intermediate and Advanced benchmarks score 0%?**  
    Because those MiniF2F/MIL problems use Mathlib symbols (`Real`, `Complex`, `Finset`, `ring`) that do not exist in Lean 4 Core without Mathlib4 installed.
47. **Why are `Retrieval Precision@K` and `Explanation Quality` not reported as numbers?**  
    Because we have no human-annotated relevance judgments or expert rubric scores; per academic integrity, we do not fabricate unmeasured metrics.
48. **What were your PyTest results?**  
    All automated tests in `tests/` (including `TC-01` through `TC-05`, 13 valid Basic/Intermediate theorems, 4 false-statement rejections, security guards, and API/DB checks) pass.
49. **How is the frontend designed?**  
    Responsive Light/Dark UI (`MathProof AI`) with collapsible sidebar, Home workspace, Theorem Library (754 records), Proof History, Model Performance (5 Chart.js charts + Confusion Matrix), and About Project.
50. **What are the main limitations of the current system?**  
    1) Lean 4 Core mode lacks full Mathlib4; 2) No live LLM key is configured, so arbitrary NL formalization relies on structured patterns or direct Lean 4 input.
51. **What is the future scope?**  
    Installing Mathlib4 cache (`lake exe cache get`), adding a local/API LLM for open-ended formalization, and Monte Carlo Tree Search over tactic states.
52. **How do you start the application in one command?**  
    Run `.venv/bin/python start.py` and open `http://127.0.0.1:8000`.
