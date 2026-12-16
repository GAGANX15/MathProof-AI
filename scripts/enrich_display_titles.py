"""Enrich all 754 dataset records with accurate, human-readable `display_title` and clean math symbols.

Preserves all original identifiers (`theorem_id`, `theorem_name`, `formal_lean_statement`,
`evaluation_split`, `reference_proof`, `source_name`, `domain`, `difficulty`).
"""

import csv
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config import DATA_DIR, THEOREMS_CSV_PATH, THEOREMS_JSONL_PATH


NNG4_TITLE_MAP = {
    "nng4_succ_eq_add_one": "Successor Equals Adding One",
    "nng4_zero_add": "Left Additive Identity (0 + n = n)",
    "nng4_add_zero": "Right Additive Identity (n + 0 = n)",
    "nng4_succ_add": "Successor Addition Property",
    "nng4_add_succ": "Addition with Successor",
    "nng4_add_comm": "Commutative Law of Addition",
    "nng4_add_assoc": "Associative Law of Addition",
    "nng4_add_right_comm": "Right Commutativity of Addition",
    "nng4_add_left_comm": "Left Commutativity of Addition",
    "nng4_add_right_cancel": "Right Cancellation Law for Addition",
    "nng4_add_left_cancel": "Left Cancellation Law for Addition",
    "nng4_add_right_eq_self": "Additive Identity Uniqueness (x + y = x)",
    "nng4_add_left_eq_self": "Left Additive Identity Uniqueness",
    "nng4_add_right_eq_zero": "Sum Equals Zero Implies Both Zero",
    "nng4_add_left_eq_zero": "Left Sum Equals Zero",
    "nng4_mul_zero": "Multiplication by Zero (n × 0 = 0)",
    "nng4_zero_mul": "Left Multiplication by Zero (0 × n = 0)",
    "nng4_mul_one": "Right Multiplicative Identity (n × 1 = n)",
    "nng4_one_mul": "Left Multiplicative Identity (1 × n = n)",
    "nng4_mul_comm": "Commutative Law of Multiplication",
    "nng4_mul_assoc": "Associative Law of Multiplication",
    "nng4_mul_add": "Left Distributive Law of Multiplication",
    "nng4_add_mul": "Right Distributive Law of Multiplication",
    "nng4_succ_mul": "Successor Multiplication Property",
    "nng4_mul_succ": "Multiplication by Successor",
    "nng4_mul_left_cancel": "Left Cancellation Law for Multiplication",
    "nng4_mul_right_eq_one": "Product Equals One Implies Factors Equal One",
    "nng4_mul_ne_zero": "Product of Non-Zero Naturals is Non-Zero",
    "nng4_one_le_of_ne_zero": "Non-Zero Natural Number is at Least One",
    "nng4_le_refl": "Reflexive Property of Inequality (n ≤ n)",
    "nng4_le_trans": "Transitive Property of Inequality",
    "nng4_le_antisymm": "Antisymmetric Property of Inequality",
    "nng4_le_zero": "Natural Number Less Than or Equal to Zero",
    "nng4_le_one": "Natural Number Less Than or Equal to One",
    "nng4_zero_le": "Zero is Less Than or Equal to Every Natural",
    "nng4_succ_ne_zero": "Successor is Never Zero",
    "nng4_add_sq": "Square of a Sum for Natural Numbers",
    "nng4_pow_zero": "Zeroth Power Equals One",
    "nng4_pow_one": "First Power Identity",
    "nng4_pow_succ": "Power of a Successor",
    "nng4_pow_add": "Exponentiation Addition Law",
    "nng4_mul_pow": "Power of a Product",
    "nng4_pow_pow": "Power of a Power Law",
}


def format_math_symbols(expr: str) -> str:
    """Replace programming-style operators with clean mathematical notation."""
    s = (expr or "").strip()
    # Strip broken leading binder fragments like `Nat) : ` or `ℝ) : `
    s = re.sub(r"^(?:[A-Za-z0-9_ℕℤℝℂ]+\)|[\)\s])*\s*:\s*", "", s).strip()
    s = s.replace("->", "⇒").replace("→", "⇒")
    s = s.replace(">=", "≥").replace("<=", "≤")
    s = re.sub(r"\s\|\s", " ∣ ", s)
    s = s.replace(" * ", " · ")
    return s


def clean_competition_title(nl: str, thm_name: str) -> str:
    """Derive a concise, meaningful title from a MiniF2F or Formal-IMO problem description."""
    text = (nl or "").strip()
    # Remove LaTeX display math and multiple-choice options
    text = re.sub(r"\\textbf\{\([A-E]\)\}[\s\S]*$", "", text)
    text = re.sub(r"\$\$|\$", "", text)
    text = re.sub(r"\[i\].*?\[/i\]", "", text)
    text = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\\sqrt\{([^}]+)\}", r"√(\1)", text)
    text = re.sub(r"\\[a-zA-Z]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .:-")

    # Format competition tag cleanly (e.g. amc12a_2019_p21 -> AMC 12A 2019 P21)
    tag = thm_name.replace("_", " ").upper()
    if len(text) > 12 and not text.lower().startswith(("minif2f problem", "formal-imo problem")):
        # Take first sentence or first 68 chars
        first_sent = re.split(r"[.?]", text)[0].strip()
        summary = first_sent if 8 <= len(first_sent) <= 68 else text[:65].rsplit(" ", 1)[0]
        return f"{summary} ({tag})"
    return f"Competition Theorem ({tag})"


