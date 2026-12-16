"""FastAPI backend for MathProof AI (Mathematical Theorem Prover AI)."""

import json
import threading
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.ai_generator import is_gemini_configured
from backend.database import get_dashboard_stats, get_history, get_theorem_detail, init_db
from backend.evaluator import run_benchmark_evaluation
from backend.formalizer import formalize_statement
from backend.lean_verifier import get_lean_environment_status, verify_lean_proof
from backend.proof_engine import ProofEngine
from config import (
    DATASET_METADATA_PATH,
    EVALUATION_JSON_PATH,
    FRONTEND_DIR,
    MAX_INPUT_LENGTH,
    MAX_PROOF_ATTEMPTS,
    THEOREMS_CSV_PATH,
)

app = FastAPI(
    title="MathProof AI — Mathematical Theorem Prover AI",
    description="Understand Mathematics. Generate Proofs. Verify Results.",
    version="2.0.0",
)

init_db()
proof_engine = ProofEngine()
_prove_semaphore = threading.Semaphore(4)


class ProveRequest(BaseModel):
    statement: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)
    input_mode: Literal["auto", "natural_language", "formal"] = "auto"
    domain: str = "Auto"
    difficulty: Literal["Basic", "Intermediate", "Advanced"] = "Basic"
    max_attempts: int = Field(default=MAX_PROOF_ATTEMPTS, ge=1, le=5)
    use_ai: bool = True


class FormalizeRequest(BaseModel):
    statement: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)
    input_mode: Literal["auto", "natural_language", "formal"] = "auto"
    use_ai: bool = True


class VerifyRequest(BaseModel):
    formal_statement: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)
    candidate_tactics: str = Field(..., min_length=1, max_length=MAX_INPUT_LENGTH)


class EvaluateRequest(BaseModel):
    basic_n: int = Field(default=10, ge=3, le=25)
    intermediate_n: int = Field(default=8, ge=3, le=15)
    advanced_n: int = Field(default=12, ge=3, le=20)
    seed: int = 42
    max_attempts: int = Field(default=3, ge=1, le=5)


