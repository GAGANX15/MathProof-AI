# System Architecture

## End-to-End Pipeline

```mermaid
flowchart TD
    A["User Input (Natural Language or Lean 4)"] --> B["NLP Statement Processor"]
    B --> C["ML Domain Classifier (TF-IDF + Logistic Regression)"]
    C --> D["Statement Formalizer (Gemini AI or Template Fallback)"]
    D --> E["Frozen Lean 4 Proposition"]
    E --> F["Semantic Retriever (all-MiniLM-L6-v2 / TF-IDF)"]
    F --> G["Proof Generator (Gemini RAG or Offline Tactic Search)"]
    G --> H["Lean 4 Formal Verifier (Subprocess + Soundness Guard)"]
    H -->|"VERIFIED"| I["Store in SQLite & Display Proof"]
    H -->|"NOT VERIFIED (Error Feedback)"| J{"Attempts < Max?"}
    J -->|"Yes"| G
    J -->|"No"| I
```

## Security & Soundness Controls
1. **Frozen Proposition:** Once formalized, the Lean 4 proposition cannot be modified by the proof generator.
2. **Forbidden Constructs Filter:** Rejects `sorry`, `admit`, `sorryAx`, `axiom`, `unsafe`, `IO`, `import`, `#eval`, `#check`, and extra `theorem`/`lemma` declarations.
3. **Subprocess Isolation:** Runs `lean` with `shell=False`, temporary files, and strict execution timeouts.
