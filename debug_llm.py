"""Run this to diagnose what the LLM is actually returning."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import config

question = "建築物設計時，風力與地震力需要同時計入嗎？"

def test(label, llm, with_no_think=False):
    content = f"/no_think\n{question}" if with_no_think else question
    messages = [
        SystemMessage(content="你是助理，請用繁體中文簡短回答。"),
        HumanMessage(content=content),
    ]
    resp = llm.invoke(messages)
    print(f"\n[{label}]")
    print(f"  content[:150]          : {repr(resp.content[:150])}")
    print(f"  additional_kwargs      : {resp.additional_kwargs}")

print("=" * 60)

# 1. Baseline — max_tokens=400, no think control
llm_base = ChatOpenAI(
    model=config.OLLAMA_MODEL, openai_api_key="not-needed",
    openai_api_base=config.OLLAMA_BASE_URL, temperature=0,
    max_tokens=400,
)
test("max_tokens=400, no control", llm_base)

# 2. Raise max_tokens — gives more room for thinking + answer
llm_big = ChatOpenAI(
    model=config.OLLAMA_MODEL, openai_api_key="not-needed",
    openai_api_base=config.OLLAMA_BASE_URL, temperature=0,
    max_tokens=2000,
)
test("max_tokens=2000, no control", llm_big)

# 3. extra_body think:false — tells Ollama to skip thinking via request body
llm_nothink = ChatOpenAI(
    model=config.OLLAMA_MODEL, openai_api_key="not-needed",
    openai_api_base=config.OLLAMA_BASE_URL, temperature=0,
    max_tokens=600,
    extra_body={"think": False},
)
test("max_tokens=600, extra_body think:false", llm_nothink)

# 4. /no_think prefix + extra_body
test("max_tokens=600, extra_body + /no_think", llm_nothink, with_no_think=True)
