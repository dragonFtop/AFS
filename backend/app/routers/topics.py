from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..models import Topic
from ..schemas import TopicCreate, TopicOut

router = APIRouter(prefix="/api/topics", tags=["topics"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("", response_model=TopicOut)
def create_topic(payload: TopicCreate, db: Session = Depends(get_db)):
    topic = Topic(name=payload.name)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.get("", response_model=list[TopicOut])
def list_topics(db: Session = Depends(get_db)):
    return db.query(Topic).all()