DEMO_EXAMPLES = [
    # BASIC (6)
    {"title": "Sum of Two Even Integers", "statement": "Prove that the sum of two even integers is even.", "difficulty": "Basic", "domain": "Number Theory", "input_mode": "natural_language", "symbol": "2k"},
    {"title": "Sum of Two Odd Integers", "statement": "Prove that the sum of two odd integers is even.", "difficulty": "Basic", "domain": "Number Theory", "input_mode": "natural_language", "symbol": "2k+1"},
    {"title": "Multiplication by Zero", "statement": "Prove that multiplying an integer by zero gives zero.", "difficulty": "Basic", "domain": "Arithmetic", "input_mode": "natural_language", "symbol": "×0"},
    {"title": "Commutative Property", "statement": "Prove that addition of natural numbers is commutative.", "difficulty": "Basic", "domain": "Arithmetic", "input_mode": "natural_language", "symbol": "a+b"},
    {"title": "Product of Odd Integers", "statement": "Show that the product of two odd integers is odd.", "difficulty": "Basic", "domain": "Number Theory", "input_mode": "natural_language", "symbol": "p·q"},
    {"title": "Basic Logical Implication", "statement": "Prove that if P and Q are true, then Q and P are true.", "difficulty": "Basic", "domain": "Logic", "input_mode": "natural_language", "symbol": "P∧Q"},
    # INTERMEDIATE (6)
    {"title": "Square of a Sum", "statement": "Prove that (a+b)^2 = a^2+2ab+b^2 for integers.", "difficulty": "Intermediate", "domain": "Algebra", "input_mode": "natural_language", "symbol": "(a+b)²"},
    {"title": "Difference of Two Squares", "statement": "Prove that a^2-b^2 = (a-b)(a+b) for integers.", "difficulty": "Intermediate", "domain": "Algebra", "input_mode": "natural_language", "symbol": "a²-b²"},
    {"title": "Mathematical Induction", "statement": "Prove that the sum of the first n natural numbers is n(n+1)/2.", "difficulty": "Intermediate", "domain": "Induction", "input_mode": "natural_language", "symbol": "∑n"},
    {"title": "Divisibility", "statement": "Show that a number divisible by 4 is divisible by 2.", "difficulty": "Intermediate", "domain": "Number Theory", "input_mode": "natural_language", "symbol": "4∣n"},
    {"title": "De Morgan's Laws", "statement": "Prove De Morgan's law for disjunction.", "difficulty": "Intermediate", "domain": "Logic", "input_mode": "natural_language", "symbol": "¬(P∨Q)"},
    {"title": "Sum of Natural Numbers", "statement": "∀ n : Nat, 2 * (List.sum (List.range (n + 1))) = n * (n + 1)", "difficulty": "Intermediate", "domain": "Induction", "input_mode": "formal", "symbol": "ℕ"},
    # ADVANCED (MiniF2F & Formal Challenges)
    {"title": "Linear Binomial Expansion", "statement": "∀ y : Int, 7 * (3 * y + 2) = 21 * y + 14", "difficulty": "Advanced", "domain": "Algebra", "input_mode": "formal", "symbol": "7(3y+2)"},
    {"title": "Difference of Squares Identity", "statement": "∀ a b : Int, (a + b) * (a - b) = a * a - b * b", "difficulty": "Advanced", "domain": "Algebra", "input_mode": "formal", "symbol": "a²-b²"},
    {"title": "Associative Law of Addition", "statement": "∀ a b c : Nat, (a + b) + c = a + (b + c)", "difficulty": "Advanced", "domain": "Arithmetic", "input_mode": "formal", "symbol": "assoc"},
    {"title": "Transitivity of Implication", "statement": "∀ P Q R : Prop, (P → Q) → (Q → R) → (P → R)", "difficulty": "Advanced", "domain": "Logic", "input_mode": "formal", "symbol": "P⇒R"},
    {"title": "Non-Negativity of Real Squares", "statement": "Prove that the square of any real number is non-negative.", "difficulty": "Advanced", "domain": "Inequalities", "input_mode": "natural_language", "symbol": "ℝ"},
    {"title": "Odd Prime Counterexample Check", "statement": "All odd integers are prime", "difficulty": "Advanced", "domain": "Number Theory", "input_mode": "natural_language", "symbol": "✗"},
]


@app.get("/api/health")
def api_health() -> dict:
    lean_env = get_lean_environment_status()
    return {
        "status": "ok",
        "lean_available": lean_env["lean_available"],
        "lean_mode": lean_env["mode"],
        "lean_version": lean_env["version"],
        "mathlib_available": lean_env["mathlib_available"],
        "gemini_configured": is_gemini_configured(),
        "ai_mode": "Gemini AI + RAG" if is_gemini_configured() else "Offline AI-assisted Proof Search",
        "retriever_method": proof_engine.retriever.method,
    }


@app.post("/api/prove")
def api_prove(req: ProveRequest) -> dict:
    if not _prove_semaphore.acquire(timeout=5):
        raise HTTPException(status_code=429, detail="Server busy; please retry shortly.")
    try:
        return proof_engine.prove(
            statement=req.statement,
            input_mode=req.input_mode,
            domain_override=req.domain,
            difficulty=req.difficulty,
            max_attempts=req.max_attempts,
            use_ai=req.use_ai,
            persist=True,
        )
    finally:
        _prove_semaphore.release()


@app.post("/api/formalize")
def api_formalize(req: FormalizeRequest) -> dict:
    return formalize_statement(
        req.statement,
        input_mode=req.input_mode,
        use_ai=req.use_ai and is_gemini_configured(),
    )


@app.post("/api/verify")
def api_verify(req: VerifyRequest) -> dict:
    return verify_lean_proof(req.formal_statement, req.candidate_tactics)


@app.get("/api/examples")
def api_examples(difficulty: str = Query(default="All")) -> dict:
    if difficulty and difficulty != "All":
        return {"examples": [e for e in DEMO_EXAMPLES if e["difficulty"] == difficulty]}
    return {"examples": DEMO_EXAMPLES}


