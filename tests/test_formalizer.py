"""Tests for dataset loading, domain classification, formalization, and regression fixes."""

import pandas as pd

from backend.classifier import DomainClassifier
from backend.formalizer import formalize_statement
from backend.nlp_processor import process_statement
from config import THEOREMS_CSV_PATH


def test_dataset_exists_and_clean():
    assert THEOREMS_CSV_PATH.exists(), "Processed theorems.csv must exist"
    df = pd.read_csv(THEOREMS_CSV_PATH)
    assert len(df) >= 300, "Unified dataset should include NNG4, MIL, and MiniF2F"
    assert set(df["difficulty"].unique()) == {"Basic", "Intermediate", "Advanced"}
    assert df["theorem_name"].isna().sum() == 0
    assert df["formal_lean_statement"].isna().sum() == 0


def test_domain_classifier_predicts():
    clf = DomainClassifier()
    assert clf.predict("Prove that if P and Q are true, then Q and P are true.")["domain"] == "Logic"
    assert clf.predict("Prove that the sum of two even integers is even.")["domain"] == "Number Theory"


def test_nlp_empty_input():
    res = process_statement("   ")
    assert res["is_valid"] is False
    assert res["status"] == "NEEDS CLARIFICATION"


def test_regression_real_number_not_substituted_with_int():
    res = formalize_statement(
        "Prove that the square of a non-negative real number is non-negative.",
        use_ai=False,
    )
    assert res["status"] == "UNSUPPORTED ENVIRONMENT"
    assert "Int" not in res["formal_statement"]
    assert "Real" in res["formal_statement"]


def test_regression_odd_plus_odd_formalization():
    res = formalize_statement("Prove that the sum of two odd integers is even.", use_ai=False)
    assert res["status"] == "OK"
    assert "2 * k + 1" in res["formal_statement"]
    assert "2 * m + 1" in res["formal_statement"]


def test_nl_generalization_and_unsupported():
    p1 = formalize_statement("Show that even integers are closed under addition.", use_ai=False)
    p2 = formalize_statement("Prove that adding two even numbers is even.", use_ai=False)
    assert p1["status"] == "OK" and p2["status"] == "OK"
    assert p1["formal_statement"] == p2["formal_statement"]

    unsup = formalize_statement("Prove Fermat's Last Theorem for all n > 2.", use_ai=False)
    assert unsup["status"] == "UNSUPPORTED"
