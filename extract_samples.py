"""Extract sample content from PDFs to formulate test questions."""
import pypdf
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

data_dir = pathlib.Path(r"C:\Users\User\Downloads\LLM_test\taiwan_building_code_rag\data_source")
ARTICLE_RE = re.compile(r"第\s*(\d+(?:之\d+)?)\s*條")

for pdf in sorted(data_dir.glob("*.pdf")):
    reader = pypdf.PdfReader(str(pdf))
    print(f"\n=== {pdf.stem} ({len(reader.pages)} pages) ===")
    count = 0
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        arts = ARTICLE_RE.findall(text)
        if arts and count < 3:
            print(f"\n  -- Page {i+1} | Articles: {arts[:6]}")
            print(f"  {text[:600].strip()}")
            print()
            count += 1
        if count >= 3:
            break
