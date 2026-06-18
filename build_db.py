"""Run this script once to build (or rebuild) the Chroma vector database.

Usage:
    python build_db.py

Re-run any time you add new PDFs to data_source/.
"""

import shutil
import sys

import config
from rag.loader import load_and_chunk_pdfs
from rag.vectorstore import get_embeddings, get_vector_store

# Windows terminals default to a non-UTF-8 code page (cp950/cp1252), which makes
# printing the Traditional-Chinese progress lines below raise UnicodeEncodeError.
# Force UTF-8 so this runs the same on Windows as on macOS/Linux.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def rebuild_database() -> None:
    print("=== Building Taiwan Building Code Vector Database ===\n")

    print("[1/4] Loading and chunking PDFs (article-level)...")
    chunks = load_and_chunk_pdfs(config.DATA_SOURCE_DIR)
    print(f"      {len(chunks)} chunks from {len(list(config.DATA_SOURCE_DIR.glob('*.pdf')))} PDFs\n")

    print(f"[2/4] Loading embedding model '{config.EMBEDDING_MODEL}' (first run downloads model)...")
    embeddings = get_embeddings()
    print("      Embedding model ready\n")

    print("[3/4] Clearing existing database directory...")
    # Remove the whole dir, not just the collection: delete_collection() leaves
    # orphaned HNSW segment folders behind on every rebuild.
    if config.CHROMA_DB_DIR.exists():
        shutil.rmtree(config.CHROMA_DB_DIR)
        print("      Cleared\n")
    else:
        print("      (nothing to clear)\n")

    print("[4/4] Building Chroma database...")
    vector_store = get_vector_store(embeddings)
    vector_store.add_documents(chunks)

    print(f"\nDone: {len(chunks)} chunks stored at {config.CHROMA_DB_DIR}")
    print("Run: streamlit run app.py")


if __name__ == "__main__":
    rebuild_database()
