"""文本切分：按字符长度切分，带重叠，尽量在句末/换行处断开。"""
import re
from config import CHUNK_SIZE, CHUNK_OVERLAP


def clean_text(text: str) -> str:
    """统一换行、压缩多余空白。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # 合并连续 3 个以上换行为两个
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """将长文本切分为带重叠的片段列表。

    优先在标点/换行边界断开，避免把一句话从中间切断。
    """
    text = clean_text(text)
    if not text:
        return []

    # 句子级边界：中文句号/问号/感叹号/分号/换行
    boundary = re.compile(r"(?<=[。！？!?；;\n])")
    sentences = [s for s in boundary.split(text) if s]

    chunks = []
    buf = ""
    for sent in sentences:
        # 单句就超长，硬切
        if len(sent) > chunk_size:
            if buf:
                chunks.append(buf)
                buf = ""
            for i in range(0, len(sent), chunk_size - overlap):
                chunks.append(sent[i:i + chunk_size])
            continue

        if len(buf) + len(sent) <= chunk_size:
            buf += sent
        else:
            chunks.append(buf)
            # 用上一片段的尾部做重叠，保留上下文连贯
            tail = buf[-overlap:] if overlap > 0 else ""
            buf = tail + sent

    if buf.strip():
        chunks.append(buf)

    return [c.strip() for c in chunks if c.strip()]
