from fastapi import APIRouter, HTTPException

from ..brief_service import get_briefing, send_daily_brief

router = APIRouter(prefix="/api/briefing", tags=["briefing"])


@router.get("/preview")
def preview():
    return get_briefing()


@router.post("/send")
def send():
    try:
        return send_daily_brief()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
