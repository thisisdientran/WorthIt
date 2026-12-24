from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("auth_issuer", "auth_subject", name="uq_users_auth_issuer_subject"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auth_issuer: Mapped[str] = mapped_column(String(512), nullable=False)
    auth_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    assessments: Mapped[list[Assessment]] = relationship(back_populates="user", foreign_keys="Assessment.user_id")


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("cnn_damage_score >= 0 AND cnn_damage_score <= 1", name="ck_assessments_cnn_score_range"),
        CheckConstraint("cnn_threshold >= 0 AND cnn_threshold <= 1", name="ck_assessments_cnn_threshold_range"),
        CheckConstraint("yolo_confidence_threshold >= 0 AND yolo_confidence_threshold <= 1", name="ck_assessments_yolo_threshold_range"),
        CheckConstraint("bounding_box_coverage >= 0 AND bounding_box_coverage <= 1", name="ck_assessments_coverage_range"),
        CheckConstraint("crack_count >= 0", name="ck_assessments_crack_count_nonnegative"),
        CheckConstraint("condition_grade IN ('Intact', 'Minor', 'Moderate', 'Severe', 'Uncertain')", name="ck_assessments_condition_grade"),
        UniqueConstraint("id", "user_id", name="uq_assessments_id_user"),
        Index("ix_assessments_user_created_at", "user_id", "created_at"),
        Index("ix_assessments_user_grade_created_at", "user_id", "condition_grade", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("public.users.id", ondelete="CASCADE"), nullable=True)
    image_storage_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    image_mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    image_width: Mapped[int] = mapped_column(Integer, nullable=False)
    image_height: Mapped[int] = mapped_column(Integer, nullable=False)
    cnn_damage_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    cnn_label: Mapped[str] = mapped_column(String(20), nullable=False)
    cnn_threshold: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    yolo_confidence_threshold: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    crack_count: Mapped[int] = mapped_column(Integer, nullable=False)
    bounding_box_coverage: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    condition_grade: Mapped[str] = mapped_column(String(20), nullable=False)
    bounding_boxes: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    yolo_model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    cnn_model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    inference_version: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user: Mapped[User | None] = relationship(back_populates="assessments", foreign_keys=[user_id])
    feedback: Mapped[list[Feedback]] = relationship(back_populates="assessment", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_feedback_rating_range"),
        ForeignKeyConstraint(
            ["assessment_id", "user_id"],
            ["public.assessments.id", "public.assessments.user_id"],
            ondelete="CASCADE",
            name="fk_feedback_assessment_owner",
        ),
        UniqueConstraint("assessment_id", "user_id", name="uq_feedback_assessment_user"),
        Index("ix_feedback_user_created_at", "user_id", "created_at"),
        Index("ix_feedback_assessment", "assessment_id"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    was_accurate: Mapped[bool | None] = mapped_column(nullable=True)
    comment: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    assessment: Mapped[Assessment] = relationship(back_populates="feedback", foreign_keys=[assessment_id, user_id])
