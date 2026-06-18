import os
from pathlib import Path

os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"  # silence unauthenticated warning

BASE_DIR = Path(__file__).parent
DATA_SOURCE_DIR = BASE_DIR / "data_source"
CHROMA_DB_DIR   = BASE_DIR / "chroma_db"

COLLECTION_NAME = "taiwan_building_code"
EMBEDDING_MODEL = "BAAI/bge-large-zh-v1.5"  # already cached; much better than bge-small

OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL    = "qwen2.5:7b"
LLM_TEMPERATURE = 0
LLM_MAX_TOKENS  = 1024

ARTICLE_MAX_CHARS   = 2000   # articles longer than this get split further
FETCH_K             = 20      # candidate pool pulled from Chroma before reranking
TOP_K               = 5       # articles kept (after reranking) for the LLM context
RELEVANCE_THRESHOLD = 0.30    # cosine similarity gate; tune up if off-topic answers slip through

# Cross-encoder reranker: bge embeddings give a very flat score band, so the
# right article can sit just outside the top-K. The reranker reorders the pool
# by true query-passage relevance. Falls back to cosine order if unavailable.
USE_RERANKER  = True
RERANK_MODEL  = "BAAI/bge-reranker-base"
