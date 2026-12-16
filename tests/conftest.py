"""PyTest session configuration ensuring isolated SQLite database for tests."""

import os
import sys
import tempfile
from pathlib import Path

# Ensure repository root is on sys.path regardless of how pytest is invoked
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Set isolated test DB path before any backend/main imports
_TEST_DB_DIR = tempfile.TemporaryDirectory()
os.environ["MATHPROOF_DB_PATH"] = str(Path(_TEST_DB_DIR.name) / "test_theorem_prover.db")
