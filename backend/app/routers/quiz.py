from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..quiz_service import (
    generate_questions,
    get_review_queue,
    list_questions,
    submit_answer,
)
from ..schemas import (
    AnswerRequest,
    AnswerResultOut,
    GenerateQuizRequest,
    QuestionOut,
    ReviewItemOut,
)

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/generate", response_model=list[QuestionOut])
def generate(payload: GenerateQuizRequest):
    try:
        return generate_questions(payload.topic_id, payload.material_id, payload.count)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/questions", response_model=list[QuestionOut])
def questions(db: Session = Depends(get_db)):
    return list_questions()


@router.get("/review", response_model=list[ReviewItemOut])
def review():
    return get_review_queue()


@router.post("/answer", response_model=AnswerResultOut)
def answer(payload: AnswerRequest):
    try:
        return submit_answer(payload.question_id, payload.answer)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
