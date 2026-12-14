"""Vietnamese policy search, normalization, and query guardrails."""
from __future__ import annotations

import re
import time
import unicodedata
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion

from .config import _TRAP_PATTERNS


def strip_vi_accents(text: str) -> str:
    nfd = unicodedata.normalize("NFD", (text or "").lower())
    no_marks = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", no_marks.replace("đ", "d"))


def build_dual_vi_text(text: str) -> str:
    preserved = " ".join(re.findall(r"[\w%]+", (text or "").lower()))
    folded = " ".join(re.findall(r"[\w%]+", strip_vi_accents(text)))
    return f"{preserved} {folded}".strip()


def retrieve_hybrid_policies(
    query: str,
    policies: list[dict[str, str]],
    alpha: float = 0.60,
    top_k: int = 3,
) -> dict[str, Any]:
    """Kết hợp tìm kiếm theo ý nghĩa (TF-IDF Cosine) và khớp từ khóa (Okapi BM25)."""
    t0 = time.perf_counter()
    if not policies:
        return {"latency_ms": 0.0, "alpha": alpha, "max_raw_cosine": 0.0, "top_chunks": []}

    corpus_texts = [
        build_dual_vi_text(f"{p['title']} {p['category']} {p['keywords']} {p['content']}")
        for p in policies
    ]
    vectorizer = FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
        ]
    )
    tfidf_matrix = vectorizer.fit_transform(corpus_texts)
    bm25 = BM25Okapi([txt.split() for txt in corpus_texts])

    dual_q = build_dual_vi_text(query)
    q_vec = vectorizer.transform([dual_q])
    raw_cos = cosine_similarity(q_vec, tfidf_matrix).flatten().astype(np.float64)
    raw_bm25 = np.maximum(np.asarray(bm25.get_scores(dual_q.split()), dtype=np.float64), 0.0)

    max_cos = float(np.max(raw_cos)) if raw_cos.size else 0.0
    max_bm25 = float(np.max(raw_bm25)) if raw_bm25.size else 0.0

    norm_cos = raw_cos / max_cos if max_cos > 1e-9 else np.zeros_like(raw_cos)
    norm_bm25 = raw_bm25 / max_bm25 if max_bm25 > 1e-9 else np.zeros_like(raw_bm25)

    w_alpha = max(0.0, min(1.0, float(alpha)))
    hybrid = w_alpha * norm_cos + (1.0 - w_alpha) * norm_bm25

    ranked: list[dict[str, Any]] = []
    for idx, p in enumerate(policies):
        ranked.append(
            {
                **p,
                "raw_cosine": round(float(raw_cos[idx]), 4),
                "cosine_score": round(float(norm_cos[idx]), 3),
                "bm25_score": round(float(norm_bm25[idx]), 3),
                "final_score": round(float(hybrid[idx]), 3),
            }
        )

    ranked.sort(key=lambda r: (r["final_score"], r["raw_cosine"]), reverse=True)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "latency_ms": elapsed_ms,
        "alpha": w_alpha,
        "max_raw_cosine": round(max_cos, 4),
        "top_chunks": ranked[:top_k],
        "all_chunks": ranked,
    }


def is_hallucination_trap_query(query: str) -> bool:
    q_low = (query or "").lower()
    q_folded = strip_vi_accents(query)
    return any(re.search(pat, q_low) or re.search(pat, q_folded) for pat in _TRAP_PATTERNS)
