"""Cross-encoder reranking of retrieved candidates.

bge embeddings produce a narrow similarity band, so the genuinely relevant
article often lands just outside the top-K (e.g. 廚房 排除油煙 = 第43條 ranked #9).
A cross-encoder scores each (query, passage) pair jointly and reorders the pool,
which is far more discriminating than cosine similarity alone.

If the model can't be loaded (not downloaded, offline, disabled in config), this
degrades gracefully to the original cosine order so the app still runs.
"""
from __future__ import annotations

from functools import lru_cache

from langchain_core.documents import Document

import config


@lru_cache(maxsize=1)
def _cross_encoder():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(config.RERANK_MODEL, max_length=512, device="cpu")


def rerank(query: str, scored: list[tuple[Document, float]], top_k: int) -> list[Document]:
    """Reorder (doc, cosine_score) pairs with the cross-encoder; return top_k docs.

    Falls back to the incoming cosine order if reranking is disabled or fails.
    """
    docs = [doc for doc, _ in scored]
    if not config.USE_RERANKER or len(docs) <= 1:
        return docs[:top_k]
    try:
        model = _cross_encoder()
        scores = model.predict([(query, doc.page_content) for doc in docs])
        order = sorted(zip(docs, scores), key=lambda pair: pair[1], reverse=True)
        return [doc for doc, _ in order[:top_k]]
    except Exception as exc:  # model missing / load failure — don't break retrieval
        print(f"[reranker] disabled ({exc}); falling back to cosine order")
        return docs[:top_k]
