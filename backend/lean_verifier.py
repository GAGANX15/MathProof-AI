"""Secure Lean 4 formal proof verifier with subprocess isolation and soundness checks."""

import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from config import LEAN_PROJECT_DIR, LEAN_TIMEOUT_SECONDS, find_lean_executable

FORBIDDEN_TACTIC_PATTERNS = [
    (r"\bsorry\b", "Proof contains forbidden `sorry`."),
    (r"\badmit\b", "Proof contains forbidden `admit`."),
    (r"\bsorryAx\b", "Proof references forbidden `sorryAx`."),
    (r"\baxiom\b", "Proof contains forbidden `axiom` declaration."),
    (r"\bunsafe\b", "Proof contains forbidden `unsafe` declaration."),
    (r"\bIO\b", "Proof contains forbidden `IO` reference."),
    (r"^\s*import\b", "Candidate proof cannot contain `import` statements."),
    (r"#eval\b|#check\b|#print\b", "Candidate proof cannot contain compiler commands."),
    (r"^\s*(theorem|lemma|def|opaque|partial)\b", "Candidate proof cannot declare additional theorems or definitions."),
    (r"\bset_option\b|\bmacro\b|\bsyntax\b|\belab\b", "Candidate proof contains disallowed metaprogramming commands."),
]

FORBIDDEN_PROP_PATTERNS = [
    (r"\bsorry\b", "Proposition cannot contain `sorry`."),
    (r"\badmit\b", "Proposition cannot contain `admit`."),
    (r"\baxiom\b", "Proposition cannot contain `axiom`."),
    (r"^\s*import\b", "Proposition cannot contain `import`."),
    (r"#eval\b|#check\b", "Proposition cannot contain compiler commands."),
]


