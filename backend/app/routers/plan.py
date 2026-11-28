from fastapi import APIRouter

from ..plan_service import generate_plan, get_latest_plan

router = APIRouter(prefix="/api/plan", tags=["plan"])


@router.get("")
def latest_plan():
    """页面加载：直接返回上次生成的历史规划（不触发 LLM）。"""
    return get_latest_plan()


@router.post("/generate")
def regenerate_plan():
    """点击按钮：重新分析并生成最新规划。"""
    return generate_plan()
