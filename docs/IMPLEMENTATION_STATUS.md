# Implementation Status Report (MathProof AI)

## Completed Features
- **Safe Backup:** Pre-upgrade snapshot saved in `backups/pre_upgrade/`.
- **Unified 3-Tier Dataset (`scripts/download_dataset.py`):** 367 real records (`Basic`: 56 from NNG4, `Intermediate`: 214 from MIL + introductory MiniF2F, `Advanced`: 97 from MiniF2F). Held-out `test` split (149 records) is excluded from the retrieval index.
- **ML Pipeline:**
  - `TF-IDF + LogisticRegression` classifier retrained on 367 records (`293` train / `74` test; weak-label accuracy `68.92%`, weighted F1 `0.6892`).
  - `sentence-transformers/all-MiniLM-L6-v2` semantic retriever (running offline via `HF_HUB_OFFLINE=1` over 232 non-test documents).
- **NLP, Formalization & Human-Readable Explanations:**
  - Supports natural-language variations, algebraic identities (`(a+b)^2`, `(a-b)^2`, `a^2-b^2`, sum of first `n` naturals), and step-by-step explanations (`Given`, `To Prove`, `Proof Steps`, `Conclusion`).
  - **Bug Fixes & DB Flagging:** Fixed the legacy `Real`→`Int` substitution bug and `odd+odd`→`even+even` template bug; historical DB records #5 and #7 are preserved and automatically flagged in Proof History.
- **Lean 4 Core Verifier & Proof Search:** Subprocess (`shell=False`) verification with soundness guards (`sorry`, `admit`, `axiom`, `unsafe`, `IO`, extra declarations rejected).
- **Student-Friendly Frontend (`MathProof AI`):** Home (with Basic/Intermediate/Advanced tabs, example cards, collapsible technical details, Copy & Download `.md`), Theorem Library, Proof History, Model Performance, and About Project.
- **Automated Tests & 3-Tier Benchmark:** 36/36 PyTest tests passed; 3-tier benchmark evaluated (`Basic` 50.0%, `Intermediate` 0.0%, `Advanced` 0.0%).

## Remaining Limitations
- Runs in **Lean 4 Core** (`v4.36.0`) without full Mathlib4 installed; theorems requiring `ℝ` (`Real`) or Mathlib tactics (`ring`, `linarith`) return `UNSUPPORTED ENVIRONMENT` or fail typechecking rather than silently altering number types.
- No paid Gemini API key is configured; runtime operates in **Offline AI-assisted Proof Search** mode.
