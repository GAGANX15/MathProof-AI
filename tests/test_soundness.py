"""Soundness & verification regression tests (Section 6)."""

from unittest.mock import patch

from backend.formalizer import formalize_statement
from backend.lean_verifier import _check_axioms_clean, verify_lean_proof
from backend.proof_engine import ProofEngine


def test_valid_proof_of_true_proposition():
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "omega")
    assert res["status"] == "VERIFIED"
    assert "#print axioms target_theorem" in res["lean_code"]


def test_invalid_proof_of_true_proposition():
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "rfl")
    assert res["status"] == "NOT VERIFIED"
    assert res["error_message"]


def test_false_product_of_two_odd_is_even_rejected():
    form = formalize_statement("Prove that the product of two odd integers is even.", use_ai=False)
    assert form["status"] == "OK"
    assert "2 * k + 1" in form["formal_statement"]
    assert "2 * m + 1" in form["formal_statement"]
    assert form["formal_statement"].rstrip().endswith("2 * s")

    res = ProofEngine().prove("Prove that the product of two odd integers is even.", use_ai=False, persist=False)
    assert res["final_status"] == "NOT VERIFIED"


def test_false_sum_of_two_even_is_odd_rejected():
    res = ProofEngine().prove("Sum of two even integers is odd.", use_ai=False, persist=False)
    assert res["final_status"] == "NOT VERIFIED"


def test_false_positive_mul_zero_rejected():
    res = ProofEngine().prove("Multiplication of two positive integers always gives zero.", use_ai=False, persist=False)
    assert res["final_status"] == "NOT VERIFIED"


def test_mismatched_proposition_rejected():
    with patch("backend.lean_verifier.build_lean_file_content", return_value="theorem other : 1 = 1 := by\n  rfl\n"):
        res = verify_lean_proof("∀ n : Nat, n + 1 = n", "rfl")
        assert res["status"] == "NOT VERIFIED"


def test_incomplete_proof_and_unauthorized_axioms_rejected():
    assert verify_lean_proof("∀ a : Nat, a = a", "sorry")["status"] == "NOT VERIFIED"
    assert verify_lean_proof("∀ a : Nat, a = a", "admit")["status"] == "NOT VERIFIED"
    assert verify_lean_proof("∀ a : Nat, a = a", "axiom hack : False\nexact False.elim hack")["status"] == "NOT VERIFIED"
    ok, msg = _check_axioms_clean("'target_theorem' depends on axioms: [sorryAx]", "")
    assert ok is False and "sorry" in msg.lower()


def test_no_stale_cached_verification_across_propositions():
    engine = ProofEngine()
    r1 = engine.prove("Product of two odd integers is odd.", use_ai=False, persist=False)
    r2 = engine.prove("Product of two odd integers is even.", use_ai=False, persist=False)
    assert r1["final_status"] == "VERIFIED"
    assert r2["final_status"] == "NOT VERIFIED"
