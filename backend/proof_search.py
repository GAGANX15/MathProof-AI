"""Dynamic goal-driven Lean 4 proof candidate generator (independent of dataset lookup)."""

import re
from typing import Any


CORE_DOMAIN_TACTICS: dict[str, list[tuple[str, str]]] = {
    "Arithmetic": [
        ("omega", "Linear arithmetic decision procedure over Nat and Int"),
        ("decide", "Decidable ground proposition checker"),
        ("rfl", "Reflexivity of definitional equality"),
        ("simp", "Core Lean 4 simplification"),
        ("ac_rfl", "Associativity-commutativity reflexivity"),
    ],
    "Number Theory": [
        ("omega", "Linear arithmetic and divisibility/modulo reasoning"),
        ("decide", "Decidable numeric check"),
        ("simp", "Core simplification"),
    ],
    "Algebra": [
        ("omega", "Linear integer/natural algebra"),
        ("ac_rfl", "Associativity and commutativity normalization"),
        ("simp", "Core algebraic simplification"),
    ],
    "Inequalities": [
        ("omega", "Linear inequality solver over Nat and Int"),
        ("intro x hx; exact Int.mul_nonneg hx hx", "Non-negativity of x * x for x ≥ 0"),
        ("decide", "Decidable inequality check"),
    ],
    "Logic": [
        ("decide", "Decidable propositional tautology"),
        ("simp", "Core propositional simplification"),
    ],
}

MATHLIB_EXTRA_TACTICS: dict[str, list[tuple[str, str]]] = {
    "Algebra": [("ring", "Ring normalization (Mathlib)"), ("norm_num", "Numeric normalization (Mathlib)")],
    "Inequalities": [("linarith", "Linear arithmetic (Mathlib)"), ("nlinarith", "Nonlinear arithmetic (Mathlib)"), ("positivity", "Positivity prover (Mathlib)")],
    "Logic": [("tauto", "Propositional tautology (Mathlib)"), ("aesop", "Automated search (Mathlib)")],
}


def _extract_binders(formal_statement: str) -> tuple[list[str], str]:
    """Extract top-level `∀ v1 v2 : Type, body` variable names and body."""
    m = re.match(r"^∀\s+([a-zA-Z0-9_\s]+?)\s*:\s*[A-Za-z0-9_ℕℤℝ]+\s*,\s*([\s\S]+)$", formal_statement.strip())
    if m:
        vars_list = [v for v in m.group(1).split() if v]
        return vars_list, m.group(2).strip()
    return [], formal_statement.strip()