def build_display_title(row: pd.Series, seen_titles: dict[str, int]) -> str:
    name = str(row["theorem_name"]).strip()
    source = str(row["source_name"]).strip()
    nl = str(row["natural_language_statement"]).strip()
    expr = format_math_symbols(str(row["mathematical_expression"]))

    if name in NNG4_TITLE_MAP:
        base = NNG4_TITLE_MAP[name]
    elif source == "NNG4 (Natural Number Game)":
        clean_n = name.replace("nng4_", "").replace("_", " ").title()
        base = f"Natural Number Property: {clean_n}"
    elif source == "Custom Undergraduate Benchmark (Section 3.4)":
        if name.startswith("ug_arith_"):
            if "+" in expr and "=" in expr and "(" not in expr:
                base = f"Commutative Addition Identity ({expr})"
            elif "(" in expr and "+" in expr:
                base = f"Associative Addition Simplification ({expr})"
            elif "·" in expr or "*" in expr:
                base = f"Arithmetic Multiplication Identity ({expr})"
            elif ">" in expr:
                base = f"Strict Increase Under Addition ({expr})"
            else:
                base = f"Arithmetic Identity ({expr})"
        elif name.startswith("ug_alg_"):
            if "(x + 1)" in expr:
                base = f"Linear Distribution Identity ({expr})"
            elif "(x + y)" in expr:
                base = f"Distributive Law of Multiplication ({expr})"
            elif ") -" in expr:
                base = f"Additive Inverse Cancellation ({expr})"
            else:
                base = f"Combining Like Algebraic Terms ({expr})"
        elif name.startswith("ug_nt_"):
            if "∣ n ⇒" in expr:
                m = re.match(r"(\d+)\s*∣\s*n\s*⇒\s*(\d+)\s*∣\s*n", expr)
                if m:
                    base = f"Divisibility by {m.group(1)} Implies Divisibility by {m.group(2)}"
                else:
                    base = f"Divisibility Implication ({expr})"
            elif "∣a ∧" in expr or "∣ a ∧" in expr:
                m = re.match(r"(\d+)", expr)
                k = m.group(1) if m else "k"
                base = f"Sum of Multiples of {k}"
            else:
                base = f"Odd Integer Representation ({expr})"
        elif name.startswith("ug_logic_"):
            if "P ∧ Q" in expr:
                base = "Commutativity of Conjunction"
            elif "P ∨ Q" in expr:
                base = "Commutativity of Disjunction"
            elif "(P⇒Q)⇒(Q⇒R)" in expr.replace(" ", ""):
                base = "Transitivity of Logical Implication"
            elif "P ⇒ (P ⇒ Q)" in expr:
                base = "Modus Ponens Inference Rule"
            else:
                base = "Law of Contraposition"
        elif name.startswith("ug_ind_"):
            if "≥" in expr:
                base = f"Linear Scaling Inequality by Induction ({expr})"
            else:
                base = f"Addition Commutativity by Induction ({expr})"
        else:
            base = nl[:65]
    elif source == "Mathematics in Lean (MIL)":
        chap = "Algebra" if "c02" in name else ("Logic" if "c03" in name else "Number Theory")
        short_expr = expr[:52] + ("..." if len(expr) > 52 else "")
        base = f"{chap} Identity: {short_expr}"
    else:
        # MiniF2F or Formal-IMO
        base = clean_competition_title(nl, name)

    # Ensure uniqueness without ugly raw IDs
    count = seen_titles.get(base, 0) + 1
    seen_titles[base] = count
    if count > 1:
        return f"{base} (Case {count})"
    return base


def main() -> None:
    df = pd.read_csv(THEOREMS_CSV_PATH).fillna("")
    seen_titles: dict[str, int] = {}

    display_titles = []
    clean_exprs = []
    clean_nls = []

    for _, row in df.iterrows():
        expr_clean = format_math_symbols(str(row["mathematical_expression"]))
        clean_exprs.append(expr_clean)
        nl = str(row["natural_language_statement"])
        if nl.startswith(("Natural Number Game", "Mathematics in Lean")):
            prefix = nl.split(": Prove `")[0]
            nl = f"{prefix}: Prove {expr_clean}."
        clean_nls.append(nl)
        display_titles.append(build_display_title(row, seen_titles))

    df["display_title"] = display_titles
    df["mathematical_expression"] = clean_exprs
    df["natural_language_statement"] = clean_nls

    df.to_csv(THEOREMS_CSV_PATH, index=False, quoting=csv.QUOTE_MINIMAL)
    with THEOREMS_JSONL_PATH.open("w", encoding="utf-8") as f:
        for rec in df.to_dict(orient="records"):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Also update standalone undergraduate_350.csv if present
    ug_path = DATA_DIR / "custom_theorems" / "undergraduate_350.csv"
    if ug_path.exists():
        ug_sub = df[df["source_name"] == "Custom Undergraduate Benchmark (Section 3.4)"].copy()
        ug_sub.to_csv(ug_path, index=False, quoting=csv.QUOTE_MINIMAL)

    print(f"Enriched {len(df)} records with display_title and clean mathematical notation.")
    for src in df["source_name"].unique():
        sample = df[df["source_name"] == src].head(3)
        print(f"\n[{src}]")
        for _, r in sample.iterrows():
            print(f"  {r['theorem_name']} -> {r['display_title']} | {r['mathematical_expression'][:60]}")


if __name__ == "__main__":
    main()
