from __future__ import annotations

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

import config


class _BGEEmbeddings(HuggingFaceEmbeddings):
    """bge-zh expects a retrieval instruction prepended to *queries* only.

    BAAI trains bge-*-zh so that queries carry the instruction below while
    passages are embedded raw. Skipping it measurably hurts ranking. Documents
    were indexed without the prefix (correct), so this only affects embed_query
    and does NOT require rebuilding the database.
    """

    query_instruction: str = "為這個句子生成表示以用於檢索相關文章："

    def embed_query(self, text: str) -> list[float]:
        return super().embed_query(self.query_instruction + text)


def get_embeddings() -> HuggingFaceEmbeddings:
    return _BGEEmbeddings(
        model_name=config.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},  # required for cosine similarity
    )


def get_vector_store(embeddings: HuggingFaceEmbeddings | None = None) -> Chroma:
    if embeddings is None:
        embeddings = get_embeddings()
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(config.CHROMA_DB_DIR),
        collection_metadata={"hnsw:space": "cosine"},  # cosine distance for normalized embeddings
    )
