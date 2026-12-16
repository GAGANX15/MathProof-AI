"""Natural language and Lean 4 mathematical statement processor."""

import re
from typing import Any


def normalize_english_math(text: str) -> str:
    """Normalize equivalent English phrasings into canonical mathematical tokens."""
    s = (text or "").strip().lower()
    replacements = [
        (r"\badding\b", "sum of"),
        (r"\bsum of\b", "sum"),
        (r"\bmultiplying\b", "product of"),
        (r"\bproduct of\b", "product"),
        (r"\btimes\b", "product"),
        (r"\bwhole numbers?\b", "natural number"),
        (r"\bnonnegative\b", "non-negative"),
        (r"\bclosed under addition\b", "sum is"),
        (r"\bclosed under multiplication\b", "product is"),
        (r"\beven numbers?\b", "even integer"),
        (r"\bodd numbers?\b", "odd integer"),
        (r"\bdoes not change\b", "equals"),
        (r"\bunchanged\b", "equals"),
        (r"\bgives\b", "equals"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s)
    return re.sub(r"\s+", " ", s).strip()


def process_statement(text: str, input_mode: str = "auto") -> dict[str, Any]:
    """Extract variables, number types, assumptions, operations, quantifiers, and goal."""
    cleaned = (text or "").strip()
    if not cleaned:
        return {
            "is_valid": False,
            "status": "NEEDS CLARIFICATION",
            "reason": "Please enter a mathematical statement to prove.",
            "detected_mode": input_mode,
            "variables": [],
            "number_types": [],
            "assumptions": [],
            "operators": [],
            "quantifiers": [],
            "goal": "",
        }

    is_lean = input_mode == "formal" or (
        input_mode == "auto"
        and (
            cleaned.startswith("theorem ")
            or cleaned.startswith("∀")
            or ":= by" in cleaned
            or ": Nat" in cleaned
            or ": ℕ" in cleaned
            or ": Int" in cleaned
            or ": ℤ" in cleaned
            or ": Prop" in cleaned
            or ": Real" in cleaned
            or ": ℝ" in cleaned
        )
    )
    detected_mode = "formal" if is_lean else "natural_language"
    lower = cleaned.lower()

    # Extract number types (strictly preserving Real vs Int vs Nat)
    number_types = []
    if any(k in lower for k in ["real", "ℝ"]):
        number_types.append("Real")
    if any(k in lower for k in ["rational", "ℚ"]):
        number_types.append("Rational")
    if any(k in lower for k in ["integer", "even", "odd", "int", "ℤ"]):
        number_types.append("Int")
    if any(k in lower for k in ["natural number", "natural", "nat", "ℕ"]):
        number_types.append("Nat")
    if any(k in lower for k in ["prop", "∧", "∨", "↔", "¬", "if p", "p and q", "de morgan"]):
        number_types.append("Prop")
    if not number_types:
        number_types.append("Int" if ("-" in cleaned or "zero" in lower) else "Nat")

    # Extract single-letter mathematical variables
    var_matches = re.findall(r"\b([a-zA-Z])\b", cleaned)
    variables = []
    for v in var_matches:
        if v.lower() == "a" and not is_lean and not any(x in var_matches for x in ["b", "c", "B", "C"]):
            continue
        if v not in variables:
            variables.append(v)

    # Extract quantifiers
    quantifiers = []
    if any(k in lower for k in ["every", "all", "any", "∀", "always"]):
        quantifiers.append("universal (∀)")
    if any(k in lower for k in ["exists", "some", "there is", "∃"]):
        quantifiers.append("existential (∃)")

    # Extract operators
    op_map = {
        "+": "addition",
        "sum": "addition",
        "add": "addition",
        "*": "multiplication",
        "product": "multiplication",
        "multipl": "multiplication",
        "times": "multiplication",
        "=": "equality",
        "equals": "equality",
        "≤": "less_than_or_equal",
        "<=": "less_than_or_equal",
        "≥": "greater_than_or_equal",
        ">=": "greater_than_or_equal",
        ">": "greater_than",
        "greater than": "greater_than",
        "^": "exponentiation",
        "square": "exponentiation",
        "divisible": "divisibility",
        "∣": "divisibility",
        "∧": "conjunction",
        "∨": "disjunction",
        "→": "implication",
        "implies": "implication",
    }
    operators = []
    for token, label in op_map.items():
        if token in lower and label not in operators:
            operators.append(label)

    # Extract assumptions & goal
    assumptions = []
    goal = cleaned
    if "if " in lower and "then " in lower:
        parts = re.split(r"\bthen\b", cleaned, maxsplit=1, flags=re.IGNORECASE)
        if len(parts) == 2:
            assumptions.append(parts[0].strip())
            goal = parts[1].strip()
    elif "non-negative" in lower or "nonnegative" in lower:
        assumptions.append("Variable is non-negative (≥ 0)")
    elif "even" in lower and "odd" not in lower and "every" not in lower:
        assumptions.append("Input integer(s) are even (divisible by 2)")
    elif "odd" in lower:
        assumptions.append("Input integer(s) have parity constraints (odd/even)")

    return {
        "is_valid": True,
        "status": "OK",
        "reason": "",
        "detected_mode": detected_mode,
        "variables": variables[:8],
        "number_types": number_types,
        "assumptions": assumptions,
        "operators": operators,
        "quantifiers": quantifiers or ["universal (∀)"],
        "goal": goal,
    }
