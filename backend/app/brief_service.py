"""阶段 3 每日简报：聚合 5 板块 + HTML 渲染 + SMTP 发送。"""
from datetime import datetime

from . import config
from .db import SessionLocal
from .models import ReviewCard, Setting
from .plan_service import get_plan
from .report_service import get_report

DEFAULT_SECTIONS = {
    "review": True,
    "quiz": True,
    "report": True,
    "plan": True,
    "hotspot": True,
}

SECTION_TITLES = {
    "review": "复习提醒",
    "quiz": "今日习题",
    "report": "学习报告",
    "plan": "学习规划",
    "hotspot": "热点创意",
}


def _read_user_settings(db) -> dict:
    row = db.query(Setting).filter(Setting.key == "user_settings").first()
    return row.value if row else {}


def _due_questions(db) -> list[str]:
    now = datetime.utcnow()
    cards = (
        db.query(ReviewCard)
        .filter(ReviewCard.due_at <= now)
        .order_by(ReviewCard.due_at.asc())
        .all()
    )
    return [c.question.stem for c in cards if c.question]


def get_briefing() -> dict:
    db = SessionLocal()
    try:
        user = _read_user_settings(db)
        sections_enabled = user.get("sections", DEFAULT_SECTIONS)
        due = _due_questions(db)

        sections = []

        if sections_enabled.get("review", True):
            sections.append(
                {
                    "key": "review",
                    "title": SECTION_TITLES["review"],
                    "content": f"今日待复习 {len(due)} 题，去「复习」页开始吧。",
                }
            )

        if sections_enabled.get("quiz", True):
            content = "\n".join(f"· {s}" for s in due[:5]) if due else "今日暂无待复习习题。"
            sections.append({"key": "quiz", "title": SECTION_TITLES["quiz"], "content": content})

        if sections_enabled.get("report", True):
            sections.append(
                {"key": "report", "title": SECTION_TITLES["report"], "content": get_report()["summary"]}
            )

        if sections_enabled.get("plan", True):
            sections.append(
                {"key": "plan", "title": SECTION_TITLES["plan"], "content": get_plan()["summary"]}
            )

        if sections_enabled.get("hotspot", True):
            from .hotspot_service import list_items as list_hotspots

            items = list_hotspots(limit=3)
            if items:
                content = "\n".join(f"· {it.title}：{it.summary}" for it in items)
            else:
                content = "暂无热点，去「追踪」页添加关键词或 RSS 源。"
            sections.append(
                {"key": "hotspot", "title": SECTION_TITLES["hotspot"], "content": content}
            )

        return {"date": datetime.utcnow().date().isoformat(), "sections": sections}
    finally:
        db.close()


def render_html(briefing: dict) -> str:
    blocks = []
    for s in briefing["sections"]:
        content = (s["content"] or "").replace("\n", "<br/>")
        blocks.append(f'<h3 style="color:#2B5CE6">{s["title"]}</h3><p>{content}</p>')
    body = "".join(blocks)
    return (
        '<div style="font-family:-apple-system,Segoe UI,PingFang SC,sans-serif;'
        'color:#1F2329;line-height:1.7">'
        f'<h2 style="margin:0 0 8px">AFS · 每日简报</h2>'
        f'<p style="color:#6B7280;font-size:13px">{briefing["date"]}</p>{body}</div>'
    )


def send_daily_brief() -> dict:
    """生成简报并发送到用户邮箱；未配置 SMTP/邮箱时返回 skipped。"""
    db = SessionLocal()
    try:
        user = _read_user_settings(db)
        email = user.get("email", "")
    finally:
        db.close()

    if not email:
        return {"status": "skipped", "reason": "未设置接收邮箱"}

    briefing = get_briefing()
    html = render_html(briefing)

    from .mailer import send_email

    send_email(email, f"AFS 每日简报 · {briefing['date']}", html)
    return {"status": "sent", "email": email}
