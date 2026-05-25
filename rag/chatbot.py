import re
from collections.abc import Generator

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

import config
from rag.vectorstore import get_vector_store

_OUT_OF_SCOPE = (
    "依據目前提供的建築技術規則內容，此問題超出建築法規範圍，"
    "建議您直接查閱相關法規或諮詢專業人士。"
)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
# Pronouns / reference words that signal a follow-up question
_FOLLOWUP_RE = re.compile(r"[那這它哪此該另外]|^(那麼|如果|那|這樣|還有|另外|其中|以上)")


def _strip_think(text: str) -> str:
    """Remove <think>…</think> blocks; fall back to think content if nothing remains."""
    clean = _THINK_RE.sub("", text).strip()
    if clean:
        return clean
    m = re.search(r"<think>(.*?)</think>", text, re.DOTALL)
    return m.group(1).strip() if m else text.strip()


class BuildingCodeRAG:
    def __init__(self):
        # extra_body suppresses the thinking preamble at the Ollama API level
        self.llm = ChatOpenAI(
            model=config.OLLAMA_MODEL,
            openai_api_key="not-needed",
            openai_api_base=config.OLLAMA_BASE_URL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
            extra_body={"think": False},
        )
        self.vector_store = get_vector_store()
        self._cache: dict[str, str] = {}

    def _build_retrieval_query(self, question: str, history: list[dict]) -> str:
        """For short follow-up questions, prepend the previous user question to give retrieval context."""
        if not history or len(question) > 25:
            return question
        if not _FOLLOWUP_RE.search(question):
            return question
        # Find the last user turn in history
        for turn in reversed(history):
            if turn["role"] == "user":
                return f"{turn['content']} {question}"
        return question

    def _retrieve(self, question: str, history: list[dict] | None = None) -> tuple[list[Document], bool]:
        query = self._build_retrieval_query(question, history or [])
        results = self.vector_store.similarity_search_with_relevance_scores(
            query, k=config.TOP_K
        )
        if not results or results[0][1] < config.RELEVANCE_THRESHOLD:
            return [], False
        filtered = [(doc, score) for doc, score in results if score >= config.RELEVANCE_THRESHOLD]
        return [doc for doc, _ in filtered], True

    def _format_context(self, docs: list[Document]) -> str:
        parts = []
        for doc in docs:
            chapter = doc.metadata.get("chapter", "未知章節")
            articles_str = doc.metadata.get("articles_str", "")
            header = (
                f"[來源：{chapter}，第{articles_str}條]"
                if articles_str
                else f"[來源：{chapter}]"
            )
            parts.append(f"{header}\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def _build_messages(self, question: str, context: str, history: list[dict]) -> list:
        system_prompt = f"""你是一位專業的台灣建築法規顧問，專門解讀《建築技術規則》。
請根據以下提供的法條內容，以繁體中文回答使用者的問題。

【法條參考內容】
{context}

【回答規則】
1. 若法條內容可以回答問題，必須以「依據第X條（文件章節名稱），…」的格式引用條文，再說明應注意事項。
2. 若涉及多條法規，請逐一引用。
3. 若上方提供的法條內容不足以回答此問題，請明確回答：「依據目前提供的建築技術規則內容，我無法確認此問題的答案，建議您直接查閱原始法規或諮詢專業建築師。」
4. 不得自行推測、引用未在上方出現的條文內容。
5. 回答應精確、具體，使用正式繁體中文。"""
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
                    buf.append(token)
                    yield token
            _strip_think("".join(buf))

        return docs, _streaming()

    def ask(self, question: str, history: list[dict] | None = None) -> tuple[str, list[Document]]:
        """Blocking call — used by test_rag.py."""
        history = history or []
        if question in self._cache and not history:
            return self._cache[question], []

        docs, in_scope = self._retrieve(question, history)
        if not in_scope:
            return _OUT_OF_SCOPE, []

        context = self._format_context(docs)
        messages = self._build_messages(question, context, history)
        response = self.llm.invoke(messages)
        answer = _strip_think(response.content)
        if not history:
            self._cache[question] = answer
        return answer, docs
