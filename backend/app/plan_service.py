"""阶段 3 学习规划：覆盖度 + 薄弱点 -> 学习日历（LLM 生成）。

生成结果以 Snapshot 持久化：页面打开直接读上次历史，点击「生成最新规划」才重新计算。
日历条目结构：{date, title, items: [{task, steps: [...]}]}，每个任务带完整执行步骤。
"""
from datetime import datetime, timedelta

from sqlalchemy import func

from .db import SessionLocal
from .llm import chat
from .models import Chunk, Material, Question, ReviewCard, Snapshot, Topic
from .quiz_service import _parse_json

PLAN_DAYS = 7
KIND = "plan"


def _coverage(db) -> list[dict]:
    rows = []
    for t in db.query(Topic).all():
        chunks = (
            db.query(Chunk)
            .join(Material, Chunk.material_id == Material.id)
            .filter(Material.topic_id == t.id)
            .count()
        )
        questions = db.query(Question).filter(Question.topic_id == t.id).count()
        covered_chunks = (
            db.query(func.count(func.distinct(Question.chunk_id)))
            .join(Material, Question.material_id == Material.id)
            .filter(Material.topic_id == t.id)
            .scalar()
        ) or 0
        rows.append(
            {
                "topic_id": t.id,
                "topic": t.name,
                "chunks": chunks,
                "questions": questions,
                "coverage": (covered_chunks / chunks) if chunks else 0.0,
            }
        )
    return rows


def _weak_points(db) -> list[dict]:
    weak = []
    topics = {t.id: t.name for t in db.query(Topic).all()}
    for card in db.query(ReviewCard).all():
        q = card.question
        if q is None:
            continue
        answers = card.correct_count + card.wrong_count
        rate = card.correct_count / answers if answers else 0.0
        if card.wrong_count >= 1 and rate < 0.7:
            weak.append(
                {
                    "stem": q.stem,
                    "topic": topics.get(q.topic_id, "未分类") if q.topic_id else "未分类",
                    "wrong_count": card.wrong_count,
                }
            )
    weak.sort(key=lambda x: -x["wrong_count"])
    return weak[:5]


def get_latest_plan() -> dict:
    """读取最近一次生成的规划快照（不触发 LLM），无历史则 data 为 None。"""
    db = SessionLocal()
    try:
        snap = (
            db.query(Snapshot)
            .filter(Snapshot.kind == KIND)
            .order_by(Snapshot.created_at.desc())
            .first()
        )
        if snap is None:
            return {"data": None, "generated_at": None}
        return {"data": snap.data, "generated_at": snap.created_at.isoformat()}
    finally:
        db.close()


def generate_plan() -> dict:
    """重新分析覆盖度/薄弱点并调用 LLM 生成规划，落库为最新快照。"""
    data = _compute_plan()
    db = SessionLocal()
    try:
        snap = Snapshot(kind=KIND, data=data)
        db.add(snap)
        db.commit()
        db.refresh(snap)
        return {"data": data, "generated_at": snap.created_at.isoformat()}
    finally:
        db.close()


def get_plan() -> dict:
    """兼容简报等内部调用：优先返回历史快照，无历史时即时计算。"""
    latest = get_latest_plan()
    if latest["data"] is not None:
        return latest["data"]
    return _compute_plan()


def _compute_plan() -> dict:
    db = SessionLocal()
    try:
        coverage = _coverage(db)
        weak = _weak_points(db)

        if not coverage:
            return {
                "summary": "知识库还没有主题。请先在「知识库」上传资料，规划会基于覆盖度与薄弱点自动生成。",
                "coverage": [],
                "calendar": [],
            }

        summary, calendar = _llm_plan(coverage, weak)

        # 若 LLM 解析失败，降级为规则生成的日历
        if not calendar:
            calendar = _fallback_calendar(weak, coverage)

        return {"summary": summary, "coverage": coverage, "calendar": calendar}
    finally:
        db.close()


