"""LLM 对话（OpenAI 兼容 API）+ Embedding（本地 bge-m3）。"""
from openai import OpenAI

from . import config

_llm_client = None
_embed_model = None


def get_llm_client() -> OpenAI:
    global _llm_client
    if _llm_client is None:
        _llm_client = OpenAI(
            api_key=config.OPENAI_API_KEY,
            base_url=config.OPENAI_BASE_URL or None,
        )
    return _llm_client


def get_embed_model():
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer

        _embed_model = SentenceTransformer(
            config.EMBEDDING_MODEL,
            cache_folder=config.EMBEDDING_CACHE_DIR,
        )
    return _embed_model


def chat(messages: list[dict], temperature: float = 0.3) -> str:
    """调用 LLM 对话，返回文本内容。"""
    resp = get_llm_client().chat.completions.create(
        model=config.LLM_MODEL,
        messages=messages,
        temperature=temperature,
    )
    return resp.choices[0].message.content or ""


def embed(texts: list[str]) -> list[list[float]]:
    """本地 bge-m3 批量向量化，返回 embedding 列表。"""
    model = get_embed_model()
    return model.encode(list(texts), normalize_embeddings=True).tolist()
