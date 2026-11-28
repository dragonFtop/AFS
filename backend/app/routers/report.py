from fastapi import APIRouter

from ..report_service import generate_report, get_latest_report

router = APIRouter(prefix="/api/report", tags=["report"])


@router.get("")
def latest_report():
    """页面加载：直接返回上次生成的历史报告（不触发 LLM）。"""
    return get_latest_report()


@router.post("/generate")
def regenerate_report():
    """点击按钮：重新聚合数据并生成最新报告。"""
    return generate_report()
