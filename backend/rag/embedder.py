"""Embedding 封装：本地 bge-small-zh 模型，懒加载，单例。"""
import os
# 默认使用国内镜像下载模型（用户未显式设置时）
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
from config import EMBEDDING_MODEL

_model = None


def get_model():
    """懒加载 SentenceTransformer，首次调用会下载模型。"""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        print(f"[embedder] loading model: {EMBEDDING_MODEL} ...")
        _model = SentenceTransformer(EMBEDDING_MODEL)
        print("[embedder] model loaded.")
    return _model


def embed_texts(texts):
    """批量向量化，返回 list[list[float]]。"""
    model = get_model()
    vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vecs.tolist()


def embed_query(text: str):
    """单条查询向量化。bge 模型建议查询加指令前缀以提升检索效果。"""
    prefixed = "为这个句子生成表示以用于检索相关文章：" + text
    return embed_texts([prefixed])[0]
