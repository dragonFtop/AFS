from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..hotspot_service import fetch_all, list_items
from ..models import HotspotItem, TrackedSource
from ..schemas import HotspotItemOut, SourceCreate, SourceOut

router = APIRouter(prefix="/api/sources", tags=["sources"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    return db.query(TrackedSource).order_by(TrackedSource.created_at.desc()).all()


@router.post("", response_model=SourceOut)
def add_source(payload: SourceCreate, db: Session = Depends(get_db)):
    if payload.kind not in ("keyword", "rss"):
        raise HTTPException(status_code=400, detail="kind 只能是 keyword 或 rss")
    src = TrackedSource(kind=payload.kind, value=payload.value.strip())
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.delete("/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db)):
    src = db.query(TrackedSource).filter(TrackedSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="源不存在")
    db.query(HotspotItem).filter(HotspotItem.source_id == source_id).delete()
    db.delete(src)
    db.commit()
    return {"ok": True}


@router.get("/items", response_model=list[HotspotItemOut])
def get_items(db: Session = Depends(get_db)):
    return list_items()


@router.post("/fetch")
def fetch():
    return {"fetched": fetch_all()}
