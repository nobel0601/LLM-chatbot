from __future__ import annotations

import re
from pathlib import Path

import fitz  # pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from rag.numerals import looks_numeric

# Matches article headers: 第62條, 第3之1條, 第 10 條, …
# Headers use Arabic numerals in these PDFs; cross-references inside articles use
# Chinese numerals (第十七條), so this regex won't fracture an article at a reference.
_ARTICLE_RE = re.compile(r'第\s*(\d+(?:之\d+)?)\s*條')


def _extract_text_with_pages(pdf_path: Path) -> tuple[str, list[tuple[int, int]]]:
    """Return the full text plus a (char_offset, page_number) index for each page.

    The index lets us map an article's start offset back to the PDF page it
    appears on, so citations can point the reader at a page to verify.
    """
    doc = fitz.open(str(pdf_path))
    parts: list[str] = []
    offsets: list[tuple[int, int]] = []
    pos = 0
    for page_no, page in enumerate(doc, start=1):
        text = page.get_text("text", sort=True)  # visual reading order
        offsets.append((pos, page_no))
        parts.append(text)
        pos += len(text) + 1  # +1 for the "\n" used to join pages
    doc.close()
    return "\n".join(parts), offsets


def _page_for_offset(offset: int, page_index: list[tuple[int, int]]) -> int:
    page = page_index[0][1] if page_index else 1
    for start, page_no in page_index:
        if start <= offset:
            page = page_no
        else:
            break
    return page


def _table_pairs(text: str) -> list[tuple[str, str]]:
    """Flatten box-drawn tables into explicit (label, value) pairs.

    pymupdf renders the law's weight/dimension tables as │-delimited rows, e.g.
    ``│普通黏土 │一六○○ │礦物溶滓 │一四○○ │``. Handing a 7B model the raw grid
    invites label↔value mix-ups (it once read 鋼筋混凝土 as 二三○○ instead of
    二四○○). We re-emit each row as unambiguous pairs so both the model and the
    verifier get ``鋼筋混凝土：二四○○`` directly.
    """
    pairs: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("│") or line.count("│") < 3:
            continue
        cells = [c.strip() for c in line.strip("│").split("│")]
        for i in range(0, len(cells) - 1, 2):
            name, value = cells[i], cells[i + 1]
            if name and value and looks_numeric(value) and not looks_numeric(name):
                pairs.append((name, value))
    return pairs


def _split_into_articles(
    full_text: str, chapter: str, page_index: list[tuple[int, int]]
) -> list[Document]:
    """Split a chapter's full text on 第X條 boundaries."""
    matches = list(_ARTICLE_RE.finditer(full_text))
    docs = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        article_text = full_text[start:end].strip()
        article_num = match.group(1)
        if len(article_text) <= 20:
            continue

        pairs = _table_pairs(article_text)
        if pairs:
            summary = "；".join(f"{name}：{value}" for name, value in pairs)
            article_text = f"{article_text}\n\n【表格資料整理】{summary}"

        docs.append(Document(
            page_content=article_text,
            metadata={
                "chapter": chapter,
                "article_num": article_num,
                "articles_str": article_num,
                "page": _page_for_offset(start, page_index),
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
        full_text, page_index = _extract_text_with_pages(pdf_path)
        articles = _split_into_articles(full_text, chapter, page_index)
        if not articles:
            print(f"    ! 0 articles found — no Arabic-numeral 第X條 headers; "
                  f"this PDF will NOT be indexed. Skipping.")
            continue
        print(f"    → {len(articles)} articles found")
        all_docs.extend(articles)

    all_docs = _split_long_articles(all_docs)
    return all_docs
