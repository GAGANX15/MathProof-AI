"""One-command startup script for MathProof AI."""

import sys
import webbrowser
from pathlib import Path

import uvicorn

from backend.database import init_db
from backend.lean_verifier import get_lean_environment_status
from config import (
    APP_HOST,
    APP_PORT,
    CLASSIFIER_PATH,
    RETRIEVER_INDEX_PATH,
    THEOREMS_CSV_PATH,
)


def preflight_check() -> None:
    print("=== MathProof AI — Startup Preflight ===")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Dataset CSV present: {THEOREMS_CSV_PATH.exists()}")
    print(f"Classifier model present: {CLASSIFIER_PATH.exists()}")
    print(f"Retrieval index present: {RETRIEVER_INDEX_PATH.exists()}")
    lean_env = get_lean_environment_status()
    print(f"Lean Verifier: {lean_env['mode']} ({lean_env['version'] or 'Not found'})")
    init_db()
    print("SQLite database initialized.")


def main() -> None:
    preflight_check()
    url = f"http://{APP_HOST}:{APP_PORT}"
    print(f"\nStarting MathProof AI at {url}")
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, reload=False)


if __name__ == "__main__":
    main()
