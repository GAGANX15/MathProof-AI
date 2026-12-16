"""Google Gemini API integration for formalization, proof generation, and error refinement."""

import json
import re
from typing import Any

from config import GEMINI_API_KEY, GEMINI_MODEL

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


def is_gemini_configured() -> bool:
    """Return True if google-genai is installed and GEMINI_API_KEY is non-empty."""
    return bool(HAS_GENAI and GEMINI_API_KEY)


def _extract_json(text: str) -> dict[str, Any] | None:
    """Parse JSON from model output, stripping markdown code fences if present."""
    if not text:
        return None
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def gemini_formalize(natural_language: str) -> dict[str, Any]:
    """Translate a natural-language mathematical statement into a Lean 4 proposition."""
    if not is_gemini_configured():
        return {"status": "UNAVAILABLE", "formal_statement": "", "error": "Gemini API key not configured."}

    prompt = (
        "You are a Lean 4 formalization assistant.\n"
        "Convert the mathematical statement below into a single valid Lean 4 proposition "
        "(without `theorem name :` and without `:= by sorry`). Use Lean 4 core types like Nat, Int, Prop.\n"
        "Respond ONLY with valid JSON: {\"formal_statement\": \"...\", \"status\": \"OK\" or \"UNSUPPORTED\"}.\n\n"
        f"Statement: {natural_language}"
    )
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        parsed = _extract_json(getattr(response, "text", "") or "")
        if not parsed or "formal_statement" not in parsed:
            return {"status": "ERROR", "formal_statement": "", "error": "Malformed JSON from Gemini."}
        return {
            "status": parsed.get("status", "OK"),
            "formal_statement": str(parsed["formal_statement"]).strip(),
            "error": "",
        }
    except Exception as exc:
        return {"status": "ERROR", "formal_statement": "", "error": str(exc)}


def gemini_generate_proof(
    original_question: str,
    frozen_formal_statement: str,
    domain: str,
    retrieved_items: list[dict[str, Any]],
    previous_tactics: str = "",
    lean_error: str = "",
    lean_mode: str = "Lean 4 Core",
) -> dict[str, Any]:
    """Generate or refine Lean 4 proof tactics using RAG context and Lean error feedback."""
    if not is_gemini_configured():
        return {"status": "UNAVAILABLE", "error": "Gemini API key not configured."}

    kb_context = "\n".join(
        f"- {item.get('title')}: {item.get('statement')} (Lean: {item.get('lean_representation')})"
        for item in retrieved_items[:4]
    )
    retry_context = ""
    if previous_tactics or lean_error:
        retry_context = (
            f"\nPrevious failed tactics:\n{previous_tactics}\n"
            f"Lean 4 error message:\n{lean_error}\n"
            "Fix the tactics based on this exact Lean error.\n"
        )

    prompt = (
        f"You are a Lean 4 theorem proving assistant running in {lean_mode} mode.\n"
        "Generate ONLY the tactic body (what goes after `:= by`) for the FIXED Lean 4 proposition below.\n"
        "Do NOT repeat `theorem ... := by`, do NOT use `sorry` or `admit`, and do NOT change the proposition.\n"
        "Respond ONLY with valid JSON with keys:\n"
        '{"domain": "...", "strategy": "...", "formal_statement": "...", '
        '"candidate_tactics": "...", "explanation": ["Step 1", "Step 2"]}\n\n'
        f"Original Question: {original_question}\n"
        f"Fixed Formal Statement: {frozen_formal_statement}\n"
        f"Detected Domain: {domain}\n"
        f"Retrieved Mathematical Knowledge:\n{kb_context}\n"
        f"{retry_context}"
    )
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        parsed = _extract_json(getattr(response, "text", "") or "")
        if not parsed or not parsed.get("candidate_tactics"):
            return {"status": "ERROR", "error": "Malformed JSON or missing candidate_tactics from Gemini."}
        explanation = parsed.get("explanation", [])
        if isinstance(explanation, str):
            explanation = [explanation]
        return {
            "status": "OK",
            "domain": str(parsed.get("domain", domain)),
            "strategy": str(parsed.get("strategy", "AI-Generated Tactic Proof")),
            "candidate_tactics": str(parsed["candidate_tactics"]).strip(),
            "explanation": [str(s) for s in explanation],
            "error": "",
        }
    except Exception as exc:
        return {"status": "ERROR", "error": str(exc)}
