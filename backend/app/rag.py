"""RAG：文本切分 + Chroma 向量存储与检索。"""
import chromadb

from . import config
from .db import SessionLocal
from .llm import embed
from .models import Chunk

_client = chromadb.PersistentClient(path=config.CHROMA_DIR)
_collection = _client.get_or_create_collection("knowledge")


def split_text(text: str, chunk_size: int = 500) -> list[str]:
    """按段落聚合到接近 chunk_size 的块，避免切断语义。"""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, buf = [], ""
    for p in paragraphs:
        if len(buf) + len(p) <= chunk_size:
            buf = (buf + "\n" + p).strip()
        else:
            if buf:
                chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)
    if not chunks:
        chunks = [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]
    return chunks


def index_material(material_id: int, text: str) -> None:
    """切分 -> 写 DB chunk -> embedding -> 写入 Chroma。"""
    chunks = split_text(text)
    db = SessionLocal()
    ids, docs, metas = [], [], []
    try:
        for i, c in enumerate(chunks):
            chunk = Chunk(material_id=material_id, text=c, chunk_index=i)
            db.add(chunk)
            db.flush()
            ids.append(str(chunk.id))
            docs.append(c)
            metas.append({"material_id": material_id})
        db.commit()
    finally:
        db.close()

    if docs:
        vectors = embed(docs)
        _collection.add(ids=ids, embeddings=vectors, documents=docs, metadatas=metas)


def search(query: str, top_k: int = 5) -> list[dict]:
    """向量检索，返回含 chunk_id / text / material_id 的结果。"""
    qv = embed([query])
    res = _collection.query(query_embeddings=qv, n_results=top_k)

    ids = res.get("ids", [[]])[0]
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]

    results = []
    for i in range(len(ids)):
        results.append(
            {
                "chunk_id": int(ids[i]),
                "text": docs[i],
                "material_id": metas[i]["material_id"] if metas else None,
            }
        )
    return results