def _llm_plan(coverage: list[dict], weak: list[dict]):
    cov_desc = "；".join(
        f"{c['topic']}覆盖{c['coverage']:.0%}（{c['questions']}题/{c['chunks']}块）" for c in coverage
    )
    weak_desc = "；".join(f"{w['stem'][:24]}（错{w['wrong_count']}次）" for w in weak)

    tomorrow = (datetime.utcnow() + timedelta(days=1)).date()
    prompt = (
        "你是学习规划师。基于以下学习情况，制定未来 7 天学习计划。\n"
        "要求：\n"
        "1. summary 用 2~4 句中文概括规划思路（结合覆盖度与薄弱点，具体到主题）。\n"
        f"2. calendar 为未来 7 天数组（从 {tomorrow.isoformat()} 开始），每天 title 为简短主题，"
        "items 为 2~3 个任务对象，优先安排复习薄弱点、再补齐覆盖度低的主题。\n"
        "3. 每个任务对象必须包含：task（一句话任务名称）与 steps（3~4 条可执行步骤，"
        "按先后顺序写清「怎么做、用什么资料、如何检验完成」，让用户照着步骤就能完成全流程）。\n"
        '4. 只输出 JSON，不要任何多余文字，格式：'
        '{"summary":"...","calendar":[{"date":"YYYY-MM-DD","title":"...",'
        '"items":[{"task":"...","steps":["步骤1","步骤2","步骤3"]}]}]}\n\n'
        f"覆盖度：{cov_desc or '无'}\n"
        f"薄弱点：{weak_desc or '无'}\n"
    )
    try:
        raw = chat([{"role": "user", "content": prompt}], temperature=0.4)
        data = _parse_json(raw)
        summary = data.get("summary", "") if isinstance(data, dict) else ""
        calendar = data.get("calendar", []) if isinstance(data, dict) else []
        if isinstance(calendar, list):
            calendar = [
                c
                for c in calendar
                if isinstance(c, dict) and c.get("date") and c.get("title")
            ]
            calendar = [_normalize_day(c) for c in calendar]
        else:
            calendar = []
        return summary, calendar
    except Exception:
        return "", []


def _normalize_day(day: dict) -> dict:
    """统一日历条目形态：items 归一为 {task, steps} 结构，兼容历史字符串条目。"""
    items = []
    for it in day.get("items", []) or []:
        if isinstance(it, str) and it.strip():
            items.append({"task": it.strip(), "steps": []})
        elif isinstance(it, dict) and it.get("task"):
            steps = [s for s in (it.get("steps") or []) if isinstance(s, str) and s.strip()]
            items.append({"task": str(it["task"]).strip(), "steps": steps})
    return {"date": day["date"], "title": day["title"], "items": items}


def _fallback_calendar(weak: list[dict], coverage: list[dict]) -> list[dict]:
    days = []
    today = datetime.utcnow().date()
    for i in range(PLAN_DAYS):
        date = (today + timedelta(days=i + 1)).isoformat()
        items = []
        if weak:
            stem = weak[0]["stem"][:30]
            items.append(
                {
                    "task": f"重点复习薄弱题：{stem}",
                    "steps": [
                        "打开「复习」页，在今日队列中定位该题对应卡片",
                        "不看答案先重做一遍，写下完整推理过程",
                        "对照解析订正，答错则标记为重学并记录错因",
                        "次日再次进入复习队列验证，直到连续答对 2 次",
                    ],
                }
            )
        if coverage:
            least = min(coverage, key=lambda c: c["coverage"])
            items.append(
                {
                    "task": f"补齐低覆盖主题「{least['topic']}」",
                    "steps": [
                        f"在「知识库」打开「{least['topic']}」下未学习的资料",
                        "通读并整理 3~5 条要点到「笔记」页",
                        "回到「复习」页点击出题，基于该主题生成新习题",
                        "完成作答并确认正确率达到 80% 以上",
                    ],
                }
            )
        if not items:
            items.append(
                {
                    "task": "完成今日常规学习",
                    "steps": [
                        "完成「复习」页的今日复习队列",
                        "回顾「笔记」页近期记录的要点",
                        "在「问答」页用自述方式检验知识掌握情况",
                    ],
                }
            )
        days.append({"date": date, "title": "查漏补缺", "items": items[:3]})
    return days