def get_lean_environment_status() -> dict[str, Any]:
    """Check whether Lean 4 and/or Mathlib are installed and ready."""
    lean_bin = find_lean_executable("lean")
    lake_bin = find_lean_executable("lake")
    mathlib_ready = (LEAN_PROJECT_DIR / ".lake" / "packages" / "mathlib").exists()

    version = ""
    if lean_bin:
        try:
            res = subprocess.run(
                [lean_bin, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                shell=False,
            )
            if res.returncode == 0:
                version = res.stdout.strip().splitlines()[0]
        except Exception:
            version = ""

    return {
        "lean_available": bool(lean_bin),
        "lean_path": lean_bin,
        "lake_available": bool(lake_bin),
        "mathlib_available": mathlib_ready,
        "mode": "Lean 4 + Mathlib" if mathlib_ready else ("Lean 4 Core" if lean_bin else "Unavailable"),
        "version": version,
    }


def validate_candidate_tactics(tactics: str) -> tuple[bool, str]:
    """Reject candidate tactics that attempt to bypass soundness or inject declarations."""
    cleaned = (tactics or "").strip()
    if not cleaned:
        return False, "Candidate proof tactics are empty."
    for pattern, message in FORBIDDEN_TACTIC_PATTERNS:
        if re.search(pattern, cleaned, flags=re.MULTILINE):
            return False, message
    return True, ""


def validate_proposition(prop: str) -> tuple[bool, str]:
    """Ensure the frozen proposition does not inject unauthorized Lean commands."""
    cleaned = (prop or "").strip()
    if not cleaned:
        return False, "Formal proposition is empty."
    for pattern, message in FORBIDDEN_PROP_PATTERNS:
        if re.search(pattern, cleaned, flags=re.MULTILINE):
            return False, message
    return True, ""


PERMITTED_LEAN_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def build_lean_file_content(proposition: str, tactics: str, use_mathlib: bool = False, include_axiom_check: bool = True) -> str:
    """Build a controlled Lean 4 verification file with a fixed proposition and axiom audit."""
    indented_tactics = "\n".join(
        f"  {line}" if line.strip() else "" for line in tactics.strip().splitlines()
    )
    header = "import Mathlib\n\n" if use_mathlib else ""
    axiom_cmd = "\n#print axioms target_theorem\n" if include_axiom_check else ""
    return (
        f"{header}"
        f"theorem target_theorem : {proposition.strip()} := by\n"
        f"{indented_tactics}\n"
        f"{axiom_cmd}"
    )


def _check_axioms_clean(stdout: str, stderr: str) -> tuple[bool, str]:
    """Ensure `#print axioms target_theorem` only uses standard Lean kernel axioms."""
    combined = f"{stdout}\n{stderr}"
    if "sorryax" in combined.lower() or "sorry" in combined.lower():
        return False, "Rejected: Lean reported use of `sorry` or `sorryAx`."
    m = re.search(r"'target_theorem' depends on axioms:\s*\[([^\]]*)\]", combined)
    if m:
        used = {ax.strip() for ax in m.group(1).split(",") if ax.strip()}
        disallowed = used - PERMITTED_LEAN_AXIOMS
        if disallowed:
            return False, f"Rejected: Proof depends on unauthorized axioms: {sorted(disallowed)}"
        return True, ""
    if "'target_theorem' does not depend on any axioms" in combined:
        return True, ""
    return False, "Rejected: Could not confirm target_theorem axiom dependencies."


def verify_lean_proof(
    proposition: str,
    candidate_tactics: str,
    timeout_seconds: int = LEAN_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Verify a candidate Lean 4 proof against a frozen proposition."""
    t0 = time.perf_counter()

    prop_ok, prop_err = validate_proposition(proposition)
    if not prop_ok:
        return {
            "status": "NOT VERIFIED",
            "exit_code": -1,
            "stdout": "",
            "stderr": prop_err,
            "error_message": prop_err,
            "execution_time": round(time.perf_counter() - t0, 3),
            "lean_code": "",
        }

    tactics_ok, tactics_err = validate_candidate_tactics(candidate_tactics)
    if not tactics_ok:
        return {
            "status": "NOT VERIFIED",
            "exit_code": -1,
            "stdout": "",
            "stderr": tactics_err,
            "error_message": tactics_err,
            "execution_time": round(time.perf_counter() - t0, 3),
            "lean_code": build_lean_file_content(proposition, candidate_tactics, use_mathlib=False),
        }

    env_status = get_lean_environment_status()
    if not env_status["lean_available"]:
        return {
            "status": "VERIFIER UNAVAILABLE",
            "exit_code": -1,
            "stdout": "",
            "stderr": "Lean 4 executable not found on PATH or in ~/.elan/bin.",
            "error_message": "Lean 4 verifier is not installed or unavailable.",
            "execution_time": round(time.perf_counter() - t0, 3),
            "lean_code": build_lean_file_content(proposition, candidate_tactics, use_mathlib=False),
        }

    use_mathlib = env_status["mathlib_available"] and bool(env_status["lake_available"])
    lean_code = build_lean_file_content(proposition, candidate_tactics, use_mathlib=use_mathlib)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / "VerifyProof.lean"
        tmp_path.write_text(lean_code, encoding="utf-8")

        if use_mathlib:
            cmd = [env_status["lake_path"] if "lake_path" in env_status else find_lean_executable("lake"), "env", "lean", str(tmp_path)]
            cwd = str(LEAN_PROJECT_DIR)
        else:
            cmd = [env_status["lean_path"], str(tmp_path)]
            cwd = tmpdir

        try:
            proc = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                shell=False,
            )
            elapsed = round(time.perf_counter() - t0, 3)
            combined_out = f"{proc.stdout}\n{proc.stderr}".strip()

            # Soundness check: reject if Lean warns about sorry or axioms
            if "sorry" in combined_out.lower() or "sorryax" in combined_out.lower():
                return {
                    "status": "NOT VERIFIED",
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                    "error_message": "Rejected: Lean reported use of `sorry`.",
                    "execution_time": elapsed,
                    "lean_code": lean_code,
                }

            if proc.returncode == 0:
                # Verify exact proposition is present in checked Lean file & check axioms
                if f"theorem target_theorem : {proposition.strip()} := by" not in lean_code:
                    return {
                        "status": "NOT VERIFIED",
                        "exit_code": -1,
                        "stdout": proc.stdout,
                        "stderr": "Proposition mismatch detected.",
                        "error_message": "Rejected: Checked proposition did not match frozen proposition.",
                        "execution_time": elapsed,
                        "lean_code": lean_code,
                    }
                ax_ok, ax_err = _check_axioms_clean(proc.stdout, proc.stderr)
                if not ax_ok:
                    return {
                        "status": "NOT VERIFIED",
                        "exit_code": proc.returncode,
                        "stdout": proc.stdout,
                        "stderr": proc.stderr,
                        "error_message": ax_err,
                        "execution_time": elapsed,
                        "lean_code": lean_code,
                    }
                return {
                    "status": "VERIFIED",
                    "exit_code": 0,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                    "error_message": "",
                    "execution_time": elapsed,
                    "lean_code": lean_code,
                }

            err_msg = combined_out or f"Lean exited with code {proc.returncode}"
            return {
                "status": "NOT VERIFIED",
                "exit_code": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "error_message": err_msg[:1500],
                "execution_time": elapsed,
                "lean_code": lean_code,
            }
        except subprocess.TimeoutExpired:
            elapsed = round(time.perf_counter() - t0, 3)
            return {
                "status": "TIMEOUT",
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Lean verification timed out after {timeout_seconds}s.",
                "error_message": f"Lean verification timed out after {timeout_seconds}s.",
                "execution_time": elapsed,
                "lean_code": lean_code,
            }
