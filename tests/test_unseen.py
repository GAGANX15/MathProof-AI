"""Tests for genuinely unseen mathematical theorems absent from the dataset."""

import pandas as pd
import pytest

from backend.proof_engine import ProofEngine
from config import THEOREMS_CSV_PATH

UNSEEN_VALID = [
    "Prove that the sum of two multiples of 17 is a multiple of 17.",
    "Prove that if an integer is divisible by 35, then it is divisible by 7.",
    "Prove that the sum of three even integers is even.",
    "Prove that the product of an odd integer and an even integer is even.",
    "Prove that the sum of two multiples of 19 is divisible by 19.",
    "Prove that for every integer x, x + 15 = 15 + x.",
    "Prove that (x+7)^2 = x^2+14x+49 for integers x.",
    "Prove that (x+3)(x-3) = x^2-9 for integers x.",
    "Prove that if P implies Q and Q implies R, then P implies R.",
    "Prove that if a=b and b=c, then a=c.",
]

UNSEEN_FALSE = [
    "Every multiple of 5 is divisible by 3.",
    "The sum of two odd integers is odd.",
    "For all natural numbers n, n+7=n.",
]


@pytest.mark.parametrize("stmt", UNSEEN_VALID)
def test_unseen_valid_theorems_verified(stmt: str):
    df = pd.read_csv(THEOREMS_CSV_PATH).fillna("")
    assert stmt.lower().strip() not in set(df["natural_language_statement"].str.lower().str.strip())
    res = ProofEngine().prove(stmt, use_ai=False, persist=False)
    assert res["final_status"] == "VERIFIED", f"Failed unseen theorem: {stmt} -> {res}"


@pytest.mark.parametrize("stmt", UNSEEN_FALSE)
def test_unseen_false_statements_rejected(stmt: str):
    res = ProofEngine().prove(stmt, use_ai=False, persist=False)
    assert res["final_status"] != "VERIFIED"
