"""End-to-end proof generation, verification, and human-readable explanation pipeline."""

import time
from typing import Any

from backend.ai_generator import gemini_generate_proof, is_gemini_configured
from backend.classifier import DomainClassifier
from backend.database import save_theorem_run
from backend.explainer import generate_human_explanation
from backend.formalizer import formalize_statement
from backend.lean_verifier import get_lean_environment_status, verify_lean_proof
from backend.nlp_processor import process_statement
from backend.proof_search import generate_offline_candidates
from backend.retriever import TheoremRetriever
from config import MAX_PROOF_ATTEMPTS


class ProofEngine:
    """Coordinates NLP, ML classification, formalization, retrieval, Lean 4 verification, and explanation."""

    def __init__(self) -> None:
        self.classifier = DomainClassifier()
        self.retriever = TheoremRetriever()

    def prove(
        self,
        statement: str,
        input_mode: str = "auto",
        domain_override: str = "Auto",
        difficulty: str = "Basic",
        max_attempts: int = MAX_PROOF_ATTEMPTS,
        use_ai: bool = True,
        persist: bool = True,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        max_attempts = min(max(int(max_attempts), 1), 5)
        lean_env = get_lean_environment_status()
        ai_active = bool(use_ai and is_gemini_configured())
        mode_label = "Gemini AI + RAG" if ai_active else "Offline AI-assisted Proof Search"

        # 1. NLP Statement Processing
        nlp_info = process_statement(statement, input_mode=input_mode)
        if not nlp_info["is_valid"]:
            expl = generate_human_explanation(
                statement, "", "Unknown", difficulty, nlp_info["status"], "", nlp_info
            )
            return {
                "original_statement": statement,
                "nlp": nlp_info,
                "domain": "Unknown",
                "domain_confidence": 0.0,
                "domain_method": "Validation",
                "difficulty": difficulty,
                "formal_statement": "",
                "formalization_method": "Validation",
                "formalization_note": nlp_info["reason"],
                "retrieval": {"method": self.retriever.method, "results": []},
                "strategy": "",
                "final_status": nlp_info["status"],
                "verified_lean_code": "",
                "structured_explanation": expl,
                "explanation": expl["steps"],
                "attempts": [],
                "total_attempts": 0,
                "execution_time": round(time.perf_counter() - t0, 3),
                "mode": mode_label,
                "lean_mode": lean_env["mode"],
                "lean_version": lean_env["version"],
            }

        # 2. Domain Classification
        if domain_override and domain_override != "Auto":
            domain = domain_override
            domain_conf = 1.0
            domain_method = "User Selected"
        else:
            pred = self.classifier.predict(statement)
            domain = pred["domain"]
            domain_conf = pred["confidence"]
            domain_method = pred["method"]

        # 3. Formalization (preserving types & freezing proposition)
        form_res = formalize_statement(statement, input_mode=input_mode, use_ai=ai_active)
        if form_res["status"] != "OK":
            total_time = round(time.perf_counter() - t0, 3)
            expl = generate_human_explanation(
                statement,
                form_res.get("formal_statement", ""),
                domain,
                difficulty,
                form_res["status"],
                form_res["method"],
                nlp_info,
            )
            if persist:
                save_theorem_run(
                    original_statement=statement,
                    formal_statement=form_res.get("formal_statement", ""),
                    domain=domain,
                    difficulty=difficulty,
                    final_status=form_res["status"],
                    total_attempts=0,
                    execution_time=total_time,
                    mode=mode_label,
                    attempts=[],
                    structured_explanation=expl,
                )
            return {
                "original_statement": statement,
                "nlp": nlp_info,
                "domain": domain,
                "domain_confidence": domain_conf,
                "domain_method": domain_method,
                "difficulty": difficulty,
                "formal_statement": form_res.get("formal_statement", ""),
                "formalization_method": form_res["method"],
                "formalization_note": form_res["note"],
                "retrieval": {"method": self.retriever.method, "results": []},
                "strategy": form_res["method"],
                "final_status": form_res["status"],
                "verified_lean_code": "",
                "structured_explanation": expl,
                "explanation": expl["steps"],
                "attempts": [],
                "total_attempts": 0,
                "execution_time": total_time,
                "mode": mode_label,
                "lean_mode": lean_env["mode"],
                "lean_version": lean_env["version"],
            }

        frozen_formal = form_res["formal_statement"]

        # 4. Semantic Retrieval (RAG)
        retrieval = self.retriever.retrieve(f"{statement} {frozen_formal}", top_k=5, domain_filter=domain)
        retrieved_items = retrieval.get("results", [])

        # 5. Iterative Proof Generation & Lean 4 Verification Loop
        attempts: list[dict[str, Any]] = []
        final_status = "NOT VERIFIED"
        verified_code = ""
        final_strategy = ""
        mathlib_ok = lean_env["mathlib_available"]

        offline_candidates = generate_offline_candidates(
            domain=domain,
            formal_statement=frozen_formal,
            retrieved_items=retrieved_items,
            mathlib_available=mathlib_ok,
        )
        offline_idx = 0
        prev_tactics = ""
        prev_error = ""

        for attempt_num in range(1, max_attempts + 1):
            candidate_tactics = ""
            strategy = ""

            if ai_active:
                ai_out = gemini_generate_proof(
                    original_question=statement,
                    frozen_formal_statement=frozen_formal,
                    domain=domain,
                    retrieved_items=retrieved_items,
                    previous_tactics=prev_tactics,
                    lean_error=prev_error,
                    lean_mode=lean_env["mode"],
                )
                if ai_out.get("status") == "OK":
                    candidate_tactics = ai_out["candidate_tactics"]
                    strategy = ai_out["strategy"]

            if not candidate_tactics:
                if offline_idx < len(offline_candidates):
                    cand = offline_candidates[offline_idx]
                    offline_idx += 1
                else:
                    cand = {"tactics": "simp", "strategy": "Core simplification (simp)"}
                candidate_tactics = cand["tactics"]
                strategy = cand["strategy"]

            ver = verify_lean_proof(frozen_formal, candidate_tactics)
            attempt_record = {
                "attempt_number": attempt_num,
                "strategy": strategy,
                "candidate_tactics": candidate_tactics,
                "lean_code": ver["lean_code"],
                "status": ver["status"],
                "error_message": ver["error_message"],
                "execution_time": ver["execution_time"],
            }
            attempts.append(attempt_record)
            final_strategy = strategy

            if ver["status"] == "VERIFIED":
                final_status = "VERIFIED"
                verified_code = ver["lean_code"]
                break

            if ver["status"] == "VERIFIER UNAVAILABLE":
                final_status = "VERIFIER UNAVAILABLE"
                break

            final_status = "TIMEOUT" if ver["status"] == "TIMEOUT" else "NOT VERIFIED"
            prev_tactics = candidate_tactics
            prev_error = ver["error_message"]

        total_time = round(time.perf_counter() - t0, 3)
        expl = generate_human_explanation(
            statement, frozen_formal, domain, difficulty, final_status, final_strategy, nlp_info
        )

        theorem_id = None
        if persist:
            theorem_id = save_theorem_run(
                original_statement=statement,
                formal_statement=frozen_formal,
                domain=domain,
                difficulty=difficulty,
                final_status=final_status,
                total_attempts=len(attempts),
                execution_time=total_time,
                mode=mode_label,
                attempts=attempts,
                structured_explanation=expl,
            )

        return {
            "id": theorem_id,
            "original_statement": statement,
            "nlp": nlp_info,
            "domain": domain,
            "domain_confidence": domain_conf,
            "domain_method": domain_method,
            "difficulty": difficulty,
            "formal_statement": frozen_formal,
            "formalization_method": form_res["method"],
            "formalization_note": form_res["note"],
            "retrieval": retrieval,
            "strategy": final_strategy,
            "final_status": final_status,
            "verified_lean_code": verified_code or (attempts[-1]["lean_code"] if attempts else ""),
            "structured_explanation": expl,
            "explanation": expl["steps"],
            "attempts": attempts,
            "total_attempts": len(attempts),
            "execution_time": total_time,
            "mode": mode_label,
            "lean_mode": lean_env["mode"],
            "lean_version": lean_env["version"],
        }
