"""Tiered benchmark evaluation across Basic, Intermediate, and Advanced held-out test sets."""

import json
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from backend.database import save_evaluation_results
from backend.formalizer import extract_lean_proposition
from backend.lean_verifier import get_lean_environment_status
from backend.proof_engine import ProofEngine
from config import (
    CHARTS_DIR,
    EVALUATION_CSV_PATH,
    EVALUATION_JSON_PATH,
    RESULTS_DIR,
    THEOREMS_CSV_PATH,
)


def _summarize_tier(tier_results: list[dict[str, Any]], tier_name: str) -> dict[str, Any]:
    total = len(tier_results)
    if total == 0:
        return {"tier": tier_name, "sample_size": 0, "verified_count": 0, "proof_success_rate_pct": 0.0}
    verified = sum(1 for r in tier_results if r["verification_status"] == "VERIFIED")
    failed = sum(1 for r in tier_results if r["verification_status"] == "NOT VERIFIED")
    unsupported_env = sum(1 for r in tier_results if r["verification_status"] == "UNSUPPORTED ENVIRONMENT")
    timeouts = sum(1 for r in tier_results if r["verification_status"] == "TIMEOUT")
    compatible = sum(1 for r in tier_results if r.get("lean_compatibility") == "Lean 4 Core")
    pass1 = sum(1 for r in tier_results if r["verification_status"] == "VERIFIED" and r["attempts"] == 1)
    pass3 = sum(1 for r in tier_results if r["verification_status"] == "VERIFIED" and r["attempts"] <= 3)
    avg_time = round(sum(r["time_taken"] for r in tier_results) / total, 3)
    avg_att = round(sum(r["attempts"] for r in tier_results) / total, 2)
    return {
        "tier": tier_name,
        "sample_size": total,
        "compatible_count": compatible,
        "verified_count": verified,
        "failed_count": failed,
        "unsupported_env_count": unsupported_env,
        "timeout_count": timeouts,
        "proof_success_rate_pct": round(verified / total * 100.0, 2),
        "compatible_success_rate_pct": round(verified / compatible * 100.0, 2) if compatible > 0 else 0.0,
        "pass_at_1_pct": round(pass1 / total * 100.0, 2),
        "pass_at_3_pct": round(pass3 / total * 100.0, 2),
        "avg_proof_time_sec": avg_time,
        "avg_proof_attempts": avg_att,
    }


def run_benchmark_evaluation(
    basic_n: int = 10,
    intermediate_n: int = 8,
    advanced_n: int = 12,
    seed: int = 42,
    max_attempts: int = 3,
    use_ai: bool = False,
) -> dict[str, Any]:
    """Evaluate ProofEngine on reproducible held-out test samples across all 3 difficulty tiers."""
    df = pd.read_csv(THEOREMS_CSV_PATH).fillna("")
    split_col = "evaluation_split" if "evaluation_split" in df.columns else "original_split"
    test_df = df[df[split_col] == "test"].copy()

    engine = ProofEngine()
    lean_env = get_lean_environment_status()
    all_results: list[dict[str, Any]] = []

    tier_configs = [
        ("Basic", basic_n),
        ("Intermediate", intermediate_n),
        ("Advanced", advanced_n),
    ]

    for tier_name, limit_n in tier_configs:
        sub = test_df[test_df["difficulty"] == tier_name]
        if len(sub) == 0:
            continue
        sampled = sub.sample(n=min(limit_n, len(sub)), random_state=seed)
        for _, row in sampled.iterrows():
            formal = extract_lean_proposition(str(row["formal_lean_statement"]))
            compat = str(row.get("lean_compatibility", "Lean 4 Core"))
            res = engine.prove(
                statement=formal,
                input_mode="formal",
                domain_override=str(row.get("domain", "Auto")) or "Auto",
                difficulty=tier_name,
                max_attempts=max_attempts,
                use_ai=use_ai,
                persist=False,
            )
            all_results.append(
                {
                    "problem_id": str(row["theorem_id"]),
                    "theorem_name": str(row["theorem_name"]),
                    "domain": str(row.get("domain", "Other")),
                    "difficulty": tier_name,
                    "dataset_split": "test",
                    "lean_compatibility": compat,
                    "verification_status": res["final_status"],
                    "attempts": res["total_attempts"],
                    "time_taken": res["execution_time"],
                    "execution_mode": res["mode"],
                    "lean_mode": lean_env["mode"],
                }
            )

    by_tier = {
        t: _summarize_tier([r for r in all_results if r["difficulty"] == t], t)
        for t, _ in tier_configs
    }
    overall = _summarize_tier(all_results, "Overall")

    # Also evaluate genuinely unseen theorems (verified absent from dataset)
    unseen_eval = run_unseen_evaluation(engine=engine, df=df, max_attempts=max_attempts, use_ai=use_ai)

    summary = {
        "status": "Evaluated",
        "random_seed": seed,
        "dataset_split": "test",
        "execution_mode": all_results[0]["execution_mode"] if all_results else "Offline AI-assisted Proof Search",
        "lean_mode": lean_env["mode"],
        "mathlib_available": lean_env["mathlib_available"],
        "sample_size": overall["sample_size"],
        "verified_count": overall["verified_count"],
        "failed_count": overall.get("failed_count", 0),
        "timeout_count": overall.get("timeout_count", 0),
        "unavailable_count": overall.get("unsupported_env_count", 0),
        "proof_success_rate_pct": overall["proof_success_rate_pct"],
        "pass_at_1_pct": overall.get("pass_at_1_pct", 0.0),
        "pass_at_3_pct": overall.get("pass_at_3_pct", 0.0),
        "avg_proof_time_sec": overall.get("avg_proof_time_sec", 0.0),
        "avg_proof_attempts": overall.get("avg_proof_attempts", 0.0),
        "by_difficulty": by_tier,
        "unseen_evaluation": unseen_eval,
        "note": (
            "Basic theorems come from NNG4 (Lean 4 Core compatible). "
            "Intermediate and Advanced (MiniF2F) theorems largely require Mathlib4 symbols not installed in Lean 4 Core mode."
            if not lean_env["mathlib_available"]
            else "Evaluated with Lean 4 + Mathlib."
        ),
        "results": all_results,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    EVALUATION_JSON_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    pd.DataFrame(all_results).to_csv(EVALUATION_CSV_PATH, index=False)
    save_evaluation_results(all_results)
    _generate_evaluation_charts(summary)
    return summary


def _generate_evaluation_charts(summary: dict[str, Any]) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    tiers = ["Basic", "Intermediate", "Advanced"]
    rates = [summary["by_difficulty"].get(t, {}).get("proof_success_rate_pct", 0.0) for t in tiers]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(tiers, rates, color=["#16a34a", "#2563eb", "#64748b"])
    ax.set_ylim(0, 105)
    ax.set_title(f"Benchmark Proof Success Rate by Difficulty ({summary['lean_mode']})")
    ax.set_ylabel("Success Rate (%)")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "evaluation_outcomes.png", dpi=150)
    plt.close(fig)


