"""SQLAlchemy 数据模型（阶段 1：主题/资料/分块/笔记）。"""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from .db import Base


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    materials = relationship("Material", back_populates="topic", cascade="all, delete-orphan")


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"))
    filename = Column(String, nullable=False)
    type = Column(String, nullable=False)  # pdf/docx/txt/md
    status = Column(String, default="ready")  # parsing/ready/failed
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    topic = relationship("Topic", back_populates="materials")
    chunks = relationship("Chunk", back_populates="material", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(Integer, ForeignKey("materials.id"))
    chunk_index = Column(Integer)
    text = Column(Text)

    material = relationship("Material", back_populates="chunks")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, default="未命名笔记")
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(JSON)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Question(Base):
    """阶段 2：从知识库 chunk 生成的选择/判断题。"""

    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"))
    material_id = Column(Integer, ForeignKey("materials.id"))
    chunk_id = Column(Integer, ForeignKey("chunks.id"))
    type = Column(String, nullable=False)  # single / multiple / judge
    stem = Column(Text, nullable=False)
    options = Column(JSON, default=list)  # list[str]，判断题为 ["正确","错误"]
    answer = Column(JSON, default=list)  # list[str]，正确选项文本
    explanation = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    review = relationship("ReviewCard", back_populates="question", uselist=False, cascade="all, delete-orphan")


class ReviewCard(Base):
    """阶段 2：每道题的间隔重复（SM-2）调度状态。"""

    __tablename__ = "review_cards"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), unique=True)
    state = Column(String, default="new")  # new / learning / review / relearning
    repetitions = Column(Integer, default=0)
    interval = Column(Integer, default=0)  # 天数
    ease_factor = Column(Float, default=2.5)
    due_at = Column(DateTime, default=datetime.utcnow)
    last_review_at = Column(DateTime, nullable=True)
    correct_count = Column(Integer, default=0)
    wrong_count = Column(Integer, default=0)

    question = relationship("Question", back_populates="review")


class AnswerEvent(Base):
    """阶段 3：每次答题事件全量落库，用于学习报告的趋势统计。"""

    __tablename__ = "answer_events"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"))
    material_id = Column(Integer, ForeignKey("materials.id"))
    is_correct = Column(Boolean, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class TrackedSource(Base):
    """阶段 4：前沿追踪源（关键词或 RSS）。"""

    __tablename__ = "tracked_sources"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, nullable=False)  # keyword / rss
    value = Column(String, nullable=False)
    last_fetched_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class HotspotItem(Base):
    """阶段 4：抓取到的热点条目（摘要 + 创意），按 link 去重。"""

    __tablename__ = "hotspot_items"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("tracked_sources.id"))
    title = Column(String, nullable=False)
    link = Column(String, unique=True, nullable=False)
    summary = Column(Text, default="")
    idea = Column(Text, default="")
    fetched_at = Column(DateTime, default=datetime.utcnow)


class Snapshot(Base):
    """报告/规划生成结果快照：页面加载时直接展示上次生成的历史内容。"""

    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, nullable=False, index=True)  # report / plan
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
