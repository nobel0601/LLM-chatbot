"""Run this script once to build (or rebuild) the Chroma vector database.

Usage:
    python build_db.py

Re-run any time you add new PDFs to data_source/.
"""

import config
from rag.loader import load_and_chunk_pdfs
from rag.vectorstore import get_embeddings, get_vector_store


def rebuild_database() -> None:
    print("=== Building Taiwan Building Code Vector Database ===\n")

    print("[1/4] Loading and chunking PDFs (article-level)...")
    chunks = load_and_chunk_pdfs(config.DATA_SOURCE_DIR)
    print(f"      {len(chunks)} chunks from {len(list(config.DATA_SOURCE_DIR.glob('*.pdf')))} PDFs\n")

    print(f"[2/4] Loading embedding model '{config.EMBEDDING_MODEL}' (first run downloads model)...")
    embeddings = get_embeddings()
    print("      Embedding model ready\n")

    print("[3/4] Clearing existing collection...")
    vector_store = get_vector_store(embeddings)
    try:
        vector_store.delete_collection()
        print("      Cleared\n")
    except Exception:
        print("      (nothing to clear)\n")

    print("[4/4] Building Chroma database...")
    vector_store = get_vector_store(embeddings)
    vector_store.add_documents(chunks)

    print(f"\nDone: {len(chunks)} chunks stored at {config.CHROMA_DB_DIR}")
    print("Run: streamlit run app.py")


if __name__ == "__main__":
    rebuild_database()
