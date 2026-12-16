"""Run 3-tier benchmark evaluation from the command line."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.evaluator import run_benchmark_evaluation


def main() -> None:
    summary = run_benchmark_evaluation(
        basic_n=10,
        intermediate_n=8,
        advanced_n=12,
        seed=42,
        max_attempts=3,
        use_ai=False,
    )
    display = {k: v for k, v in summary.items() if k != "results"}
    print(json.dumps(display, indent=2))


if __name__ == "__main__":
    main()
