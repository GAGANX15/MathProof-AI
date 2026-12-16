"""Train and evaluate the TF-IDF + Logistic Regression domain classifier."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.classifier import train_domain_classifier


def main() -> None:
    metrics = train_domain_classifier()
    summary = {
        "model_type": metrics["model_type"],
        "total_samples": metrics["total_samples"],
        "train_samples": metrics["train_samples"],
        "test_samples": metrics["test_samples"],
        "accuracy": metrics["accuracy"],
        "precision_weighted": metrics["precision_weighted"],
        "recall_weighted": metrics["recall_weighted"],
        "f1_weighted": metrics["f1_weighted"],
        "classes": metrics["classes"],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
