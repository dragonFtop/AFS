"""阶段 3 学习报告：聚合答题数据 + LLM 生成非模板化结论。

生成结果以 Snapshot 持久化：页面打开直接读上次历史，点击「生成最新报告」才重新计算。
"""
from datetime import datetime, timedelta

from .db import SessionLocal
from .llm import chat
from .models import AnswerEvent, Question, ReviewCard, Snapshot, Topic

TREND_DAYS = 7
KIND = "report"


def _classify(rate: float, answers: int, wrong: int) -> str:
    if answers == 0:
        return "learning"
    if answers >= 2 and rate >= 0.8:
        return "mastered"
    if wrong >= 1 and rate < 0.5:
        return "weak"
    return "learning"


def get_latest_report() -> dict:
    """读取最近一次生成的报告快照（不触发 LLM），无历史则 data 为 None。"""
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


def generate_report() -> dict:
    """重新聚合数据并调用 LLM 生成报告，落库为最新快照。"""
    data = _compute_report()
    db = SessionLocal()
    try:
        snap = Snapshot(kind=KIND, data=data)
        db.add(snap)
        db.commit()
        db.refresh(snap)
        return {"data": data, "generated_at": snap.created_at.isoformat()}
    finally:
        db.close()


def get_report() -> dict:
    """兼容简报等内部调用：优先返回历史快照，无历史时即时计算。"""
    latest = get_latest_report()
    if latest["data"] is not None:
        return latest["data"]
    return _compute_report()


def _compute_report() -> dict:
    db = SessionLocal()
    try:
        total_questions = db.query(Question).count()
        total_answers = db.query(AnswerEvent).count()
        total_correct = (
            db.query(AnswerEvent).filter(AnswerEvent.is_correct.is_(True)).count()
        )
        correct_rate = total_correct / total_answers if total_answers else 0.0

        # 近 7 天趋势
        today = datetime.utcnow().date()
        trend = []
        for offset in range(TREND_DAYS - 1, -1, -1):
            day = today - timedelta(days=offset)
            start = datetime(day.year, day.month, day.day)
            end = start + timedelta(days=1)
            total = (
                db.query(AnswerEvent)
                .filter(AnswerEvent.created_at >= start, AnswerEvent.created_at < end)
                .count()
            )
            correct = (
                db.query(AnswerEvent)
                .filter(
                    AnswerEvent.created_at >= start,
                    AnswerEvent.created_at < end,
                    AnswerEvent.is_correct.is_(True),
                )
                .count()
            )
            trend.append({"date": day.isoformat(), "total": total, "correct": correct})

        topics = {t.id: t.name for t in db.query(Topic).all()}

        # 掌握度（按主题）与薄弱点
        topic_stat: dict = {}
        weak_list = []
        mastered = learning = weak = 0

        for card in db.query(ReviewCard).all():
            q = card.question
            if q is None:
                continue
            answers = card.correct_count + card.wrong_count
            rate = card.correct_count / answers if answers else 0.0
            grade = _classify(rate, answers, card.wrong_count)
            if grade == "mastered":
                mastered += 1
            elif grade == "weak":
                weak += 1
            else:
                learning += 1

            topic_id = q.topic_id or 0
            s = topic_stat.setdefault(
                topic_id, {"questions": 0, "answers": 0, "correct": 0}
            )
            s["questions"] += 1
            s["answers"] += answers
            s["correct"] += card.correct_count

            if card.wrong_count >= 1 and rate < 0.7:
                weak_list.append(
                    {
                        "question_id": q.id,
                        "stem": q.stem,
                        "topic": topics.get(q.topic_id, "未分类") if q.topic_id else "未分类",
                        "correct_rate": rate,
                        "wrong_count": card.wrong_count,
                    }
                )

        mastery = []
        for topic_id, s in topic_stat.items():
            mastery.append(
                {
                    "topic_id": topic_id,
                    "topic": topics.get(topic_id, "未分类") if topic_id else "未分类",
                    "questions": s["questions"],
                    "answers": s["answers"],
                    "correct_rate": s["correct"] / s["answers"] if s["answers"] else 0.0,
                }
            )

        weak_list.sort(key=lambda x: (x["correct_rate"], -x["wrong_count"]))
        weak_points = weak_list[:5]

        summary = _summarize(
            total_questions, total_answers, correct_rate, mastered, learning, weak,
            trend, weak_points,
        )

        return {
            "summary": summary,
            "stats": {
                "total_questions": total_questions,
                "total_answers": total_answers,
                "correct_rate": correct_rate,
                "mastered": mastered,
                "learning": learning,
                "weak": weak,
            },
            "trend": trend,
            "mastery": mastery,
            "weak_points": weak_points,
        }
    finally:
        db.close()


def _summarize(
    total_questions, total_answers, correct_rate, mastered, learning, weak,
    trend, weak_points,
) -> str:
    if total_answers == 0:
        return "还没有答题记录。去「复习」页完成一次答题，报告会自动生成基于真实数据的结论。"

    trend_desc = "；".join(
        f"{t['date'][5:]} {t['correct']}/{t['total']}" for t in trend if t["total"]
    )
    weak_desc = "；".join(f"{w['stem'][:24]}（错{w['wrong_count']}次）" for w in weak_points[:3])

    prompt = (
        "你是一名学习教练。根据以下学习数据，用简洁中文写一段 3~5 句的学习报告结论，"
        "客观指出整体表现、近期趋势、薄弱点，并给出 1 条可执行建议。"
        "要结合具体数字，不要模板化套话。\n\n"
        f"题目总数 {total_questions}，累计答题 {total_answers}，总正确率 {correct_rate:.0%}；"
        f"掌握 {mastered} 题、学习中 {learning} 题、薄弱 {weak} 题。\n"
        f"近 7 天趋势：{trend_desc or '无'}\n"
        f"薄弱点：{weak_desc or '无'}\n"
    )
    return chat([{"role": "user", "content": prompt}], temperature=0.4)
