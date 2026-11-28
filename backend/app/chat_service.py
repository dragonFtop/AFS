"""问答服务：检索路由 + 知识库回答（附来源）+ 通用回答（带甄别标注）。"""
from .db import SessionLocal
from .llm import chat
from .models import Chunk, Material
from .rag import search

GENERIC_PREFIX = "此回答为通用知识，不来自已有知识库，请自行甄别。\n\n"


def route_need_retrieval(message: str) -> bool:
    """判断是否需要检索知识库（规则 + LLM 兜底）。"""
    prompt = (
        "判断用户的问题是否需要检索个人知识库（即询问用户上传资料里的概念、结论、数据、细节等）。"
        "若问题与资料内容相关、需要基于资料回答，输出 true；"
        "若是纯闲聊、通用常识、一般性知识问题，输出 false。只输出 true 或 false。\n"
        f"问题：{message}"
    )
    resp = chat([{"role": "user", "content": prompt}], temperature=0)
    return resp.strip().lower().startswith("true")


def _build_sources(chunks: list[dict]) -> list[dict]:
    db = SessionLocal()
    sources = []
    try:
        for c in chunks:
            chunk = db.query(Chunk).filter(Chunk.id == c["chunk_id"]).first()
            material = (
                db.query(Material).filter(Material.id == c["material_id"]).first()
                if c.get("material_id")
                else None
            )
            sources.append(
                {
                    "chunk_id": c["chunk_id"],
                    "material_id": c.get("material_id"),
                    "filename": material.filename if material else "",
                    "text": c["text"],
                }
            )
    finally:
        db.close()
    return sources


def answer_sourced(message: str, chunks: list[dict]) -> str:
    context = "\n\n".join(f"[{i + 1}] {c['text']}" for i, c in enumerate(chunks))
    prompt = (
        "请仅基于以下资料片段回答问题。如果资料不足以回答，请明确说明资料中没有相关内容。"
        "在引用资料处用 [编号] 标注出处。\n\n"
        f"资料：\n{context}\n\n"
        f"问题：{message}\n\n回答："
    )
    return chat([{"role": "user", "content": prompt}])


def answer_generic(message: str) -> str:
    return GENERIC_PREFIX + chat([{"role": "user", "content": message}])


def answer(message: str, topic_id: int | None = None) -> dict:
    need = route_need_retrieval(message)
    if need:
        chunks = search(message)
        if chunks:
            return {
                "answer": answer_sourced(message, chunks),
                "need_retrieval": True,
                "is_generic": False,
                "sources": _build_sources(chunks),
            }
        # 需要检索但知识库无相关内容 -> 通用回答
        return {
            "answer": answer_generic(message),
            "need_retrieval": True,
            "is_generic": True,
            "sources": [],
        }

    return {
        "answer": answer_generic(message),
        "need_retrieval": False,
        "is_generic": True,
        "sources": [],
    }
