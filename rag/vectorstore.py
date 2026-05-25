from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

import config


def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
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
