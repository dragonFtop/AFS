"""阶段 4 前沿追踪：关键词/RSS 抓取 + 去重 + LLM 摘要与创意。"""
import re
import urllib.parse
from datetime import datetime

import feedparser

from .db import SessionLocal
from .llm import chat
from .models import HotspotItem, TrackedSource
from .quiz_service import _parse_json

GOOGLE_NEWS = "https://news.google.com/rss/search?q={q}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
MAX_PER_SOURCE = 5
MAX_PER_FETCH = 20


def _source_url(source: TrackedSource) -> str:
    if source.kind == "keyword":
        return GOOGLE_NEWS.format(q=urllib.parse.quote(source.value))
    return source.value


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _llm_summarize(title: str, desc: str) -> dict:
    prompt = (
        "你是 AFS（Agent For Students）的前沿追踪模块。针对这条资讯用中文输出：\n"
        "1. summary：一句话概括核心内容（≤40字）\n"
        "2. idea：结合个人学习/创作场景给 1 条创意建议（≤40字）\n"
        '只输出 JSON：{"summary":"...","idea":"..."}\n\n'
        f"标题：{title}\n描述：{desc[:200]}\n"
    )
    try:
        raw = chat([{"role": "user", "content": prompt}], temperature=0.5)
        data = _parse_json(raw)
        if isinstance(data, dict):
            return {"summary": data.get("summary", ""), "idea": data.get("idea", "")}
    except Exception:
        pass
    return {"summary": desc[:80], "idea": ""}


def fetch_all() -> int:
    """抓取所有追踪源，去重后写库，返回新增条数。"""
    db = SessionLocal()
    fetched = 0
    try:
        sources = db.query(TrackedSource).all()
        existing_links = {link for (link,) in db.query(HotspotItem.link).all()}
        existing_titles = {t for (t,) in db.query(HotspotItem.title).all()}
        for src in sources:
            try:
                feed = feedparser.parse(_source_url(src))
            except Exception:
                continue
            count = 0
            for entry in feed.entries:
                if count >= MAX_PER_SOURCE or fetched >= MAX_PER_FETCH:
                    break
                link = entry.get("link", "")
                if not link or link in existing_links:
                    continue
                title = _strip_html(entry.get("title", ""))
                desc = _strip_html(entry.get("summary", "") or entry.get("description", ""))
                if not title or title in existing_titles:
                    continue
                s = _llm_summarize(title, desc)
                db.add(
                    HotspotItem(
                        source_id=src.id,
                        title=title,
                        link=link,
                        summary=s["summary"],
                        idea=s["idea"],
                    )
                )
                existing_links.add(link)
                existing_titles.add(title)
                count += 1
                fetched += 1
            src.last_fetched_at = datetime.utcnow()
        db.commit()
        return fetched
    finally:
        db.close()


def list_items(limit: int = 50) -> list[HotspotItem]:
    db = SessionLocal()
    try:
        return (
            db.query(HotspotItem)
            .order_by(HotspotItem.fetched_at.desc())
            .limit(limit)
            .all()
        )
    finally:
        db.close()
