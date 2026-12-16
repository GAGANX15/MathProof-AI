# Unified Dataset Documentation (MathProof AI)

## Sources & Provenance
1. **NNG4 (Natural Number Game for Lean 4)** — Apache-2.0 (`e32d568da8`)
2. **Mathematics in Lean (MIL)** — Apache-2.0 (`cff0128593`)
3. **MiniF2F (Lean 4)** — Apache-2.0 (`f0a20e14c1`)

## Summary Statistics
- **Total Records:** 367
- **Difficulty Distribution:** {"Intermediate": 214, "Advanced": 97, "Basic": 56}
- **Source Distribution:** {"MiniF2F (Lean 4)": 250, "Mathematics in Lean (MIL)": 61, "NNG4 (Natural Number Game)": 56}
- **Evaluation Splits:** {"test": 149, "valid": 125, "train": 93}
- **Lean Compatibility:** {"Mathlib Required": 260, "Lean 4 Core": 107}

## Reproducibility
Run `python scripts/download_dataset.py` to regenerate `theorems.csv` and `theorems.jsonl`.
