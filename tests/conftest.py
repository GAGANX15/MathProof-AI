"""PyTest session configuration ensuring isolated SQLite database for tests."""

import os
import tempfile
from pathlib import Path

# Set isolated test DB path before any backend/main imports
_TEST_DB_DIR = tempfile.TemporaryDirectory()
os.environ["MATHPROOF_DB_PATH"] = str(Path(_TEST_DB_DIR.name) / "test_theorem_prover.db")
