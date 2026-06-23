"""问答 pipeline：检索相关片段 → 组装 Prompt → 调用 DeepSeek。"""
from openai import OpenAI
from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, TOP_K,
)
from rag.embedder import embed_query
from rag import store

_client = None


def get_client():
    global _client
    if _client is None:
        if not DEEPSEEK_API_KEY:
            raise RuntimeError(
                "未配置 DEEPSEEK_API_KEY，请先在终端执行 export DEEPSEEK_API_KEY=sk-xxx"
            )
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


SYSTEM_PROMPT = (
    "你是低空智航平台的知识库助手。请严格依据提供的【参考资料】回答用户问题。"
    "若参考资料中没有相关信息，请如实说明“知识库中未找到相关内容”，不要编造。"
    "回答使用简体中文，条理清晰。"
)


def build_context(hits):
    """把检索片段拼成带编号的参考资料文本。"""
    if not hits:
        return "（无相关资料）"
    parts = []
    for i, h in enumerate(hits, 1):
        parts.append(f"[资料{i}] 来源:{h['filename']}\n{h['text']}")
    return "\n\n".join(parts)


def answer(messages, stream=False):
    """messages: 前端传入的多轮对话 [{role, content}, ...]。

    返回 (回复文本, 命中来源列表)。检索仅基于最新一条用户问题。
    """
    # 取最新用户问题
    user_question = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            user_question = m.get("content", "")
            break

    # 检索
    hits = []
    if user_question:
        q_vec = embed_query(user_question)
        hits = store.query(q_vec, TOP_K)

    context = build_context(hits)

    # 组装发送给 LLM 的消息：系统提示 + 历史 + 当前问题(带参考资料)
    llm_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    # 历史轮次（除最后一条用户问题）原样带上，维持多轮上下文
    history = messages[:-1] if messages and messages[-1].get("role") == "user" else messages
    for m in history:
        if m.get("role") in ("user", "assistant"):
            llm_messages.append({"role": m["role"], "content": m.get("content", "")})

    llm_messages.append({
        "role": "user",
        "content": f"【参考资料】\n{context}\n\n【问题】\n{user_question}",
    })

    client = get_client()

    if stream:
        return _stream_answer(client, llm_messages, hits)

    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=llm_messages,
        temperature=0.3,
    )
    reply = resp.choices[0].message.content
    sources = [
        {
            "filename": h["filename"],
            "score": h["score"],
            "chunk_index": h["chunk_index"],
            "snippet": h["text"],
        }
        for h in hits
    ]
    return reply, sources


def _stream_answer(client, llm_messages, hits):
    """生成器：逐片产出文本，供 SSE 使用。"""
    stream_resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=llm_messages,
        temperature=0.3,
        stream=True,
    )
    for chunk in stream_resp:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
