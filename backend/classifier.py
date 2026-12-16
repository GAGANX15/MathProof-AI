"""Lightweight ML domain classifier using TF-IDF + Logistic Regression."""

import json
import re
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from config import CLASSIFIER_PATH, MODELS_DIR, RESULTS_DIR, THEOREMS_CSV_PATH


def normalize_math_text(text: str) -> str:
    """Normalize mathematical text for TF-IDF vectorization."""
    text = text or ""
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def build_feature_text(row: pd.Series) -> str:
    """Combine theorem name, informal statement, and formal statement for classification."""
    name = str(row.get("theorem_name", "")).replace("_", " ")
    informal = str(row.get("natural_language_statement", row.get("informal_statement", "")))
    formal = str(row.get("formal_lean_statement", row.get("formal_statement", "")))
    return normalize_math_text(f"{name} {informal} {formal}")


def train_domain_classifier(csv_path: Path = THEOREMS_CSV_PATH) -> dict[str, Any]:
    """Train and evaluate a TF-IDF + Logistic Regression classifier on MiniF2F weak labels."""
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=["domain"]).copy()
    df["text"] = df.apply(build_feature_text, axis=1)

    # Filter out classes with fewer than 2 samples so stratified split succeeds
    counts = df["domain"].value_counts()
    valid_classes = counts[counts >= 2].index
    df_filtered = df[df["domain"].isin(valid_classes)].copy()

    X = df_filtered["text"].tolist()
    y = df_filtered["domain"].tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=3000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")),
        ]
    )
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted", zero_division=0
    )
    labels = sorted(list(set(y)))
    cm = confusion_matrix(y_test, y_pred, labels=labels).tolist()
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

    metrics = {
        "model_type": "TF-IDF + LogisticRegression",
        "label_note": "Evaluated on weak rule-based domain labels (not manually verified ground truth).",
        "total_samples": len(df_filtered),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "classes": labels,
        "accuracy": round(acc, 4),
        "precision_weighted": round(float(precision), 4),
        "recall_weighted": round(float(recall), 4),
        "f1_weighted": round(float(f1), 4),
        "confusion_matrix": cm,
        "classification_report": report,
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metrics": metrics}, CLASSIFIER_PATH)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "classifier_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    return metrics


class DomainClassifier:
    """Wrapper for predicting mathematical domain with ML + transparent keyword fallback."""

    def __init__(self, model_path: Path = CLASSIFIER_PATH):
        self.model_path = model_path
        self.pipeline: Pipeline | None = None
        self.metrics: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if self.model_path.exists():
            data = joblib.load(self.model_path)
            self.pipeline = data.get("pipeline")
            self.metrics = data.get("metrics", {})

    def predict(self, text: str) -> dict[str, Any]:
        """Predict domain and confidence for a mathematical statement."""
        clean = normalize_math_text(text)
        # Check strong rule-based signals first for short natural-language queries
        rule_domain = self._rule_hint(clean)
        if self.pipeline is not None and len(clean) > 0:
            probs = self.pipeline.predict_proba([clean])[0]
            classes = self.pipeline.classes_
            best_idx = int(np.argmax(probs))
            ml_domain = str(classes[best_idx])
            ml_conf = float(probs[best_idx])
            # Use rule hint if ML confidence is low or if query is clearly Logic/Arithmetic
            if rule_domain and (ml_conf < 0.45 or rule_domain in ("Logic", "Arithmetic")):
                return {
                    "domain": rule_domain,
                    "confidence": round(max(ml_conf, 0.75), 3),
                    "method": "Hybrid (Rule Hint + TF-IDF LogisticRegression)",
                }
            return {
                "domain": ml_domain,
                "confidence": round(ml_conf, 3),
                "method": "TF-IDF + LogisticRegression",
            }
        return {
            "domain": rule_domain or "Algebra",
            "confidence": 0.6,
            "method": "Rule-based fallback",
        }

    @staticmethod
    def _rule_hint(text_l: str) -> str | None:
        if any(k in text_l for k in ["prop", "∧", "∨", "↔", "implies", "if p and q", "true", "false", "contradiction"]):
            return "Logic"
        if any(k in text_l for k in ["even", "odd", "prime", "divisible", "divides", "gcd", "modulo", "mod ", "∣"]):
            return "Number Theory"
        if any(k in text_l for k in ["≤", "≥", "<=", ">=", "non-negative", "nonnegative", "positive", "inequality", "square of"]):
            return "Inequalities"
        if any(k in text_l for k in ["natural number", "commutative", "associative", "addition", "nat", "ℕ"]):
            return "Arithmetic"
        if any(k in text_l for k in ["polynomial", "quadratic", "equation", "factor", "expand", "ring", "real"]):
            return "Algebra"
        return None
