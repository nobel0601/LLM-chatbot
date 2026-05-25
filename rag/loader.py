import re
from pathlib import Path

import fitz  # pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config

# Matches article headers: 第62條, 第3之1條, 第 10 條, …
_ARTICLE_RE = re.compile(r'第\s*(\d+(?:之\d+)?)\s*條')


def _extract_full_text(pdf_path: Path) -> str:
    """Use pymupdf to extract text from a PDF, joining pages with newlines."""
    doc = fitz.open(str(pdf_path))
    pages = [page.get_text("text", sort=True) for page in doc]
    doc.close()
    return "\n".join(pages)


def _split_into_articles(full_text: str, chapter: str) -> list[Document]:
    """Split a chapter's full text on 第X條 boundaries."""
    matches = list(_ARTICLE_RE.finditer(full_text))
    docs = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        article_text = full_text[start:end].strip()
        article_num = match.group(1)
        if len(article_text) > 20:
            docs.append(Document(
                page_content=article_text,
                metadata={
                    "chapter": chapter,
                    "article_num": article_num,
                    "articles_str": article_num,
                },
            ))
    return docs


def _split_long_articles(docs: list[Document]) -> list[Document]:
    """Split any article that exceeds ARTICLE_MAX_CHARS to keep chunks embeddable."""
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", "。", "；", "，", ""],
        chunk_size=config.ARTICLE_MAX_CHARS,
        chunk_overlap=150,
        keep_separator=True,
    )
    result = []
    for doc in docs:
        if len(doc.page_content) <= config.ARTICLE_MAX_CHARS:
            result.append(doc)
        else:
            sub_chunks = splitter.split_documents([doc])
            for chunk in sub_chunks:
                chunk.metadata.update(doc.metadata)
            result.extend(sub_chunks)
    return result


def load_and_chunk_pdfs(pdf_dir: str | Path) -> list[Document]:
    """Load all PDFs with pymupdf, chunk at article boundaries, return Document list."""
    pdf_dir = Path(pdf_dir)
    all_docs: list[Document] = []

    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        print(f"  Loading: {pdf_path.name}")
        chapter = pdf_path.stem
        full_text = _extract_full_text(pdf_path)
        articles = _split_into_articles(full_text, chapter)
        print(f"    → {len(articles)} articles found")
        all_docs.extend(articles)

    all_docs = _split_long_articles(all_docs)
    return all_docs
