# Final 5-Minute College Demonstration Guide (MathProof AI)

**Student:** Gagan Rajoria (Roll No.: 2415500176)  
**Course:** B.Tech CSE (AI & ML), 5th Semester — JOVAC Project (2026–2027)  
**Faculty Mentor:** Anushka Shukla Ma'am  
**University:** GLA University, Mathura  
**Live URL:** `http://127.0.0.1:8000`  
**Startup Command:** `.venv/bin/python start.py`

---

## Minute 0:00 – 0:45 | Introduction & Homepage Overview
1. Open **http://127.0.0.1:8000** (Home page).
2. Point out the **Hero Banner** (*"Mathematics, Proven by AI."*) and the **4 live KPI cards** (`754` dataset theorems, verified count, success rate, average generation time).
3. Explain the **core problem**: Normal AI chatbots hallucinate mathematical steps, whereas **MathProof AI** separates proof generation from **Lean 4 formal verification** — a theorem is marked `VERIFIED` only when Lean 4 typechecks it without `sorry`, `admit`, or custom axioms.
4. Briefly toggle **Dark Mode / Light Mode** in the top-right header to show theme support.

## Minute 0:45 – 2:30 | Live Proof Generation (Verified Basic & Intermediate Theorems)
Demonstrate 3–4 genuinely verified theorems directly on the Home page:

1. **Sum of Two Even Integers** (Click the `Sum of Two Even Integers` card → click `Generate & Verify Proof`):
   - **Expected:** `VERIFIED` badge, 4-step vertical timeline (`Given`, `To Prove`, `Step 1..4`, `Conclusion`).
2. **Sum of Two Odd Integers** (Type `Prove that the sum of two odd integers is even.` → click `Generate & Verify Proof`):
   - **Expected:** `VERIFIED` badge, algebraic substitution steps `2k + 1` and `2m + 1`.
3. **Induction Proof (Intermediate)** (Switch difficulty to `Intermediate`, click `Mathematical Induction` → `Prove that the sum of the first n natural numbers is n(n+1)/2.`):
   - **Expected:** `VERIFIED` badge using Lean 4 `induction` tactic.
4. **Expand Technical Details** under the result:
   - **Formal Lean 4 Proof:** Show the frozen Lean 4 proposition and generated Lean 4 code.
   - **Retrieved Mathematical Knowledge:** Show the top-5 semantic matches from `all-MiniLM-L6-v2` + `FAISS IndexFlatIP` with similarity bars.
   - **Verification Attempts:** Show the attempt timeline and execution time.

## Minute 2:30 – 3:15 | Soundness Demo (False Theorem Rejection)
1. Enter a false mathematical claim:
   - Input: `All odd integers are prime.` (or `2 + 2 = 5`)
2. Click **Generate & Verify Proof**.
3. **Expected:** Status is **`NOT VERIFIED`** (red badge). Explain that Lean 4 rejects every candidate proof and never hallucinates a false `VERIFIED` certificate.
4. Optionally test `Square of a real number is non-negative.` → shows **`UNSUPPORTED ENVIRONMENT`** because `Real` (`ℝ`) requires Mathlib4, proving the system never silently substitutes `Int` for `Real`.

## Minute 3:15 – 4:15 | Theorem Library & Proof History
1. Click **Theorem Library** in the left sidebar:
   - Show the **754** records across `Basic` (305), `Intermediate` (319), and `Advanced` (130), with human-readable mathematical titles (e.g., *Divisibility by 4 Implies Divisibility by 2*, *Commutative Law of Addition*).
   - Filter by category or source, click **View Details** to show internal IDs (`THM_...`), Lean 4 formal statement, and source link, and click **Prove This** to load a theorem directly into Home.
2. Click **Proof History**:
   - Show SQLite audit persistence, status filters, and the **View Proof** modal. Point out that legacy historical bugs are transparently flagged rather than deleted.

## Minute 4:15 – 5:00 | Model Performance & About Project
1. Click **Model Performance**:
   - Distinguish **ML Classifier Accuracy** (`82.78%` on weak rule-derived domain labels) from **Mathematical Proof Success Rate** (`70.0%` on Basic held-out NNG4 problems, `0.0%` on Mathlib-required Intermediate/Advanced MiniF2F problems in Lean 4 Core mode).
   - Show the 5 Chart.js charts and the Confusion Matrix.
2. Click **About Project**:
   - Show student/mentor details (`Gagan Rajoria`, `2415500176`, `Anushka Shukla Ma'am`, `GLA University, Mathura`), the visual architecture diagram with the error-feedback loop, and honest limitations.
