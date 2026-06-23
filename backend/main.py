"""FastAPI 入口：知识库管理 + 问答接口。"""
# 让 Python 使用 macOS 系统证书库，解决 python.org 版本默认 CA 缺失导致的 SSL 校验失败
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from config import MAX_UPLOAD_BYTES
from rag.splitter import split_text
from rag.embedder import embed_texts
from rag.pdf_loader import extract_pdf_text
from rag import store, pipeline

app = FastAPI(title="flyRag 知识库后端", version="0.1.0")

# 允许本地直接用 file:// 或任意端口打开前端页面调试
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------- 知识库管理 ----------
@app.post("/api/kb/upload")
async def upload(file: UploadFile = File(...)):
    name_lower = file.filename.lower()
    is_pdf = name_lower.endswith(".pdf")
    is_txt = name_lower.endswith(".txt")
    if not (is_pdf or is_txt):
        raise HTTPException(400, "目前仅支持 .txt 或 .pdf 文件")

    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(400, "文件超过 100MB 限制")

    if is_pdf:
        # 用 opendataloader-pdf 解析（底层 Java）
        try:
            text = extract_pdf_text(raw, file.filename)
        except RuntimeError as e:
            raise HTTPException(400, str(e))
    else:
        # 兼容 UTF-8 / GBK 编码
        text = None
        for enc in ("utf-8", "utf-8-sig", "gbk", "gb18030"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise HTTPException(400, "无法识别文件编码，请使用 UTF-8 或 GBK 的纯文本")

    chunks = split_text(text)
    if not chunks:
        raise HTTPException(400, "文件内容为空或无有效文本")

    embeddings = embed_texts(chunks)
    doc_id = uuid.uuid4().hex[:12]
    store.add_chunks(doc_id, file.filename, chunks, embeddings)

    return {
        "doc_id": doc_id,
        "filename": file.filename,
        "chunks": len(chunks),
        "message": f"《{file.filename}》已入库，共 {len(chunks)} 个片段。",
    }


@app.get("/api/kb/docs")
def list_docs():
    return {"documents": store.list_documents()}


@app.delete("/api/kb/docs/{doc_id}")
def delete_doc(doc_id: str):
    store.delete_document(doc_id)
    return {"message": "已删除", "doc_id": doc_id}


# ---------- 问答 ----------
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    stream: bool = False


@app.post("/api/chat")
def chat(req: ChatRequest):
    messages = [m.model_dump() for m in req.messages]
    if not messages:
        raise HTTPException(400, "messages 不能为空")

    if req.stream:
        def event_gen():
            try:
                for delta in pipeline.answer(messages, stream=True):
                    yield f"data: {delta}\n\n"
            except Exception as e:
                yield f"data: [出错] {e}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(event_gen(), media_type="text/event-stream")

    try:
        reply, sources = pipeline.answer(messages, stream=False)
    except RuntimeError as e:
        # 配置类错误（如缺少 API Key），返回明确提示
        return {"reply": f"⚠️ {e}", "sources": []}
    except Exception as e:
        raise HTTPException(502, f"调用 LLM 失败：{e}")
    return {"reply": reply, "sources": sources}
