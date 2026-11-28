from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..llm import chat
from ..models import Note
from ..schemas import NoteGenerate, NoteOut

router = APIRouter(prefix="/api/notes", tags=["notes"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/generate", response_model=NoteOut)
def generate_note(payload: NoteGenerate, db: Session = Depends(get_db)):
    prompt = (
        "请将以下对话整理成简洁的 Markdown 笔记，保留要点，去除口语化表达，"
        "使用合适的标题和列表结构。\n\n" + payload.conversation
    )
    content = chat([{"role": "user", "content": prompt}])
    note = Note(title=payload.title or "未命名笔记", content=content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("", response_model=list[NoteOut])
def list_notes(db: Session = Depends(get_db)):
    return db.query(Note).order_by(Note.created_at.desc()).all()


@router.get("/export/{note_id}", response_class=PlainTextResponse)
def export_note(note_id: int, db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    return note.content
