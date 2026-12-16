# Viva Questions and Answers (32 Beginner-Friendly Questions)

1. **What is theorem proving?**
   Theorem proving is the process of deriving a mathematical conclusion from a set of axioms and assumptions using valid logical inference rules.

2. **What is formal verification?**
   Formal verification uses a computer-checked logical proof assistant to mathematically guarantee that a proof has zero logical gaps or hidden assumptions.

3. **Why is Lean 4 used in this project?**
   Lean 4 is a modern interactive theorem prover and programming language with a small, trusted type-checking kernel. If Lean 4 accepts a proof without `sorry` or `admit`, the theorem is guaranteed to follow from the stated axioms.

4. **What is Mathlib?**
   Mathlib (Mathlib4) is the community-maintained mathematical library for Lean 4 containing thousands of formalized definitions, theorems, and tactics such as `ring`, `linarith`, and `norm_num`.

5. **How does this system differ from a regular AI math chatbot?**
   A regular chatbot only generates text and can hallucinate invalid steps. Our system separates proof generation from formal verification: nothing is marked `VERIFIED` unless Lean 4 actually checks it.

6. **What is Natural Language Processing (NLP) in this project?**
   NLP is used to parse user inputs, extract variables, number types (`Nat`, `Int`, `Prop`), operators, assumptions, and goals, and prepare text for domain classification and formalization.

7. **What is TF-IDF?**
   Term Frequency–Inverse Document Frequency (TF-IDF) converts text into numerical feature vectors by weighting words that appear frequently in a document but rarely across the entire corpus.

8. **What is Logistic Regression and how is it used here?**
   Logistic Regression is a supervised linear classification algorithm. We train a TF-IDF + Logistic Regression pipeline on 250 MiniF2F problems to predict the mathematical domain (e.g., Algebra, Number Theory, Inequalities).

9. **Why do we say the domain classifier uses "weak labels"?**
   MiniF2F does not provide official domain labels, so our preprocessing script derives domain labels using transparent naming and keyword rules. Because those labels are rule-derived rather than manually annotated, we honestly report them as weak labels.

10. **What are embeddings?**
    Embeddings are dense numerical vector representations of text (e.g., 384-dimensional vectors from `all-MiniLM-L6-v2`) that capture semantic similarity rather than just exact keyword overlap.

11. **What is cosine similarity?**
    Cosine similarity measures the cosine of the angle between two vectors, ranging from -1 to 1 (or 0 to 1 for non-negative vectors), indicating how similar two mathematical statements are.

12. **Does a high similarity score mean a proof is mathematically valid?**
    No. Similarity scores only measure relevance for retrieval; only Lean 4 determines mathematical validity.

13. **What is Retrieval-Augmented Generation (RAG)?**
    RAG retrieves relevant lemmas and examples from a knowledge base and injects them into the AI prompt (or offline tactic ranker) so proof generation is grounded in real Lean 4 syntax.

14. **How was the dataset collected?**
    We shallow-cloned `google-deepmind/miniF2F` and parsed `Valid.lean` and `Test.lean` using `scripts/download_dataset.py` to extract 250 real Lean 4 theorem records with original splits and source URLs.

15. **Why are `test` split problems excluded from the retrieval index?**
    To prevent data leakage during benchmark evaluation, held-out `test` problems are never added to the retrieval index.

16. **What happens if `sorry` or `admit` appears in a candidate proof?**
    Our verifier (`backend/lean_verifier.py`) rejects any candidate containing `sorry`, `admit`, `sorryAx`, `axiom`, `unsafe`, `IO`, or extra `theorem` declarations before and after running Lean 4.

17. **What does "freezing the formal statement" mean?**
    Once the user's input is formalized into a Lean 4 proposition, it is locked. The proof generator can only supply tactics after `:= by` and cannot alter the theorem statement to make an invalid proof pass.

18. **How does the proof correction loop work?**
    If Lean 4 rejects a candidate proof, we capture the exact Lean compiler error and pass it back to Gemini (or advance to the next offline tactic candidate) for up to 3–5 attempts.

19. **What happens when no Gemini API key is configured?**
    The system automatically runs in **Offline Retrieval and Tactic Search** mode, using template-based formalization (or direct Lean 4 input) and domain-ranked Lean 4 tactic search.

20. **What is Pass@K (e.g., Pass@1, Pass@3)?**
    Pass@K is the percentage of benchmark problems that are formally verified within at most `K` proof attempts.

21. **Why is `subprocess.run(..., shell=False)` used to invoke Lean?**
    Setting `shell=False` prevents shell command injection vulnerabilities when passing file paths or arguments to the Lean 4 executable.

22. **What is the role of SQLite in this project?**
    SQLite (`theorem_prover.db`) persistently stores submitted theorems, frozen formal statements, every individual proof attempt, error messages, and benchmark evaluation results.

23. **Why did we use FastAPI instead of Django or Flask?**
    FastAPI provides automatic Pydantic request validation, clean async/REST routing, interactive OpenAPI docs, and simple static file serving for our HTML/CSS/JS frontend.

24. **What does `omega` do in Lean 4?**
    `omega` is a built-in Lean 4 decision procedure for linear arithmetic over natural numbers (`Nat`) and integers (`Int`).

25. **What does `intro` and `exact` do in Lean 4?**
    `intro` introduces universally quantified variables or hypotheses into the local proof context; `exact` closes the goal using a term whose type matches the goal exactly.

26. **What happens when you submit a false mathematical statement like `∀ n : Nat, n + 1 = n`?**
    Lean 4 fails to prove it on every attempt, so the system returns `NOT VERIFIED` along with the real Lean error message.

27. **What is the difference between Lean 4 Core mode and Lean 4 + Mathlib mode?**
    Lean 4 Core verifies `Nat`, `Int`, `Prop`, and core lemmas without external packages. Mathlib adds `Real`, `Complex`, `ring`, `linarith`, and `norm_num`.

28. **Why does natural-language formalization still require human review?**
    Lean 4 proves that the *formalized* statement is true, but if the natural-language-to-Lean translation misunderstood the user's English sentence, Lean cannot detect that semantic mismatch.

29. **What is `Joblib` used for?**
    Joblib serializes and saves the trained Scikit-learn TF-IDF + Logistic Regression pipeline and the precomputed retrieval embeddings to `models/` so they load instantly on startup.

30. **What are the main limitations of the current system?**
    Without full Mathlib4 installed, Mathlib-dependent MiniF2F problems cannot typecheck; and without a Gemini API key, natural-language formalization is limited to curated templates.

31. **Which components are fully implemented vs. future work?**
    Fully implemented: MiniF2F dataset pipeline, TF-IDF + Logistic Regression classifier, `all-MiniLM-L6-v2` semantic retriever, Lean 4 Core verifier with security guards, offline tactic search, Gemini RAG module, FastAPI + SQLite + web dashboard, PyTest suite. Future work: full Mathlib4 cache integration and fine-tuned tactic models.

32. **How can the system be extended in the future?**
    By installing the Mathlib4 precompiled cache (`lake exe cache get`), adding beam-search tactic trees, and supporting multi-step interactive proof editing in the UI.
