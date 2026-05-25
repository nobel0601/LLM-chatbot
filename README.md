# 台灣建築技術規則 RAG 諮詢系統

A fully local RAG chatbot for querying Taiwan's Building Technical Regulations (建築技術規則) in Traditional Chinese, powered by Ollama + ChromaDB + Streamlit.

## Architecture

| Component | Choice | Notes |
|-----------|--------|-------|
| PDF extraction | `pymupdf` with `sort=True` | Reads text in visual order; pypdf garbles Chinese layout |
| Chunking | Article-level (splits on 第X條) | Each chunk = one complete article |
| Embeddings | `BAAI/bge-large-zh-v1.5` (local) | Cosine similarity; cached after first download |
| Vector store | ChromaDB | Persisted to `chroma_db/` |
| LLM | `qwen2.5:7b` via Ollama | Local inference; no API keys needed |
| UI | Streamlit | Multi-turn chat with source citation |

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Pull the LLM
```bash
ollama pull qwen2.5:7b
```

### 3. Build the vector database
```bash
python build_db.py
```
This extracts all articles from the 5 PDFs in `data_source/` and indexes them into ChromaDB. Only needed once (or when PDFs change).

### 4. Run the app
```bash
streamlit run app.py
```

## Source Documents

The `data_source/` folder contains 5 PDFs from Taiwan's Ministry of the Interior:

- 建築技術規則總則編
- 建築技術規則建築設計施工編
- 建築技術規則建築構造編
- 建築技術規則建築設備編
- 建築技術規則建築設計施工部分條文-修正總說明、條文對照表

## Test Suite

```bash
python test_rag.py
```

Runs 23 single-turn tests + 3 multi-turn conversation tests. Target: 26/26 pass.

## Configuration

Edit `config.py` to tune:

| Setting | Default | Effect |
|---------|---------|--------|
| `OLLAMA_MODEL` | `qwen2.5:7b` | Swap for `qwen2.5:14b` for better accuracy |
| `RELEVANCE_THRESHOLD` | `0.30` | Lower = more permissive; raise if off-topic answers appear |
| `TOP_K` | `5` | Number of articles retrieved per query |
| `ARTICLE_MAX_CHARS` | `2000` | Long articles are split at this char limit |
