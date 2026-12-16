"""Human-readable step-by-step mathematical explanation generator."""

from typing import Any


def generate_human_explanation(
    original_statement: str,
    formal_statement: str,
    domain: str,
    difficulty: str,
    final_status: str,
    strategy: str,
    nlp_info: dict[str, Any],
) -> dict[str, Any]:
    """Produce a clear, structured mathematical proof explanation consistent with verification."""
    lower = original_statement.lower()
    formal_l = formal_statement.lower()

    given = ", ".join(nlp_info.get("assumptions", [])) or "Standard axioms of arithmetic and logic"
    to_prove = nlp_info.get("goal", original_statement)
    approach = strategy or "Direct Proof & Formal Lean 4 Tactic Verification"
    steps: list[str] = []
    conclusion = ""

    if final_status != "VERIFIED":
        if final_status == "UNSUPPORTED ENVIRONMENT":
            steps = [
                "The statement was faithfully formalized as: " + formal_statement,
                "However, the current Lean 4 Core environment does not include Mathlib4 (required for Real numbers ℝ or advanced algebra).",
            ]
            conclusion = "Formal verification could not be run in Lean 4 Core. No unverified claim is made."
        elif final_status in ("UNSUPPORTED", "NEEDS CLARIFICATION"):
            steps = ["The input could not be unambiguously formalized into a supported Lean 4 proposition."]
            conclusion = "Please rephrase the statement or use Advanced Settings to enter Lean 4 syntax."
        else:
            steps = [
                f"Formalized proposition: {formal_statement}",
                "Automated proof search attempted multiple Lean 4 strategies, but Lean 4 did not accept any candidate proof.",
                "Note: Failing to find a proof does not automatically prove a statement is false unless a counterexample is established, though false statements like n + 1 = n or 2 + 2 = 5 will always fail.",
            ]
            conclusion = "Formal verification did NOT succeed (NOT VERIFIED)."
        return {
            "theorem": original_statement,
            "given": given,
            "to_prove": to_prove,
            "approach": approach,
            "steps": steps,
            "conclusion": conclusion,
        }

    # Verified explanations tailored to the mathematical structure
    if "2 * k + 1" in formal_statement and "2 * m + 1" in formal_statement and "2 * s" in formal_statement and "2 * s + 1" not in formal_statement:
        given = "Let a and b be two odd integers."
        to_prove = "a + b is even."
        approach = "Direct Constructive Proof (Algebraic Substitution)"
        steps = [
            "Since a and b are odd integers, there exist integers k and m such that a = 2k + 1 and b = 2m + 1.",
            "Add both expressions: a + b = (2k + 1) + (2m + 1).",
            "Simplify by grouping multiples of 2: a + b = 2k + 2m + 2 = 2(k + m + 1).",
            "Since k + m + 1 is an integer, a + b is a multiple of 2 (even).",
        ]
        conclusion = "Therefore, the sum of two odd integers is even. Hence proved."
    elif "2 * k" in formal_statement and "2 * m" in formal_statement and "2 * s" in formal_statement and "*" not in formal_statement.split("→")[-1].replace("2 * s", ""):
        given = "Let a and b be two even integers."
        to_prove = "a + b is even."
        approach = "Direct Constructive Proof"
        steps = [
            "Since a and b are even integers, write a = 2k and b = 2m for some integers k and m.",
            "Add the two integers: a + b = 2k + 2m.",
            "Factor out 2: a + b = 2(k + m).",
            "Since k + m is an integer, a + b is divisible by 2.",
        ]
        conclusion = "Therefore, the sum of two even integers is even. Hence proved."
    elif "2 * k + 1" in formal_statement and "2 * m" in formal_statement and "2 * s + 1" in formal_statement and "+" in formal_statement.split("→")[-1]:
        given = "Let a be an odd integer and b be an even integer."
        to_prove = "a + b is odd."
        approach = "Direct Constructive Proof"
        steps = [
            "Write a = 2k + 1 and b = 2m for integers k and m.",
            "Add them: a + b = (2k + 1) + 2m = 2(k + m) + 1.",
            "Since k + m is an integer, a + b has the form 2s + 1.",
        ]
        conclusion = "Therefore, the sum of an odd and an even integer is odd. Hence proved."
    elif "*" in formal_statement and "2 * k + 1" in formal_statement and "2 * m + 1" in formal_statement:
        given = "Let a and b be two odd integers."
        to_prove = "a * b is odd."
        approach = "Direct Algebraic Proof"
        steps = [
            "Write a = 2k + 1 and b = 2m + 1 for integers k and m.",
            "Multiply: a * b = (2k + 1)(2m + 1) = 4km + 2k + 2m + 1.",
            "Factor out 2 from the first three terms: a * b = 2(2km + k + m) + 1.",
            "Since 2km + k + m is an integer, a * b is odd.",
        ]
        conclusion = "Therefore, the product of two odd integers is odd. Hence proved."
    elif "4 * k" in formal_statement and "2 * m" in formal_statement:
        given = "Let n be an integer divisible by 4."
        to_prove = "n is divisible by 2."
        approach = "Direct Divisibility Proof"
        steps = [
            "Since n is divisible by 4, write n = 4k for some integer k.",
            "Rewrite 4k as 2(2k).",
            "Since 2k is an integer, n is divisible by 2.",
        ]
        conclusion = "Therefore, any integer divisible by 4 is also divisible by 2. Hence proved."
    elif "6 * k" in formal_statement and "3 * m" in formal_statement:
        given = "Let n be an integer divisible by 6."
        to_prove = "n is divisible by 3."
        approach = "Direct Divisibility Proof"
        steps = [
            "Write n = 6k for some integer k.",
            "Rewrite 6k = 3(2k), where 2k is an integer.",
        ]
        conclusion = "Therefore, n is divisible by 3. Hence proved."
    elif "(a + b) * (a + b)" in formal_statement:
        given = "Let a and b be integers."
        to_prove = "(a + b)² = a² + 2ab + b²."
        approach = "Distributivity & Commutativity"
        steps = [
            "Expand (a + b)(a + b) using distributivity: a(a + b) + b(a + b).",
            "Distribute again: a² + ab + ba + b².",
            "Using commutativity (ba = ab), combine middle terms: a² + 2ab + b².",
        ]
        conclusion = "Therefore, (a + b)² = a² + 2ab + b². Hence proved."
    elif "a * a - b * b" in formal_statement:
        given = "Let a and b be integers."
        to_prove = "a² - b² = (a - b)(a + b)."
        approach = "Algebraic Expansion"
        steps = [
            "Expand the right-hand side: (a - b)(a + b) = a² + ab - ba - b².",
            "Since ab = ba, the middle terms cancel out, leaving a² - b².",
        ]
        conclusion = "Therefore, a² - b² = (a - b)(a + b). Hence proved."
    elif "p ∧ q → q ∧ p" in formal_l:
        given = "Assume P ∧ Q holds (both P and Q are true)."
        to_prove = "Q ∧ P holds."
        approach = "Propositional Conjunction Elimination & Introduction"
        steps = [
            "From P ∧ Q, extract that P is true and Q is true.",
            "Combine Q and P in reverse order to conclude Q ∧ P.",
        ]
        conclusion = "Therefore, if P and Q are true, then Q and P are true. Hence proved."
    elif "a + b = b + a" in formal_l or "+ " in formal_l and "=" in formal_l:
        given = "Let the variables range over natural numbers / integers."
        to_prove = formal_statement
        approach = "Axiomatic Arithmetic & Core Lemma Application"
        steps = [
            "Apply the standard Lean 4 arithmetic law / decision procedure (`Nat.add_comm`, `omega`, or `ac_rfl`).",
            "Lean 4 verified that both sides of the equality are identical for all inputs.",
        ]
        conclusion = "The identity holds universally and is formally verified by Lean 4."
    else:
        steps = [
            f"Formalized statement: {formal_statement}",
            f"Applied verified Lean 4 proof strategy ({approach}).",
            "Lean 4 checked every logical step without `sorry` or `admit`.",
        ]
        conclusion = "The theorem is formally verified by Lean 4. Hence proved."

    return {
        "theorem": original_statement,
        "given": given,
        "to_prove": to_prove,
        "approach": approach,
        "steps": steps,
        "conclusion": conclusion,
    }
