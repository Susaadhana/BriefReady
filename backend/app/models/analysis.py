from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, LongText
from app.models.project import utcnow


class Analysis(Base):
    __tablename__ = "project_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_name: Mapped[str] = mapped_column(String(200), nullable=False)
    original_request: Mapped[str] = mapped_column(LongText, nullable=False)
    missing_fields: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="analyses")  # noqa: F821
    requirements: Mapped[list["RequirementRecord"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan",
        order_by="RequirementRecord.position",
    )
    conflicts: Mapped[list["ConflictRecord"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan",
        order_by="ConflictRecord.position",
    )
    questions: Mapped[list["QuestionRecord"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan",
        order_by="QuestionRecord.position",
    )


class RequirementRecord(Base):
    __tablename__ = "requirements"
    __table_args__ = (
        CheckConstraint("status IN ('confirmed','unclear','missing')", name="ck_requirement_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("project_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    client_id: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)

    analysis: Mapped[Analysis] = relationship(back_populates="requirements")


class ConflictRecord(Base):
    __tablename__ = "conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("project_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    client_id: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    statement1: Mapped[str] = mapped_column(Text, nullable=False)
    statement2: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    analysis: Mapped[Analysis] = relationship(back_populates="conflicts")


class QuestionRecord(Base):
    __tablename__ = "client_questions"
    __table_args__ = (
        CheckConstraint("priority IN ('high','medium','low')", name="ck_question_priority"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("project_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    client_id: Mapped[str] = mapped_column(String(50), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(10), nullable=False)

    analysis: Mapped[Analysis] = relationship(back_populates="questions")
