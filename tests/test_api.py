"""End-to-end API and mathematical correctness tests (valid, identities, false statements)."""

import pytest
from fastapi.testclient import TestClient

from backend.ai_generator import gemini_generate_proof
from backend.lean_verifier import get_lean_environment_status
from main import app

client = TestClient(app)


def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_api_library_and_examples():
    ds = client.get("/api/dataset?difficulty=Basic&limit=20")
    assert ds.status_code == 200
    assert len(ds.json()["records"]) > 0
    for r in ds.json()["records"]:
        assert r["difficulty"] == "Basic"

    ex = client.get("/api/examples?difficulty=Basic")
    assert ex.status_code == 200
    assert len(ex.json()["examples"]) >= 5


@pytest.mark.parametrize(
    "stmt",
    [
        "Prove that the sum of two even integers is even.",
        "Prove that the sum of two odd integers is even.",
        "Show that the product of two odd integers is odd.",
        "Prove that multiplying an integer by zero gives zero.",
        "Show that addition of natural numbers is commutative.",
        "Prove that multiplication is associative for natural numbers.",
        "Show that multiplication distributes over addition for integers.",
        "Prove that adding zero to a natural number does not change it.",
        "Show that a number divisible by 4 is divisible by 2.",
        "Prove that if P and Q are true, then Q and P are true.",
        "Prove that (a+b)^2 = a^2+2ab+b^2 for integers.",
        "Prove that a^2-b^2 = (a-b)(a+b) for integers.",
        "Prove that the sum of the first n natural numbers is n(n+1)/2.",
    ],
)
def test_valid_basic_and_intermediate_theorems(stmt: str):
    if not get_lean_environment_status()["lean_available"]:
        pytest.skip("Lean 4 not installed")
    res = client.post(
        "/api/prove",
        json={"statement": stmt, "input_mode": "natural_language", "max_attempts": 3, "use_ai": False},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["final_status"] == "VERIFIED", f"Failed on: {stmt} -> {data.get('attempts')}"
    assert len(data["structured_explanation"]["steps"]) >= 2


@pytest.mark.parametrize(
    "false_stmt",
    [
        "Prove that every integer is even.",
        "Prove that n+1=n for every natural number.",
        "Prove that the sum of two odd integers is odd.",
        "Prove that 2+2=5.",
    ],
)
def test_false_statements_never_verified(false_stmt: str):
    res = client.post(
        "/api/prove",
        json={"statement": false_stmt, "input_mode": "natural_language", "max_attempts": 2, "use_ai": False},
    )
    assert res.status_code == 200
    assert res.json()["final_status"] != "VERIFIED"


def test_real_number_theorem_not_falsely_verified():
    res = client.post(
        "/api/prove",
        json={
            "statement": "Prove that the square of any real number is non-negative.",
            "input_mode": "natural_language",
            "max_attempts": 2,
            "use_ai": False,
        },
    )
    assert res.status_code == 200
    assert res.json()["final_status"] == "UNSUPPORTED ENVIRONMENT"


def test_history_flags_legacy_bugs():
    from backend.database import get_connection, init_db
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO theorems (original_statement, formal_statement, domain, difficulty, final_status, total_attempts, execution_time, mode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("Prove that the square of a non-negative real number is non-negative.", "∀ x : Int, x ≥ 0 → x * x ≥ 0", "Inequalities", "Basic", "VERIFIED", 1, 1.0, "Legacy"),
        )
        conn.commit()
    init_db()
    hist = client.get("/api/history?limit=100").json()["history"]
    flagged = [h for h in hist if h.get("flag_note")]
    assert len(flagged) >= 1


def test_gemini_unavailable_graceful():
    out = gemini_generate_proof(
        original_question="Prove a + b = b + a",
        frozen_formal_statement="∀ a b : Nat, a + b = b + a",
        domain="Arithmetic",
        retrieved_items=[],
    )
    assert out["status"] in ("UNAVAILABLE", "OK", "ERROR")
