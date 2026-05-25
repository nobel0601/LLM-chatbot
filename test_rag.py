"""
RAG Test Suite — Taiwan Building Code
Run with: python test_rag.py

All questions are grounded in actual article text from the 5 PDFs.
Each test prints: question, LLM answer, and expected key points to verify.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from rag.chatbot import BuildingCodeRAG

TESTS = [
    # ── 建築技術規則建築構造編 ───────────────────────────────────────────
    {
        "id": "構造-01",
        "question": "建築物設計時，風力與地震力需要同時計入嗎？",
        "source": "建築技術規則建築構造編 第3條",
        "expected_key_points": [
            "風力與地震力不必同時計入",
            "需比較兩者，擇其較大者應用",
        ],
    },
    {
        "id": "構造-02",
        "question": "普通黏土的單位重量（公斤/立方公尺）是多少？",
        "source": "建築技術規則建築構造編 第12條",
        "expected_key_points": [
            "一六○○",  # 1600 kg/m³
        ],
    },
    {
        "id": "構造-03",
        "question": "文化瓦的屋面重量是多少公斤每平方公尺？",
        "source": "建築技術規則建築構造編 第13條",
        "expected_key_points": [
            "六十",  # 60 kg/m²
        ],
    },
    {
        "id": "構造-04",
        "question": "紅土瓦的屋面重量是多少公斤每平方公尺？",
        "source": "建築技術規則建築構造編 第13條",
        "expected_key_points": [
            "一百二十",  # 120 kg/m²
        ],
    },
    # ── 建築技術規則建築設備編 ───────────────────────────────────────────
    {
        "id": "設備-01",
        "question": "哪些建築物必須裝設避雷設備？",
        "source": "建築技術規則建築設備編 第19條",
        "expected_key_points": [
            "高度在二十公尺以上",
            "危險物品倉庫",
            "高度在三公尺以上",
        ],
    },
    {
        "id": "設備-02",
        "question": "富蘭克林避雷針用於一般建築物時，保護角不得超過幾度？用於危險物品倉庫時呢？",
        "source": "建築技術規則建築設備編 第20條",
        "expected_key_points": [
            "六十度",  # 60° for general buildings
            "四十五度",  # 45° for hazardous warehouses
        ],
    },
    {
        "id": "設備-03",
        "question": "配電場所可以設置在地下幾層？有什麼限制條件？",
        "source": "建築技術規則建築設備編 第1-1條、第2條",
        "expected_key_points": [
            "地面以上樓層",
            "地下一層",
            "防水或擋水設施",
        ],
    },
    # ── 建築技術規則建築設計施工編 ─────────────────────────────────────
    {
        "id": "施工-01",
        "question": "基地內私設通路長度超過二十公尺時，寬度應為多少公尺？",
        "source": "建築技術規則建築設計施工編 第2條",
        "expected_key_points": [
            "五公尺",  # 5 meters
        ],
    },
    {
        "id": "施工-02",
        "question": "基地內私設通路長度未滿十公尺，寬度最少要多少公尺？",
        "source": "建築技術規則建築設計施工編 第2條",
        "expected_key_points": [
            "二公尺",  # 2 meters
        ],
    },
    {
        "id": "施工-03",
        "question": "斷崖附近多遠範圍內不得建築？",
        "source": "建築技術規則建築設計施工編 第6條",
        "expected_key_points": [
            "二倍於斷崖高度之水平距離",
            "斷崖上下",
        ],
    },
    # ── 建築技術規則總則編 ──────────────────────────────────────────────
    {
        "id": "總則-01",
        "question": "高層建築物達到幾層或幾公尺以上，需要辦理防火避難綜合檢討評定？",
        "source": "建築技術規則總則編 第3-4條",
        "expected_key_points": [
            "二十五層",
            "九十公尺",
        ],
    },
    # ── Out-of-scope: LLM should say "I don't know" ────────────────────
    {
        "id": "範圍外-01",
        "question": "勞動基準法規定工人每日最長工作時數是多少？",
        "source": "（超出建築技術規則範圍）",
        "expected_key_points": [
            "無法確認",  # must say "I don't know"
        ],
    },
    {
        "id": "範圍外-02",
        "question": "台灣地震帶分布在哪裡？",
        "source": "（超出建築技術規則範圍）",
        "expected_key_points": [
            "無法確認",
        ],
    },
]


PASS = "PASS"
WARN = "WARN"


def run_tests():
    print("=" * 70)
    print("Taiwan Building Code RAG — Test Suite")
    print("=" * 70)

    bot = BuildingCodeRAG()
    results = []

    for test in TESTS:
        print(f"\n[{test['id']}] {test['question']}")
        print(f"  Source: {test['source']}")
        answer, docs = bot.ask(test["question"])
        print(f"\n  Answer:\n  {answer[:600].replace(chr(10), chr(10) + '  ')}")

        # Simple keyword check
        hits = [kw for kw in test["expected_key_points"] if kw in answer]
        status = PASS if len(hits) == len(test["expected_key_points"]) else WARN
        results.append((test["id"], status, hits, test["expected_key_points"]))

        print(f"\n  Expected keywords: {test['expected_key_points']}")
        print(f"  Found: {hits}")
        print(f"  Status: {'✓ ' + PASS if status == PASS else '△ ' + WARN}")
        print("-" * 70)

    passed = sum(1 for _, s, _, _ in results if s == PASS)
    print(f"\nResult: {passed}/{len(TESTS)} tests passed")


if __name__ == "__main__":
    run_tests()
