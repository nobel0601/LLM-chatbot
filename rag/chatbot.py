from __future__ import annotations

from collections.abc import Generator

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

import config
from rag.numerals import unsupported_values
from rag.reranker import rerank
from rag.text_zh import to_traditional
from rag.vectorstore import get_vector_store

_OUT_OF_SCOPE = (
    "依據目前提供的建築技術規則內容，此問題超出建築法規範圍，"
    "建議您直接查閱相關法規或諮詢專業人士。"
)


def _fmt_num(v: float) -> str:
    return str(int(v)) if v == int(v) else f"{v:g}"


def _verification_note(answer: str, context: str) -> str:
    """Flag any number the model stated that doesn't appear in the source text."""
    unsupported = unsupported_values(answer, context)
    if not unsupported:
        return ""
    nums = "、".join(_fmt_num(v) for v in sorted(unsupported))
    return (
        f"\n\n---\n⚠️ **數值核對提醒**：本回答出現的數值（{nums}）未能在上方引用"
        f"法條原文中比對到，可能為模型誤讀，請務必查閱下方「引用來源」核對原文。"
    )


class BuildingCodeRAG:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=config.OLLAMA_MODEL,
            openai_api_key="not-needed",
            openai_api_base=config.OLLAMA_BASE_URL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
        )
        self.vector_store = get_vector_store()
        self._cache: dict[str, tuple[str, list[Document]]] = {}

    def _build_retrieval_query(self, question: str, history: list[dict]) -> str:
        """Enrich the retrieval query with the previous user question when history exists."""
        if not history:
            return question
        for turn in reversed(history):
            if turn["role"] == "user":
                return f"{turn['content']} {question}"
        return question

    def _retrieve(self, question: str, history: list[dict] | None = None) -> tuple[list[Document], bool]:
        query = self._build_retrieval_query(question, history or [])
        # Pull a wide candidate pool, gate on cosine, then let the cross-encoder
        # pick the best TOP_K — recall from FETCH_K, precision from the reranker.
        results = self.vector_store.similarity_search_with_relevance_scores(
            query, k=config.FETCH_K
        )
        if not results or results[0][1] < config.RELEVANCE_THRESHOLD:
            return [], False
        candidates = [(doc, score) for doc, score in results if score >= config.RELEVANCE_THRESHOLD]
        docs = rerank(query, candidates, config.TOP_K)
        return docs, True

    def _format_context(self, docs: list[Document]) -> str:
        parts = []
        for doc in docs:
            chapter = doc.metadata.get("chapter", "未知章節")
            articles_str = doc.metadata.get("articles_str", "")
            page = doc.metadata.get("page")
            page_str = f"，第{page}頁" if page else ""
            header = (
                f"[來源：{chapter}，第{articles_str}條{page_str}]"
                if articles_str
                else f"[來源：{chapter}{page_str}]"
            )
            parts.append(f"{header}\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def _build_messages(self, question: str, context: str, history: list[dict]) -> list:
        system_prompt = f"""你是一位專業的台灣建築法規顧問，專門解讀《建築技術規則》。
請根據以下提供的法條內容，以繁體中文（正體中文）回答使用者的問題。

【法條參考內容】
{context}

【回答規則】
1. 若法條內容可以回答問題，必須以「依據第X條（文件章節名稱），…」的格式引用條文，再說明應注意事項。
2. 若涉及多條法規，請逐一引用。
3. 若上方提供的法條內容不足以回答此問題，請明確回答：「依據目前提供的建築技術規則內容，我無法確認此問題的答案，建議您直接查閱原始法規或諮詢專業建築師。」並且不要再補充法規範圍外的其他資訊。
4. 不得自行推測、引用未在上方出現的條文內容。
5. 回答應精確、具體，全程使用正式繁體中文（正體中文），不得使用簡體字。
6. 數值必須與法條原文的數值完全一致；可使用中文數字或阿拉伯數字書寫（例如「一六○○」或「1600」皆可），但數值本身絕對不可更改。若原文以表格列出，請依「【表格資料整理】」中對應的名稱與數值作答，切勿張冠李戴。"""
        messages: list = [SystemMessage(content=system_prompt)]
        # Append recent conversation turns (last 6 = 3 exchanges)
        for turn in history[-6:]:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn["role"] == "assistant":
                messages.append(AIMessage(content=turn["content"]))
        messages.append(HumanMessage(content=question))
        return messages

    def ask_stream(
        self, question: str, history: list[dict] | None = None
    ) -> tuple[list[Document], Generator[str, None, None]]:
        history = history or []

        if not history and question in self._cache:
            answer, docs = self._cache[question]

            def _cached():
                yield answer
            return docs, _cached()

        docs, in_scope = self._retrieve(question, history)
        if not in_scope:
            def _oos():
                yield _OUT_OF_SCOPE
            return [], _oos()

        context = self._format_context(docs)
        messages = self._build_messages(question, context, history)

        def _streaming():
            buf = []
            for chunk in self.llm.stream(messages):
                token = chunk.content
                if token:
                    token = to_traditional(token)
                    buf.append(token)
                    yield token
            answer = "".join(buf).strip()
            note = _verification_note(answer, context)
            if note:
                yield note
            if not history:
                self._cache[question] = (answer + note, docs)

        return docs, _streaming()

    def ask(self, question: str, history: list[dict] | None = None) -> tuple[str, list[Document]]:
        """Blocking call — used by test_rag.py."""
        history = history or []
        if not history and question in self._cache:
            return self._cache[question]

        docs, in_scope = self._retrieve(question, history)
        if not in_scope:
            return _OUT_OF_SCOPE, []

        context = self._format_context(docs)
        messages = self._build_messages(question, context, history)
        response = self.llm.invoke(messages)
        answer = to_traditional(response.content.strip())
        answer += _verification_note(answer, context)
        if not history:
            self._cache[question] = (answer, docs)
        return answer, docs