@app.get("/api/dataset")
def api_dataset(
    search: str = Query(default="", max_length=200),
    difficulty: str = Query(default="Basic"),
    domain: str = Query(default="All"),
    source: str = Query(default="All"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=24, ge=1, le=400),
) -> dict:
    if not THEOREMS_CSV_PATH.exists():
        return {"total": 0, "records": []}
    df = pd.read_csv(THEOREMS_CSV_PATH).fillna("")
    if difficulty and difficulty != "All":
        df = df[df["difficulty"] == difficulty]
    if domain and domain != "All":
        df = df[df["domain"] == domain]
    if source and source != "All":
        df = df[df["source_name"] == source]
    if search:
        s = search.lower()
        mask = (
            df["display_title"].str.lower().str.contains(s, regex=False)
            | df["theorem_name"].str.lower().str.contains(s, regex=False)
            | df["natural_language_statement"].str.lower().str.contains(s, regex=False)
            | df["mathematical_expression"].str.lower().str.contains(s, regex=False)
            | df["formal_lean_statement"].str.lower().str.contains(s, regex=False)
        )
        df = df[mask]
    records = df.iloc[offset : offset + limit].to_dict(orient="records")
    return {"total": len(df), "records": records}


@app.get("/api/dataset/stats")
def api_dataset_stats() -> dict:
    if not DATASET_METADATA_PATH.exists():
        return {"total_processed_records": 0}
    return json.loads(DATASET_METADATA_PATH.read_text(encoding="utf-8"))


@app.get("/api/dataset/download")
def api_dataset_download():
    if not THEOREMS_CSV_PATH.exists():
        raise HTTPException(status_code=404, detail="Dataset CSV not found.")
    return FileResponse(
        path=str(THEOREMS_CSV_PATH),
        media_type="text/csv",
        filename="mathproof_unified_theorems.csv",
    )


@app.get("/api/history")
def api_history(limit: int = Query(default=50, ge=1, le=200)) -> dict:
    return {"history": get_history(limit=limit)}


@app.get("/api/history/{theorem_id}")
def api_history_detail(theorem_id: int) -> dict:
    detail = get_theorem_detail(theorem_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Theorem record not found.")
    return detail


@app.get("/api/stats")
def api_stats() -> dict:
    db_stats = get_dashboard_stats()
    ds_stats = api_dataset_stats()
    health = api_health()
    clf_metrics = proof_engine.classifier.metrics or {}
    return {
        **db_stats,
        "dataset_records": ds_stats.get("total_processed_records", 0),
        "dataset_difficulties": ds_stats.get("difficulties", {}),
        "dataset_domains": ds_stats.get("domains", {}),
        "dataset_sources": ds_stats.get("sources", {}),
        "ai_mode": health["ai_mode"],
        "lean_available": health["lean_available"],
        "lean_mode": health["lean_mode"],
        "lean_version": health["lean_version"],
        "retriever_method": health["retriever_method"],
        "classifier_metrics": {
            "model_type": clf_metrics.get("model_type", "TF-IDF + LogisticRegression"),
            "accuracy": clf_metrics.get("accuracy"),
            "f1_weighted": clf_metrics.get("f1_weighted"),
            "label_note": clf_metrics.get("label_note", ""),
            "confusion_matrix": clf_metrics.get("confusion_matrix", []),
            "classes": clf_metrics.get("classes", []),
        },
    }


@app.get("/api/evaluation")
def api_evaluation() -> dict:
    if not EVALUATION_JSON_PATH.exists():
        return {"status": "Not Evaluated"}
    return json.loads(EVALUATION_JSON_PATH.read_text(encoding="utf-8"))


@app.post("/api/evaluate")
def api_evaluate(req: EvaluateRequest) -> dict:
    return run_benchmark_evaluation(
        basic_n=req.basic_n,
        intermediate_n=req.intermediate_n,
        advanced_n=req.advanced_n,
        seed=req.seed,
        max_attempts=req.max_attempts,
        use_ai=is_gemini_configured(),
    )


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index():
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(str(index_path))