UNSEEN_EVAL_SUITE: list[tuple[str, str, bool]] = [
    ("Prove that the sum of two multiples of 17 is a multiple of 17.", "natural_language", True),
    ("Prove that if an integer is divisible by 35, then it is divisible by 7.", "natural_language", True),
    ("Prove that the sum of three even integers is even.", "natural_language", True),
    ("Prove that the product of an odd integer and an even integer is even.", "natural_language", True),
    ("Prove that the sum of two multiples of 19 is divisible by 19.", "natural_language", True),
    ("Prove that for every integer x, x + 15 = 15 + x.", "natural_language", True),
    ("Prove that (x+7)^2 = x^2+14x+49 for integers x.", "natural_language", True),
    ("Prove that (x+3)(x-3) = x^2-9 for integers x.", "natural_language", True),
    ("Prove that if P implies Q and Q implies R, then P implies R.", "natural_language", True),
    ("Prove that if a=b and b=c, then a=c.", "natural_language", True),
    ("Every multiple of 5 is divisible by 3.", "natural_language", False),
    ("The sum of two odd integers is odd.", "natural_language", False),
    ("For all natural numbers n, n+7=n.", "natural_language", False),
]


def run_unseen_evaluation(
    engine: ProofEngine | None = None,
    df: pd.DataFrame | None = None,
    max_attempts: int = 3,
    use_ai: bool = False,
) -> dict[str, Any]:
    """Evaluate genuinely unseen theorems not present in the dataset."""
    if engine is None:
        engine = ProofEngine()
    if df is None:
        df = pd.read_csv(THEOREMS_CSV_PATH).fillna("")
    existing_nl = set(df["natural_language_statement"].str.lower().str.strip())

    records: list[dict[str, Any]] = []
    for stmt, mode, expected_valid in UNSEEN_EVAL_SUITE:
        in_ds = stmt.lower().strip() in existing_nl
        res = engine.prove(stmt, input_mode=mode, max_attempts=max_attempts, use_ai=use_ai, persist=False)
        records.append(
            {
                "statement": stmt,
                "expected_valid": expected_valid,
                "in_dataset": in_ds,
                "formalization_ok": bool(res.get("formal_statement")),
                "formal_statement": res.get("formal_statement", ""),
                "verification_status": res["final_status"],
                "attempts": res["total_attempts"],
                "time_taken": res["execution_time"],
            }
        )

    valid_recs = [r for r in records if r["expected_valid"]]
    false_recs = [r for r in records if not r["expected_valid"]]
    valid_verified = sum(1 for r in valid_recs if r["verification_status"] == "VERIFIED")
    false_rejected = sum(1 for r in false_recs if r["verification_status"] != "VERIFIED")
    form_ok = sum(1 for r in records if r["formalization_ok"])
    pass1 = sum(1 for r in valid_recs if r["verification_status"] == "VERIFIED" and r["attempts"] == 1)
    pass3 = sum(1 for r in valid_recs if r["verification_status"] == "VERIFIED" and r["attempts"] <= 3)

    return {
        "total_tested": len(records),
        "valid_tested": len(valid_recs),
        "false_tested": len(false_recs),
        "nl_formalization_success_rate_pct": round(form_ok / len(records) * 100.0, 2) if records else 0.0,
        "valid_proof_success_rate_pct": round(valid_verified / len(valid_recs) * 100.0, 2) if valid_recs else 0.0,
        "false_rejection_rate_pct": round(false_rejected / len(false_recs) * 100.0, 2) if false_recs else 0.0,
        "pass_at_1_pct": round(pass1 / len(valid_recs) * 100.0, 2) if valid_recs else 0.0,
        "pass_at_3_pct": round(pass3 / len(valid_recs) * 100.0, 2) if valid_recs else 0.0,
        "unsupported_count": sum(1 for r in records if r["verification_status"] in ("UNSUPPORTED", "UNSUPPORTED ENVIRONMENT")),
        "failed_count": sum(1 for r in valid_recs if r["verification_status"] != "VERIFIED"),
        "results": records,
    }
