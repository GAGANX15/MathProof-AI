"""Central configuration for Mathematical Theorem Prover AI."""

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = BASE_DIR / "models"
LEAN_PROJECT_DIR = BASE_DIR / "lean_project"
RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = RESULTS_DIR / "charts"
FRONTEND_DIR = BASE_DIR / "frontend"

# Files
THEOREMS_CSV_PATH = PROCESSED_DATA_DIR / "theorems.csv"
THEOREMS_JSONL_PATH = PROCESSED_DATA_DIR / "theorems.jsonl"
KNOWLEDGE_BASE_PATH = DATA_DIR / "knowledge_base.json"
DATASET_METADATA_PATH = DATA_DIR / "dataset_metadata.json"
DB_PATH = Path(os.getenv("MATHPROOF_DB_PATH", str(BASE_DIR / "theorem_prover.db")))
EVALUATION_JSON_PATH = RESULTS_DIR / "evaluation.json"
EVALUATION_CSV_PATH = RESULTS_DIR / "evaluation.csv"

# Model artifacts
CLASSIFIER_PATH = MODELS_DIR / "domain_classifier.joblib"
RETRIEVER_INDEX_PATH = MODELS_DIR / "retriever_index.joblib"

# Gemini API settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

# Server and execution settings
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
MAX_PROOF_ATTEMPTS = min(max(int(os.getenv("MAX_PROOF_ATTEMPTS", "3")), 1), 5)
LEAN_TIMEOUT_SECONDS = int(os.getenv("LEAN_TIMEOUT_SECONDS", "30"))
MAX_INPUT_LENGTH = 2000


def find_lean_executable(name: str = "lean") -> str | None:
    """Locate `lean` or `lake` binary on PATH or in ~/.elan/bin."""
    found = shutil.which(name)
    if found:
        return found
    elan_bin = Path.home() / ".elan" / "bin" / name
    if elan_bin.exists():
        return str(elan_bin)
    # Windows support
    elan_exe = Path.home() / ".elan" / "bin" / f"{name}.exe"
    if elan_exe.exists():
        return str(elan_exe)
    return None
