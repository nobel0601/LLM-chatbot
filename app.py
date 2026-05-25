import streamlit as st

from rag.chatbot import BuildingCodeRAG

st.set_page_config(
    page_title="建築技術規則諮詢系統",
    page_icon="🏛",
    layout="wide",
)

st.title("建築技術規則 RAG 諮詢系統")
st.caption(
    "本系統依據《建築技術規則》總則編、建築設計施工編、建築構造編、建築設備編回答問題。"
    "若問題超出法規範圍，系統將明確說明無法回答。"
)

@st.cache_resource(show_spinner="載入模型與資料庫中，請稍候...")
def load_rag() -> BuildingCodeRAG:
    return BuildingCodeRAG()


rag = load_rag()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and "docs" in msg:
            with st.expander("查看引用來源"):
                for i, doc in enumerate(msg["docs"], 1):
                    chapter = doc.metadata.get("chapter", "未知")
                    articles = doc.metadata.get("articles_str", "無")
                    st.markdown(f"**來源 {i}**：{chapter}　｜　條文：{articles if articles else '—'}")
                    st.text(doc.page_content[:300] + ("..." if len(doc.page_content) > 300 else ""))
                    if i < len(msg["docs"]):
                        st.divider()

if question := st.chat_input("請輸入您的建築法規問題..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        # Exclude the current message (already appended above) so it isn't duplicated
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
        docs, text_stream = rag.ask_stream(question, history=history)
        answer = st.write_stream(text_stream)
        if not answer:
            answer = "（模型未能生成回答，請重新提問或確認 Ollama 模型名稱是否正確）"
            st.warning(answer)
        with st.expander("查看引用來源"):
            for i, doc in enumerate(docs, 1):
                chapter = doc.metadata.get("chapter", "未知")
                articles = doc.metadata.get("articles_str", "無")
                st.markdown(f"**來源 {i}**：{chapter}　｜　條文：{articles if articles else '—'}")
                st.text(doc.page_content[:300] + ("..." if len(doc.page_content) > 300 else ""))
                if i < len(docs):
                    st.divider()

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "docs": docs,
    })
