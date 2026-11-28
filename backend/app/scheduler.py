"""APScheduler 定时任务：每日简报。"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .db import SessionLocal
from .models import Setting

scheduler = BackgroundScheduler(timezone="Asia/Shanghai")


def _daily_brief_job():
    from .brief_service import send_daily_brief

    try:
        send_daily_brief()
    except Exception:
        # 简报失败不应中断调度器
        pass


def _read_brief_time() -> tuple[int, int]:
    db = SessionLocal()
    try:
        row = db.query(Setting).filter(Setting.key == "user_settings").first()
        time_str = (row.value or {}).get("daily_brief_time", "09:00") if row else "09:00"
    finally:
        db.close()
    try:
        h, m = time_str.split(":")
        return int(h), int(m)
    except Exception:
        return 9, 0


def start_scheduler():
    hour, minute = _read_brief_time()
    scheduler.add_job(_daily_brief_job, CronTrigger(hour=hour, minute=minute))
    scheduler.start()


def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
