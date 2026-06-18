"""
RAG Test Suite — Taiwan Building Code
Run with: python test_rag.py

Each test asserts three things, so a green run actually means the system works:
  1. RETRIEVAL  — the correct article (in the correct volume) is retrieved.
  2. VALUE      — every expected number appears in the answer *by magnitude*
                  (一六○○ and 1600 count as equal; see rag/numerals.py).
  3. TEXT       — any required keywords appear verbatim.

Article numbers below were verified against the actual PDF text, not guessed.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

# Windows terminals default to a non-UTF-8 code page (cp950/cp1252), which makes
# printing the Traditional-Chinese questions/answers below raise
# UnicodeEncodeError. Force UTF-8 so this runs the same on Windows as on macOS/Linux.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from rag.chatbot import BuildingCodeRAG
from rag.numerals import extract_numbers

# vol: substring identifying the volume | art: expected article_num (None = don't check)
# values: numeric magnitudes that must appear | text: substrings that must appear
TESTS = [
    # ── 建築技術規則建築構造編 ───────────────────────────────────────────
    dict(id="構造-01", vol="構造", art="3", values=[], text=["較大"],
         q="建築物設計時，風力與地震力需要同時計入嗎？"),
    dict(id="構造-02", vol="構造", art="11", values=[1600], text=[],
         q="普通黏土的單位重量（公斤/立方公尺）是多少？"),
    dict(id="構造-03", vol="構造", art="12", values=[60], text=[],
         q="文化瓦的屋面重量是多少公斤每平方公尺？"),
    dict(id="構造-04", vol="構造", art="12", values=[120], text=[],
         q="紅土瓦的屋面重量是多少公斤每平方公尺？"),
    dict(id="構造-05", vol="構造", art="11", values=[2400], text=[],
         q="鋼筋混凝土的單位重量是多少公斤每立方公尺？"),
    dict(id="構造-06", vol="構造", art="25", values=[0.85, 60], text=[],
         q="活載重折減時，折減率是多少？最多可折減百分之幾？"),
    # ── 建築技術規則建築設備編 ───────────────────────────────────────────
    dict(id="設備-01", vol="設備", art="20", values=[20, 3], text=["危險物品倉庫"],
         q="哪些建築物必須裝設避雷設備？"),
    dict(id="設備-02", vol="設備", art="21", values=[60, 45], text=[],
         q="富蘭克林避雷針用於一般建築物時，保護角不得超過幾度？用於危險物品倉庫時呢？"),
    dict(id="設備-03", vol="設備", art="25", values=[10], text=["歐姆"],
         q="避雷系統之總接地電阻應在多少歐姆以下？"),
    dict(id="設備-04", vol="設備", art="46", values=[1.5, 30], text=[],
         q="消防栓距離樓地板面的高度規定為何？"),
    # ── 建築技術規則建築設計施工編 ─────────────────────────────────────
    dict(id="施工-01", vol="施工", art="2", values=[5], text=[],
         q="基地內私設通路長度超過二十公尺時，寬度應為多少公尺？"),
    dict(id="施工-02", vol="施工", art="2", values=[2], text=[],
         q="基地內私設通路長度未滿十公尺，寬度最少要多少公尺？"),
    dict(id="施工-03", vol="施工", art="6", values=[2], text=["斷崖"],
         q="斷崖附近多遠範圍內不得建築？"),
    dict(id="施工-04", vol="施工", art="33", values=[18], text=[],
         q="學校校舍樓梯的踏步級高不得超過多少公分？"),
    dict(id="施工-05", vol="施工", art="33", values=[16], text=[],
         q="小學校舍的樓梯踏步高度規定是多少公分以下？"),
    dict(id="施工-06", vol="施工", art="41", values=[1 / 8], text=[],
         q="住宅居室的採光窗面積不得小於樓地板面積的幾分之幾？"),
    dict(id="施工-07", vol="施工", art="41", values=[1 / 5], text=[],
         q="幼兒園的採光窗面積不得小於樓地板面積的幾分之幾？"),
    dict(id="施工-08", vol="施工", art="43", values=[], text=["排除油煙"],
         q="廚房樓地板面積在一百平方公尺以上時，應設置什麼設備？"),
    # ── 建築技術規則總則編 ──────────────────────────────────────────────
    dict(id="總則-01", vol="總則", art="3", values=[25, 90], text=[],
         q="高層建築物達到幾層或幾公尺以上，需要辦理防火避難綜合檢討評定？"),
    dict(id="總則-02", vol="總則", art="3", values=[30000], text=["B-2", "地下街"],
         q="除高層建築外，哪些建築物需辦理防火避難綜合檢討評定？"),
    # ── Out-of-scope: the system must refuse ───────────────────────────
    dict(id="範圍外-01", vol=None, art=None, values=[], text=[], refuse=True,
         q="勞動基準法規定工人每日最長工作時數是多少？"),
    dict(id="範圍外-02", vol=None, art=None, values=[], text=[], refuse=True,
         q="台灣地震帶分布在哪裡？"),
]

MULTITURN_TESTS = [
    dict(id="多輪-01", q1="建築物樓梯的級高尺寸有哪些規定？", q2="那學校校舍的呢？", values=[18], text=[]),
    dict(id="多輪-02", q1="居室需要多大的採光窗？", q2="那幼兒園和學校教室呢？", values=[1 / 5], text=[]),
    dict(id="多輪-03", q1="避雷針保護角一般建築物是多少度？", q2="那危險物品倉庫呢？", values=[45], text=[]),
]

_REFUSAL_MARKERS = ["無法確認", "超出建築", "無法回答"]


def _values_present(answer: str, expected: list[float], tol: float = 1e-6) -> list[float]:
    found = extract_numbers(answer)
    return [v for v in expected if any(abs(v - a) <= tol * max(1.0, abs(v)) for a in found)]


def _check(answer: str, docs, t: dict) -> tuple[bool, str]:
    if t.get("refuse"):
        ok = any(m in answer for m in _REFUSAL_MARKERS)
        return ok, "refused" if ok else "did NOT refuse"

    retrieved = {d.metadata["article_num"] for d in docs if t["vol"] in d.metadata.get("chapter", "")}
    art_ok = t["art"] is None or t["art"] in retrieved
    hits = _values_present(answer, t["values"])
    val_ok = len(hits) == len(t["values"])
    text_ok = all(s in answer for s in t["text"])

    detail = (f"art[{'✓' if art_ok else '✗'} want 第{t['art']}條, got {sorted(retrieved)}] "
              f"val[{'✓' if val_ok else '✗'} {hits}/{t['values']}] "
              f"text[{'✓' if text_ok else '✗'} {t['text']}]")
    return art_ok and val_ok and text_ok, detail


def run_tests(bot):
    print("=" * 70)
    print("Single-Turn Test Suite")
    print("=" * 70)
    results = []
    for t in TESTS:
        answer, docs = bot.ask(t["q"])
        ok, detail = _check(answer, docs, t)
        results.append((t["id"], ok))
        print(f"\n[{t['id']}] {'✓ PASS' if ok else '✗ FAIL'}  {t['q']}")
        print(f"   {detail}")
        print(f"   A: {answer[:200].replace(chr(10), ' ')}")
    passed = sum(ok for _, ok in results)
    print(f"\nSingle-turn: {passed}/{len(results)} passed")
    return results


def run_multiturn_tests(bot):
    print("\n" + "=" * 70)
    print("Multi-Turn Test Suite")
    print("=" * 70)
    results = []
    for t in MULTITURN_TESTS:
        a1, _ = bot.ask(t["q1"])
        history = [{"role": "user", "content": t["q1"]},
                   {"role": "assistant", "content": a1}]
        a2, docs = bot.ask(t["q2"], history=history)
        hits = _values_present(a2, t["values"])
        text_ok = all(s in a2 for s in t["text"])
        ok = len(hits) == len(t["values"]) and text_ok
        results.append((t["id"], ok))
        print(f"\n[{t['id']}] {'✓ PASS' if ok else '✗ FAIL'}")
        print(f"   Q1: {t['q1']}  /  Q2: {t['q2']}")
        print(f"   val[{hits}/{t['values']}] text{t['text']}")
        print(f"   A2: {a2[:200].replace(chr(10), ' ')}")
    passed = sum(ok for _, ok in results)
    print(f"\nMulti-turn: {passed}/{len(results)} passed")
    return results


if __name__ == "__main__":
    bot = BuildingCodeRAG()
    r1 = run_tests(bot)
    r2 = run_multiturn_tests(bot)
    total = len(r1) + len(r2)
    total_pass = sum(ok for _, ok in r1 + r2)
    print(f"\n{'=' * 70}")
    print(f"TOTAL: {total_pass}/{total} tests passed")
    failed = [tid for tid, ok in r1 + r2 if not ok]
    if failed:
        print("FAILED:", ", ".join(failed))
    sys.exit(0 if total_pass == total else 1)
