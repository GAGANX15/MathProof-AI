# 5-Minute Live Demonstration Guide

## 1. Introduction (45 seconds)
- Open `http://127.0.0.1:8000` on the **Dashboard** tab.
- Explain the problem: AI chatbots hallucinate math proofs; our system separates **generation** from **formal verification in Lean 4**.
- Point out live stats: 250 MiniF2F records, Lean 4 Core availability, ML Classifier & SentenceTransformer Retriever.

## 2. Live Proof Verification — True Statements (90 seconds)
- Go to **Prove a Theorem**.
- Select **"Sum of two even integers is even (NL)"** → Click **Generate & Verify Proof**.
  - Show: Domain (`Number Theory`), Frozen Formal Statement, Retrieved Knowledge Base lemmas, and `VERIFIED` badge.
- Select **"If P and Q are true, then Q and P are true (NL)"** → Verify `VERIFIED`.
- Select **"Lean 4 Formal: ∀ a b : Nat, a + b = b + a"** → Verify `VERIFIED`.

## 3. Soundness Demo — False Statement & Attempt History (60 seconds)
- Select **"False Statement (Must NOT Verify): ∀ n : Nat, n + 1 = n"** → Click **Generate & Verify Proof**.
- Show that Lean 4 rejects all attempts and returns `NOT VERIFIED` with real Lean error messages.

## 4. Dataset Explorer, Evaluation & Proof History (60 seconds)
- Open **Dataset Explorer** → Filter by `Number Theory` or `test` split, show MiniF2F source links and CSV download.
- Open **Evaluation** → Show real benchmark metrics (`Pass@1`, `Pass@3`, charts).
- Open **Proof History** → Click **Inspect** on a previous theorem to show SQLite persistence of every attempt.

## 5. Wrap-up (45 seconds)
- Briefly summarize limitations (Lean 4 Core vs. Mathlib, offline template scope) and future scope.
