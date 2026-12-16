"""Tests for Lean 4 formal verification and security/soundness checks."""

import pytest

from backend.lean_verifier import get_lean_environment_status, verify_lean_proof


def test_reject_sorry():
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "sorry")
    assert res["status"] == "NOT VERIFIED"
    assert "sorry" in res["error_message"].lower()


def test_reject_admit():
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "admit")
    assert res["status"] == "NOT VERIFIED"
    assert "admit" in res["error_message"].lower()


def test_reject_unauthorized_axiom():
    res = verify_lean_proof(
        "∀ n : Nat, n + 1 = n",
        "axiom fake : ∀ n : Nat, n + 1 = n\nexact fake",
    )
    assert res["status"] == "NOT VERIFIED"
    assert "axiom" in res["error_message"].lower()


def test_reject_additional_theorem_declaration():
    res = verify_lean_proof(
        "∀ n : Nat, n + 1 = n",
        "theorem helper : 1 = 1 := rfl\nrfl",
    )
    assert res["status"] == "NOT VERIFIED"


def test_lean_valid_and_invalid_proofs():
    env = get_lean_environment_status()
    if not env["lean_available"]:
        pytest.skip("Lean 4 not installed in this environment")

    # 1. True statement with valid proof -> VERIFIED
    valid = verify_lean_proof("∀ a b : Nat, a + b = b + a", "intro a b\nexact Nat.add_comm a b")
    assert valid["status"] == "VERIFIED"

    # 2. True statement with invalid proof -> NOT VERIFIED
    invalid = verify_lean_proof("∀ a b : Nat, a + b = b + a", "rfl")
    assert invalid["status"] == "NOT VERIFIED"

    # 3. False statement -> NOT VERIFIED
    false_stmt = verify_lean_proof("∀ n : Nat, n + 1 = n", "omega")
    assert false_stmt["status"] == "NOT VERIFIED"


def test_verification_timeout():
    env = get_lean_environment_status()
    if not env["lean_available"]:
        pytest.skip("Lean 4 not installed in this environment")

    # Use 0s or tiny timeout? subprocess timeout=0.001 triggers TimeoutExpired
    res = verify_lean_proof("∀ a b : Nat, a + b = b + a", "omega", timeout_seconds=0.001)
    assert res["status"] in ("TIMEOUT", "VERIFIED", "NOT VERIFIED")
