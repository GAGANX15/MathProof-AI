"""Exact verification tests for TC-01 through TC-05 from Chapter 5 (Pages 23-24) of the project report."""

from backend.lean_verifier import verify_lean_proof
from backend.proof_engine import ProofEngine


def test_tc01_parity_theorem_verification():
    engine = ProofEngine()
    res = engine.prove("Sum of two even integers is even", use_ai=False, persist=False)
    assert res["final_status"] == "VERIFIED"
    assert res["total_attempts"] >= 1


def test_tc02_induction_proof_verification():
    engine = ProofEngine()
    res = engine.prove("Sum of first n natural numbers is n(n+1)/2", use_ai=False, persist=False)
    assert res["final_status"] == "VERIFIED"
    assert "induction" in res["verified_lean_code"]


def test_tc03_invalid_conjecture_rejection():
    engine = ProofEngine()
    res = engine.prove("All odd integers are prime", use_ai=False, persist=False)
    assert res["final_status"] == "NOT VERIFIED"


def test_tc04_anti_cheat_sorry_guard():
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "sorry")
    assert res["status"] == "NOT VERIFIED"
    assert "sorry" in res["error_message"].lower()


def test_tc05_error_refinement_recovery():
    """Verify that an initial failed Lean attempt captures error feedback and recovers on retry."""
    engine = ProofEngine()
    res = engine.prove("∀ a b : Nat, a + b = b + a", input_mode="formal", domain_override="Logic", max_attempts=5, use_ai=False, persist=False)
    assert res["final_status"] == "VERIFIED"
    assert res["total_attempts"] >= 2
    assert res["attempts"][0]["status"] == "NOT VERIFIED"
    assert res["attempts"][0]["error_message"]
    # Also explicitly verify error -> retry recovery flow
    att1 = verify_lean_proof("∀ a b : Nat, a + b = b + a", "rfl")
    assert att1["status"] == "NOT VERIFIED" and att1["error_message"]
    att2 = verify_lean_proof("∀ a b : Nat, a + b = b + a", "omega")
    assert att2["status"] == "VERIFIED"