def generate_offline_candidates(
    domain: str,
    formal_statement: str,
    retrieved_items: list[dict[str, Any]],
    mathlib_available: bool = False,
    previous_error: str = "",
) -> list[dict[str, str]]:
    """Dynamically synthesize Lean 4 proof candidates from the formal goal structure & retrieval."""
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()

    def add_candidate(tactics: str, strategy: str) -> None:
        t = tactics.strip()
        if t and t not in seen:
            seen.add(t)
            candidates.append({"tactics": t, "strategy": strategy})

    s = formal_statement.strip()
    sl = s.lower()
    vars_list, body = _extract_binders(s)

    # 1. Dynamic Existential Divisibility / Multiples / Parity Goals
    hyps = re.findall(r"\(∃\s+([a-zA-Z0-9_]+)\s*:\s*Int\s*,\s*([a-zA-Z0-9_]+)\s*=\s*(\d+)\s*\*\s*\1(?:\s*\+\s*(\d+))?\)", s)
    goal_m = re.search(r"∃\s+([a-zA-Z0-9_]+)\s*:\s*Int\s*,\s*([^=]+?)\s*=\s*(\d+)\s*\*\s*\1(?:\s*\+\s*(\d+))?\s*$", s)

    if hyps and goal_m:
        goal_lhs = goal_m.group(2).strip()
        goal_mult = int(goal_m.group(3))
        goal_rem = int(goal_m.group(4) or 0)

        intro_vars = " ".join(vars_list) if vars_list else " ".join(h[1] for h in hyps)
        intro_pats = " ".join(f"⟨{h[0]}, h{h[0]}⟩" for h in hyps)

        # Case A: Linear sum of hypotheses (e.g. a + b, a + b + c, or single n)
        if "*" not in goal_lhs:
            # Divisibility A * k -> B * m (single hyp)
            if len(hyps) == 1:
                w0, _, c0, r0 = hyps[0]
                c0_int, r0_int = int(c0), int(r0 or 0)
                if r0_int == 0 and goal_rem == 0 and c0_int % goal_mult == 0:
                    factor = c0_int // goal_mult
                    add_candidate(
                        f"intro {intro_vars} {intro_pats}\nexact ⟨{factor} * {w0}, by omega⟩",
                        f"Dynamic Divisibility Witness ({c0_int}k = {goal_mult}·({factor}k))",
                    )
            # N-ary sum of multiples / parity (e.g. 2k + 2m + 2p, 17k + 17m, (2k+1)+(2m+1))
            elif all(int(h[2]) == goal_mult for h in hyps):
                rems = [int(h[3] or 0) for h in hyps]
                rem_sum = sum(rems)
                if (rem_sum - goal_rem) % goal_mult == 0:
                    extra = (rem_sum - goal_rem) // goal_mult
                    w_sum = " + ".join(h[0] for h in hyps) + (f" + {extra}" if extra != 0 else "")
                    add_candidate(
                        f"intro {intro_vars} {intro_pats}\nexact ⟨{w_sum}, by omega⟩",
                        f"Dynamic Constructive Linear Witness (mod {goal_mult})",
                    )

        # Case B: Product or square of two parity expressions (e.g. a * b or a * a)
        elif "*" in goal_lhs:
            if len(hyps) == 2:
                (w1, v1, c1, r1), (w2, v2, c2, r2) = hyps
                c1_i, r1_i, c2_i, r2_i = int(c1), int(r1 or 0), int(c2), int(r2 or 0)
                if c1_i == 2 and c2_i == 2 and goal_mult == 2:
                    if r1_i == 1 and r2_i == 1 and goal_rem == 1:
                        add_candidate(
                            f"intro {intro_vars} {intro_pats}\nrefine ⟨2 * ({w1} * {w2}) + {w1} + {w2}, ?_⟩\nrw [h{w1}, h{w2}]\nsimp [Int.mul_add, Int.add_mul, Int.mul_assoc]\nrw [Int.mul_left_comm {w1} 2 {w2}]\nomega",
                            "Dynamic Algebraic Witness (Odd × Odd = Odd)",
                        )
                    elif r1_i == 1 and r2_i == 0 and goal_rem == 0:
                        add_candidate(
                            f"intro {intro_vars} {intro_pats}\nrefine ⟨(2 * {w1} + 1) * {w2}, ?_⟩\nrw [h{w1}, h{w2}]\nrw [Int.mul_left_comm (2 * {w1} + 1) 2 {w2}]",
                            "Dynamic Constructive Witness (Odd × Even = Even)",
                        )
                    elif r1_i == 0 and r2_i == 1 and goal_rem == 0:
                        add_candidate(
                            f"intro {intro_vars} {intro_pats}\nrefine ⟨{w1} * {v2}, ?_⟩\nrw [h{w1}, Int.mul_assoc]",
                            "Dynamic Constructive Witness (Even × Odd = Even)",
                        )
                    elif r1_i == 0 and r2_i == 0 and goal_rem == 0:
                        add_candidate(
                            f"intro {intro_vars} {intro_pats}\nrefine ⟨2 * ({w1} * {w2}), ?_⟩\nrw [h{w1}, h{w2}]\nsimp [Int.mul_assoc, Int.mul_left_comm]",
                            "Dynamic Constructive Witness (Even × Even = Even)",
                        )
            elif len(hyps) == 1:
                w1, v1, c1, r1 = hyps[0]
                r1_i = int(r1 or 0)
                if r1_i == 1 and goal_rem == 1:
                    add_candidate(
                        f"intro {intro_vars} {intro_pats}\nrefine ⟨2 * ({w1} * {w1}) + 2 * {w1}, ?_⟩\nrw [h{w1}]\nsimp [Int.mul_add, Int.add_mul, Int.mul_assoc]\nrw [Int.mul_left_comm {w1} 2 {w1}]\nomega",
                        "Dynamic Algebraic Witness (Odd² = Odd)",
                    )
                elif r1_i == 0 and goal_rem == 0:
                    add_candidate(
                        f"intro {intro_vars} {intro_pats}\nrefine ⟨2 * ({w1} * {w1}), ?_⟩\nrw [h{w1}]\nsimp [Int.mul_assoc, Int.mul_left_comm]",
                        "Dynamic Constructive Witness (Even² = Even)",
                    )

    # 2. Dynamic Induction (List.sum / List.range)
    if "list.sum" in sl and "list.range" in sl:
        add_candidate(
            "intro n\ninduction n with\n| zero => rfl\n| succ n ih =>\n  rw [List.range_succ, List.sum_append, List.sum_singleton]\n  rw [Nat.mul_add, ih]\n  simp [Nat.mul_add, Nat.add_mul, Nat.mul_comm]\n  omega",
            "Mathematical Induction on Nat (Sum of First n Naturals)",
        )

    # 3. Dynamic Algebraic / Polynomial Equalities over Int (SymPy-generalizable!)
    if ": Int," in s and "=" in body and "∃" not in body and "→" not in body:
        v_intro = " ".join(vars_list) if vars_list else "x"
        if len(vars_list) >= 2:
            v1, v2 = vars_list[0], vars_list[1]
            add_candidate(
                f"intro {v_intro}\nsimp [Int.pow_succ, Int.pow_zero, Int.sub_eq_add_neg, Int.mul_add, Int.add_mul, Int.mul_neg, Int.neg_mul, Int.mul_assoc, Int.add_assoc]\ntry rw [Int.mul_comm {v2} {v1}]\nomega",
                "Dynamic Polynomial Expansion & Commutativity over Int",
            )
        else:
            add_candidate(
                f"intro {v_intro}\nsimp [Int.pow_succ, Int.pow_zero, Int.sub_eq_add_neg, Int.mul_add, Int.add_mul, Int.mul_neg, Int.neg_mul, Int.mul_assoc, Int.add_assoc]\nomega",
                "Dynamic Polynomial Expansion over Int",
            )

    # 4. Dynamic Equality Chains (e.g. a = b → b = c → a = c, any variable names)
    if "=" in body and "→" in body and "∃" not in body and len(vars_list) >= 2:
        v_intro = " ".join(vars_list)
        if len(vars_list) == 3:
            add_candidate(f"intro {v_intro} h1 h2\nexact h1.trans h2", "Dynamic Equality Transitivity (h1.trans h2)")
        elif len(vars_list) == 2:
            add_candidate(f"intro {v_intro} h\nexact h.symm", "Dynamic Equality Symmetry (h.symm)")
        add_candidate(f"intro {v_intro}\nomega", "Dynamic Linear Arithmetic Solver (omega)")

    # 5. Dynamic Propositional Logic (any variable names)
    if ": Prop," in s:
        v_intro = " ".join(vars_list) if vars_list else "P Q"
        if "¬(" in s and "↔" in s:
            add_candidate(
                f"intro {v_intro}\nconstructor\n· intro h\n  exact ⟨fun hp => h (Or.inl hp), fun hq => h (Or.inr hq)⟩\n· intro ⟨hnp, hnq⟩ hpq\n  cases hpq with\n  | inl hp => exact hnp hp\n  | inr hq => exact hnq hq",
                "Constructive Equivalence Proof (De Morgan's Law)",
            )
        elif "∧" in body and "→" in body:
            add_candidate(f"intro {v_intro} ⟨hp, hq⟩\nexact ⟨hq, hp⟩", "Dynamic Conjunction Elimination & Introduction")
        elif "∨" in body and "→" in body:
            add_candidate(f"intro {v_intro} h\ncases h with\n| inl hp => exact Or.inr hp\n| inr hq => exact Or.inl hq", "Dynamic Disjunction Case Analysis")
        elif body.count("→") >= 3:
            add_candidate(f"intro {v_intro} hpq hqr hp\nexact hqr (hpq hp)", "Dynamic Hypothetical Syllogism (Implication Transitivity)")

    # 6. Multiplicative / Additive Identities, Commutativity & Associativity
    if "* 0 = 0" in s:
        add_candidate("intro a; simp", "Multiplicative Zero Property")
    if "* 1 =" in s or "+ 0 =" in s:
        add_candidate("intro a; simp", "Identity Element Property")
    if domain != "Logic" and ": Nat," in s and "=" in body and len(vars_list) == 2:
        v_intro = " ".join(vars_list)
        if "+" in body and "*" not in body:
            add_candidate(f"intro {v_intro}\nexact Nat.add_comm {v_intro}", "Commutativity of Nat Addition")
        elif "*" in body and "+" not in body:
            add_candidate(f"intro {v_intro}\nexact Nat.mul_comm {v_intro}", "Commutativity of Nat Multiplication")
    if ": Nat," in s and "*" in body and "=" in body and len(vars_list) == 3:
        add_candidate(f"intro {' '.join(vars_list)}; exact Nat.mul_assoc {' '.join(vars_list)}", "Associativity of Nat Multiplication")
    if ": Int," in s and "*" in body and "+" in body and "=" in body and len(vars_list) == 3:
        add_candidate(f"intro {' '.join(vars_list)}; exact Int.mul_add {' '.join(vars_list)}", "Distributivity over Int")

    # If domain is explicitly Logic on a non-Prop goal, try Logic tactics first before algebraic/retrieval fallbacks
    if domain == "Logic" and ": Prop," not in s:
        for tac, desc in CORE_DOMAIN_TACTICS["Logic"]:
            add_candidate(tac, desc)

    # 7. Retrieval-Guided Tactics from Knowledge Base
    for item in retrieved_items[:3]:
        for tac in item.get("recommended_tactics", []):
            if not mathlib_available and any(m in tac for m in ["ring", "linarith", "nlinarith", "norm_num", "positivity", "tauto", "aesop"]):
                continue
            if "mul_" in tac and "*" not in body:
                continue
            if "add_" in tac and "+" not in body:
                continue
            if vars_list and not tac.lstrip().startswith("intro"):
                v_intro = " ".join(vars_list)
                if tac.strip().endswith(" _ _" * (len(vars_list) // 2)) and tac.count(" _") == len(vars_list):
                    base_tac = tac.rsplit(" _", len(vars_list))[0]
                    add_candidate(f"intro {v_intro}\n{base_tac} {v_intro}", f"Retrieval-Guided Tactic ({item.get('title', 'KB')})")
                    continue
                add_candidate(f"intro {v_intro}\n{tac}", f"Retrieval-Guided Tactic ({item.get('title', 'KB')})")
            add_candidate(tac, f"Retrieval-Guided Tactic ({item.get('title', 'KB')})")

    # 8. Mathlib Tactics if available
    if mathlib_available:
        for tac, desc in MATHLIB_EXTRA_TACTICS.get(domain, []):
            add_candidate(tac, desc)

    # 9. Core Domain & General Fallbacks
    for tac, desc in CORE_DOMAIN_TACTICS.get(domain, CORE_DOMAIN_TACTICS["Arithmetic"]):
        if vars_list and tac in {"ac_rfl", "rfl", "simp", "omega"}:
            add_candidate(f"intro {' '.join(vars_list)}\n{tac}", desc)
        add_candidate(tac, desc)

    for tac, desc in [
        ("omega", "Linear arithmetic (omega)"),
        ("simp", "Core simplification (simp)"),
        ("decide", "Decidable check (decide)"),
        ("rfl", "Reflexivity (rfl)"),
        ("ac_rfl", "AC reflexivity (ac_rfl)"),
    ]:
        add_candidate(tac, desc)

    if previous_error and "unknown tactic" in previous_error.lower():
        candidates = [c for c in candidates if c["tactics"].split()[0] not in previous_error]

    return candidates
