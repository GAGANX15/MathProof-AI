"""Tests for semantic theorem and knowledge-base retrieval."""

from backend.retriever import TheoremRetriever


def test_retriever_returns_real_records():
    retriever = TheoremRetriever()
    res = retriever.retrieve("sum of two even integers is even", top_k=5)
    assert len(res["results"]) == 5
    for item in res["results"]:
        assert "title" in item
        assert "similarity_score" in item
        assert "source" in item


def test_retriever_excludes_test_split():
    retriever = TheoremRetriever()
    for doc in retriever.docs:
        # None of the indexed docs should come from the held-out test split
        assert doc.get("evaluation_split") != "test"
