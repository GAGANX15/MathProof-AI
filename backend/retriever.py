"""Semantic theorem & knowledge-base retriever using SentenceTransformers or TF-IDF cosine similarity."""

import json
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import KNOWLEDGE_BASE_PATH, MODELS_DIR, RETRIEVER_INDEX_PATH, THEOREMS_CSV_PATH

try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False

try:
    import faiss
    HAS_FAISS = True
except ImportError:
    HAS_FAISS = False


def load_corpus_documents(
    kb_path: Path = KNOWLEDGE_BASE_PATH,
    theorems_path: Path = THEOREMS_CSV_PATH,
    exclude_split: str = "test",
) -> list[dict[str, Any]]:
    """Load knowledge base entries and non-test MiniF2F theorems into a retrieval corpus.

    Benchmark test problems (`original_split == 'test'`) are excluded from the retrieval index
    to prevent data leakage.
    """
    docs: list[dict[str, Any]] = []

    if kb_path.exists():
        kb_entries = json.loads(kb_path.read_text(encoding="utf-8"))
        for entry in kb_entries:
            text = (
                f"{entry.get('name', '')}. {entry.get('mathematical_statement', '')} "
                f"{entry.get('description', '')} {entry.get('lean_representation', '')}"
            )
            docs.append(
                {
                    "doc_id": entry.get("id", entry.get("name")),
                    "title": entry.get("name", ""),
                    "statement": entry.get("mathematical_statement", ""),
                    "lean_representation": entry.get("lean_representation", ""),
                    "domain": entry.get("domain", "Other"),
                    "source": entry.get("source", "Knowledge Base"),
                    "recommended_tactics": entry.get("recommended_tactics", []),
                    "kind": "knowledge_base",
                    "text": text,
                }
            )

    if theorems_path.exists():
        df = pd.read_csv(theorems_path).fillna("")
        split_col = "evaluation_split" if "evaluation_split" in df.columns else "original_split"
        if exclude_split:
            df = df[df[split_col] != exclude_split]
        for _, row in df.iterrows():
            informal = str(row.get("natural_language_statement", row.get("informal_statement", ""))).strip()
            formal = str(row.get("formal_lean_statement", row.get("formal_statement", ""))).strip()
            name = str(row.get("theorem_name", "")).strip()
            display_title = str(row.get("display_title", "")).strip() or name
            text = f"{display_title}. {name.replace('_', ' ')}. {informal} {formal}"
            docs.append(
                {
                    "doc_id": str(row.get("theorem_id", name)),
                    "title": display_title,
                    "theorem_name": name,
                    "statement": informal or formal,
                    "lean_representation": formal,
                    "domain": str(row.get("domain", "Other")),
                    "source": str(row.get("source_name", row.get("source", "Dataset"))),
                    "recommended_tactics": [],
                    "kind": "dataset_theorem",
                    "evaluation_split": str(row.get(split_col, "")),
                    "text": text,
                }
            )
    return docs


def build_and_save_index(prefer_dense: bool = True) -> dict[str, Any]:
    """Build and persist vector index (SentenceTransformers if available, else TF-IDF)."""
    docs = load_corpus_documents()
    texts = [d["text"] for d in docs]

    method = "TF-IDF Cosine Similarity"
    embeddings = None
    vectorizer = None

    if prefer_dense and HAS_SENTENCE_TRANSFORMERS:
        try:
            model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            embeddings = np.array(embeddings, dtype="float32")
            if HAS_FAISS:
                method = "SentenceTransformer (all-MiniLM-L6-v2) + FAISS IndexFlatIP"
            else:
                method = "SentenceTransformer (all-MiniLM-L6-v2) Cosine Similarity"
        except Exception as exc:
            print(f"SentenceTransformer unavailable ({exc}); falling back to TF-IDF.")

    if embeddings is None:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=5000, sublinear_tf=True)
        embeddings = vectorizer.fit_transform(texts)
        method = "TF-IDF Cosine Similarity"

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "method": method,
        "docs": docs,
        "embeddings": embeddings,
        "vectorizer": vectorizer,
    }
    joblib.dump(payload, RETRIEVER_INDEX_PATH)
    return {"method": method, "num_documents": len(docs)}


class TheoremRetriever:
    """Semantic similarity search using FAISS IndexFlatIP + all-MiniLM-L6-v2 (or TF-IDF fallback)."""

    def __init__(self, index_path: Path = RETRIEVER_INDEX_PATH):
        self.index_path = index_path
        self.method: str = "Not Built"
        self.docs: list[dict[str, Any]] = []
        self.embeddings: Any = None
        self.vectorizer: TfidfVectorizer | None = None
        self._dense_model: Any = None
        self._faiss_index: Any = None
        self._load()

    def _load(self) -> None:
        if not self.index_path.exists():
            build_and_save_index(prefer_dense=False)
        data = joblib.load(self.index_path)
        self.method = data.get("method", "TF-IDF Cosine Similarity")
        self.docs = data.get("docs", [])
        self.embeddings = data.get("embeddings")
        self.vectorizer = data.get("vectorizer")
        if self.vectorizer is None and self.embeddings is not None and HAS_FAISS:
            emb = np.array(self.embeddings, dtype="float32")
            self._faiss_index = faiss.IndexFlatIP(emb.shape[1])
            self._faiss_index.add(emb)

    def retrieve(self, query: str, top_k: int = 5, domain_filter: str | None = None) -> dict[str, Any]:
        """Return top-k relevant knowledge base entries and non-test dataset theorems."""
        if not self.docs or self.embeddings is None:
            return {"method": self.method, "results": []}

        if self.vectorizer is not None:
            q_vec = self.vectorizer.transform([query])
            sims = cosine_similarity(q_vec, self.embeddings).flatten()
            ranked_indices = np.argsort(sims)[::-1][: top_k * 2]
            score_map = {int(i): float(sims[int(i)]) for i in ranked_indices}
        else:
            if self._dense_model is None and HAS_SENTENCE_TRANSFORMERS:
                self._dense_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            if self._dense_model is None:
                return {"method": "Unavailable", "results": []}
            q_vec = self._dense_model.encode([query], normalize_embeddings=True, show_progress_bar=False)
            q_arr = np.array(q_vec, dtype="float32")
            if self._faiss_index is not None:
                scores, indices = self._faiss_index.search(q_arr, min(top_k * 2, len(self.docs)))
                ranked_indices = [int(i) for i in indices[0] if i >= 0]
                score_map = {int(indices[0][k]): float(scores[0][k]) for k in range(len(ranked_indices))}
            else:
                sims = (self.embeddings @ q_arr.T).flatten()
                ranked_indices = np.argsort(sims)[::-1][: top_k * 2]
                score_map = {int(i): float(sims[int(i)]) for i in ranked_indices}

        results = []
        for idx in ranked_indices:
            doc = self.docs[int(idx)]
            score = score_map[int(idx)]
            if domain_filter and doc.get("domain") == domain_filter:
                score = min(1.0, score + 0.05)
            results.append(
                {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "statement": doc["statement"],
                    "lean_representation": doc["lean_representation"],
                    "domain": doc["domain"],
                    "source": doc["source"],
                    "kind": doc["kind"],
                    "recommended_tactics": doc.get("recommended_tactics", []),
                    "similarity_score": round(score, 4),
                }
            )

        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return {
            "method": self.method,
            "note": "Similarity scores indicate relevance, not mathematical correctness.",
            "results": results[:top_k],
        }
