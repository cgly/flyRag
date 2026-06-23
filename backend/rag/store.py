"""Chroma 向量库读写封装（本地持久化）。"""
import os
import chromadb
from chromadb.config import Settings
from config import CHROMA_DIR, COLLECTION_NAME

_client = None
_collection = None


def get_collection():
    global _client, _collection
    if _collection is None:
        os.makedirs(CHROMA_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        # 余弦相似度更适合归一化后的 embedding
        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def add_chunks(doc_id, filename, chunks, embeddings):
    """写入某文档的所有切片。"""
    col = get_collection()
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [
        {"doc_id": doc_id, "filename": filename, "chunk_index": i}
        for i in range(len(chunks))
    ]
    col.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)


def query(query_embedding, top_k):
    """按向量检索 top_k 个最相关片段。"""
    col = get_collection()
    res = col.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]
    hits = []
    for doc, meta, dist in zip(docs, metas, dists):
        hits.append({
            "text": doc,
            "filename": meta.get("filename", ""),
            "chunk_index": meta.get("chunk_index", 0),
            "score": round(1 - dist, 4),  # cosine 距离转相似度
        })
    return hits


def list_documents():
    """聚合统计每个文档的片段数。"""
    col = get_collection()
    data = col.get(include=["metadatas"])
    docs = {}
    for meta in data.get("metadatas", []):
        did = meta.get("doc_id")
        if did not in docs:
            docs[did] = {
                "doc_id": did,
                "filename": meta.get("filename", ""),
                "chunks": 0,
            }
        docs[did]["chunks"] += 1
    return list(docs.values())


def delete_document(doc_id):
    col = get_collection()
    col.delete(where={"doc_id": doc_id})
