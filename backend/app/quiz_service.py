"""阶段 2 主动回忆：LLM 出题 + 间隔重复（SM-2）调度。"""
import json
import re
from datetime import datetime, timedelta

from sqlalchemy import func

from .db import SessionLocal
from .llm import chat
from .models import AnswerEvent, Chunk, Material, Question, ReviewCard
from .schemas import QuestionOut, ReviewStateOut

VALID_TYPES = {"single", "multiple", "judge"}
MAX_COUNT = 20


def _get_chunks(db, topic_id, material_id, limit):
    q = db.query(Chunk).join(Material, Chunk.material_id == Material.id)
    if material_id:
        q = q.filter(Material.id == material_id)
    elif topic_id:
        q = q.filter(Material.topic_id == topic_id)
    return q.order_by(func.random()).limit(limit).all()


def _parse_json(raw: str):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    # 优先整体解析（对象或数组），失败再提取最外层括号
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start, end = raw.find(open_c), raw.rfind(close_c)
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError("LLM 未返回有效 JSON")


def _normalize(item: dict) -> dict:
    qtype = item.get("type", "single")
    if qtype not in VALID_TYPES:
        qtype = "single"
    options = item.get("options") or []
    if qtype == "judge":
        options = ["正确", "错误"]
    answer = item.get("answer") or []
    if isinstance(answer, str):
        answer = [answer]
    return {
        "type": qtype,
        "stem": item.get("stem", ""),
        "options": options,
        "answer": answer,
        "explanation": item.get("explanation", ""),
        "source_index": item.get("source_index", 1),
    }


def _llm_generate(chunks: list[Chunk], count: int) -> list[dict]:
    context = "\n\n".join(f"[{i + 1}] {c.text}" for i, c in enumerate(chunks))
    prompt = (
        f"请基于以下资料片段，出 {count} 道测验题，考察对资料内容的记忆与理解。\n\n"
        "要求：\n"
        "1. 题型只能为 single（单选）、multiple（多选）、judge（判断）三种之一。\n"
        "2. options 为选项文本数组，不要加 A/B 前缀；answer 为正确选项的完整文本数组（单选/判断一个，多选多个）。\n"
        '3. 判断题 options 固定为 ["正确","错误"]，answer 为 ["正确"] 或 ["错误"]。\n'
        "4. explanation 用一句话说明答案依据。\n"
        "5. source_index 为该题依据的资料片段编号。\n"
        "6. 只输出 JSON 数组，不要任何多余文字或代码块标记。\n\n"
        f"资料：\n{context}\n\n"
        "输出 JSON：\n"
        '[{"type":"single","stem":"...","options":[...],"answer":[...],"explanation":"...","source_index":1}]'
    )
    raw = chat([{"role": "user", "content": prompt}], temperature=0.6)
    data = _parse_json(raw)
    if not isinstance(data, list):
        raise ValueError("LLM 返回格式异常")
    return [_normalize(d) for d in data if isinstance(d, dict)][:count]


def generate_questions(topic_id, material_id, count) -> list[Question]:
    count = max(1, min(int(count), MAX_COUNT))
    db = SessionLocal()
    try:
        chunks = _get_chunks(db, topic_id, material_id, count)
        if not chunks:
            raise ValueError("该主题/资料下暂无分块内容，请先上传并解析资料")

        items = _llm_generate(chunks, count)
        saved = []
        for item in items:
            idx = max(1, min(int(item.get("source_index", 1)), len(chunks)))
            chunk = chunks[idx - 1]
            q = Question(
                topic_id=chunk.material.topic_id if chunk.material else None,
                material_id=chunk.material_id,
                chunk_id=chunk.id,
                type=item["type"],
                stem=item["stem"],
                options=item["options"],
                answer=item["answer"],
                explanation=item["explanation"],
            )
            db.add(q)
            db.flush()
            db.add(ReviewCard(question_id=q.id))
            saved.append(q)
        db.commit()
        for q in saved:
            db.refresh(q)
        return saved
    finally:
        db.close()


def list_questions() -> list[Question]:
    db = SessionLocal()
    try:
        return db.query(Question).order_by(Question.created_at.desc()).all()
    finally:
        db.close()


def get_review_queue() -> list[dict]:
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        cards = (
            db.query(ReviewCard)
            .filter(ReviewCard.due_at <= now)
            .order_by(ReviewCard.due_at.asc())
            .all()
        )
        return [
            {
                "question": QuestionOut.model_validate(c.question).model_dump(),
                "state": ReviewStateOut.model_validate(c).model_dump(),
            }
            for c in cards
        ]
    finally:
        db.close()


def _apply_sm2(card: ReviewCard, correct: bool) -> None:
    now = datetime.utcnow()
    if correct:
        card.correct_count += 1
        if card.repetitions == 0:
            card.interval = 1
        elif card.repetitions == 1:
            card.interval = 6
        else:
            card.interval = max(1, round(card.interval * card.ease_factor))
        card.repetitions += 1
        card.ease_factor = max(1.3, card.ease_factor + 0.1)
        card.state = "review"
    else:
        card.wrong_count += 1
        card.repetitions = 0
        card.interval = 1
        card.ease_factor = max(1.3, card.ease_factor - 0.2)
        card.state = "relearning"
    card.due_at = now + timedelta(days=card.interval)
    card.last_review_at = now


def submit_answer(question_id: int, answer: list) -> dict:
    db = SessionLocal()
    try:
        question = db.query(Question).filter(Question.id == question_id).first()
        if not question:
            raise ValueError("题目不存在")
        card = db.query(ReviewCard).filter(ReviewCard.question_id == question_id).first()
        if not card:
            card = ReviewCard(question_id=question_id)
            db.add(card)

        correct = set(answer) == set(question.answer)
        _apply_sm2(card, correct)
        db.add(
            AnswerEvent(
                question_id=question_id,
                material_id=question.material_id,
                is_correct=correct,
            )
        )
        db.commit()
        db.refresh(card)
        return {
            "correct": correct,
            "correct_answer": question.answer,
            "explanation": question.explanation,
            "state": ReviewStateOut.model_validate(card).model_dump(),
        }
    finally:
        db.close()
