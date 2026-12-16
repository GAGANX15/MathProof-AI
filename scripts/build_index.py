"""Build and save the semantic retrieval index."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.retriever import build_and_save_index


def main() -> None:
    prefer_dense = "--tfidf-only" not in sys.argv
    info = build_and_save_index(prefer_dense=prefer_dense)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
