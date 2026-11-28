from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..models import Material
from ..parsing import extract_text
from ..rag import index_material
from ..schemas import MaterialOut

router = APIRouter(prefix="/api/materials", tags=["materials"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("", response_model=MaterialOut)
async def upload_material(
    topic_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    text = extract_text(file.filename, content)

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    material = Material(topic_id=topic_id, filename=file.filename, type=ext)
    db.add(material)
    db.commit()
    db.refresh(material)

    index_material(material.id, text)
    return material


@router.get("", response_model=list[MaterialOut])
def list_materials(db: Session = Depends(get_db)):
    return db.query(Material).all()
