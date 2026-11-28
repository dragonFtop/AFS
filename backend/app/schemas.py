"""Pydantic 请求/响应模型。"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class TopicCreate(BaseModel):
    name: str


class TopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    tags: list = []


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: int
    filename: str
    type: str
    status: str
    created_at: datetime


class ChatRequest(BaseModel):
    message: str
    topic_id: Optional[int] = None


class Source(BaseModel):
    chunk_id: int
    material_id: int
    filename: str
    text: str


class ChatResponse(BaseModel):
    answer: str
    need_retrieval: bool
    is_generic: bool
    sources: List[Source] = []


class NoteGenerate(BaseModel):
    conversation: str
    title: Optional[str] = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    created_at: datetime


class SettingsResponse(BaseModel):
    user: dict
    system: dict


class SettingsUpdate(BaseModel):
    user: dict = {}
    system: dict = {}


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str
    stem: str
    options: list = []
    answer: list = []
    explanation: str = ""
    topic_id: Optional[int] = None
    material_id: Optional[int] = None
    chunk_id: Optional[int] = None
    created_at: datetime


class ReviewStateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: int
    state: str
    repetitions: int
    interval: int
    ease_factor: float
    due_at: datetime
    correct_count: int
    wrong_count: int


class ReviewItemOut(BaseModel):
    question: QuestionOut
    state: ReviewStateOut


class GenerateQuizRequest(BaseModel):
    topic_id: Optional[int] = None
    material_id: Optional[int] = None
    count: int = 5


class AnswerRequest(BaseModel):
    question_id: int
    answer: list = []


class AnswerResultOut(BaseModel):
    correct: bool
    correct_answer: list
    explanation: str
    state: ReviewStateOut


class SourceCreate(BaseModel):
    kind: str
    value: str


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    value: str
    last_fetched_at: Optional[datetime] = None
    created_at: datetime


class HotspotItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    title: str
    link: str
    summary: str
    idea: str
    fetched_at: datetime
