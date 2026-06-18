# 台灣建築技術規則 RAG 諮詢系統

A fully local RAG chatbot for querying Taiwan's Building Technical Regulations (建築技術規則) in Traditional Chinese, powered by Ollama + ChromaDB + Streamlit.

## Architecture

| Component | Choice | Notes |
|-----------|--------|-------|
| PDF extraction | `pymupdf` with `sort=True` | Reads text in visual order; pypdf garbles Chinese layout |
| Table handling | Box-drawn tables flattened to `名稱：值` pairs | Stops the LLM mis-reading adjacent rows (e.g. 鋼筋混凝土) |
| Chunking | Article-level (splits on 第X條) | Each chunk = one complete article; page number kept for citations |
| Embeddings | `BAAI/bge-large-zh-v1.5` (local) | Cosine; queries get the bge retrieval instruction prefix |
| Reranker | `BAAI/bge-reranker-base` (cross-encoder) | Reorders a 20-doc pool; the right article is often outside the cosine top-5 |
| Vector store | ChromaDB | Persisted to `chroma_db/` |
| LLM | `qwen2.5:7b` via Ollama | Local inference; no API keys needed |
| Output normalisation | OpenCC `s2twp` | Converts any leaked Simplified characters back to 繁體中文 |
| Answer verification | Numeral cross-check (`rag/numerals.py`) | Flags any figure in the answer that isn't in the cited source |
| UI | Streamlit | Multi-turn chat; sources show volume, article **and page** |

## Setup

> **Windows users — easiest path:** follow **[INSTALL_WINDOWS.md](INSTALL_WINDOWS.md)**,
> a click-by-click guide for beginners. In short: install Python and Ollama, then
> double-click `1_install_windows.bat` → `2_build_database.bat` → `3_start_app.bat`.
> The manual commands below are for macOS/Linux (or advanced Windows users).
>
> Works on macOS, Linux, and Windows. Requires **Python 3.9+** (3.12 recommended).
> The commands below use a virtual environment (`.venv`); on Windows replace
> `.venv/bin/...` with `.venv\Scripts\...`.

### 1. Create a virtual environment and install dependencies
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

### 2. Install Ollama and pull the LLM
Install Ollama from <https://ollama.com/download> (on macOS: `brew install ollama`),
make sure the Ollama app/service is running, then:
```bash
ollama pull qwen2.5:7b
```

### 3. Build the vector database
```bash
.venv/bin/python build_db.py
```
This extracts every article from the PDFs in `data_source/` (640 chunks) and indexes them into ChromaDB. Only needed once (or when PDFs change). The embedding model (~1.3 GB) downloads automatically on first run; the reranker (~1.1 GB) downloads on first query.

### 4. Run the app
```bash
.venv/bin/streamlit run app.py
```

## Source Documents

The `data_source/` folder contains 5 PDFs from Taiwan's Ministry of the Interior:

- 建築技術規則總則編
- 建築技術規則建築設計施工編
- 建築技術規則建築構造編
- 建築技術規則建築設備編
- 建築技術規則建築設計施工部分條文-修正總說明、條文對照表 — *amendment comparison
  table; uses Chinese-numeral article references, so `build_db.py` finds no
  `第X條` headers and does not index it (logged as "0 articles found").*

## Test Suite

```bash
.venv/bin/python test_rag.py
```

Runs 22 single-turn + 3 multi-turn tests (25 total). Each test asserts three
things, so a green run means the system actually works — not just that a keyword
appeared somewhere:

1. **Retrieval** — the correct article (in the correct volume) is retrieved.
2. **Value** — every expected number appears in the answer *by magnitude*
   (一六○○ and 1600 are treated as equal — see `rag/numerals.py`).
3. **Text** — required keywords appear verbatim.

Article numbers in the suite were verified against the actual PDF text.

## Configuration

Edit `config.py` to tune:

| Setting | Default | Effect |
|---------|---------|--------|
| `OLLAMA_MODEL` | `qwen2.5:7b` | Swap for `qwen2.5:14b` for better accuracy |
| `RELEVANCE_THRESHOLD` | `0.30` | Cosine gate; raise if off-topic answers appear |
| `FETCH_K` | `20` | Candidate pool pulled from Chroma before reranking |
| `TOP_K` | `5` | Articles kept (after reranking) for the LLM context |
| `USE_RERANKER` | `True` | Cross-encoder reranking; falls back to cosine order if off/unavailable |
| `RERANK_MODEL` | `BAAI/bge-reranker-base` | Cross-encoder used to reorder the pool |
| `ARTICLE_MAX_CHARS` | `2000` | Long articles are split at this char limit |
