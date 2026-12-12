from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Architecture(Base):
    __tablename__ = "architectures"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    summary: Mapped[str] = mapped_column(Text)
    pros: Mapped[list[str]] = mapped_column(JSON, default=list)
    cons: Mapped[list[str]] = mapped_column(JSON, default=list)
    best_for: Mapped[list[str]] = mapped_column(JSON, default=list)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    ratings: Mapped[list["Rating"]] = relationship(
        back_populates="architecture", cascade="all, delete-orphan"
    )


class Criterion(Base):
    __tablename__ = "criteria"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    higher_is_better: Mapped[bool] = mapped_column(Boolean, default=True)
    default_weight: Mapped[int] = mapped_column(Integer, default=5)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Rating(Base):
    """Baseline (library) rating of an architecture on one criterion."""

    __tablename__ = "ratings"

    architecture_key: Mapped[str] = mapped_column(
        ForeignKey("architectures.key", ondelete="CASCADE"), primary_key=True
    )
    criterion_key: Mapped[str] = mapped_column(
        ForeignKey("criteria.key", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(Text, default="")

    architecture: Mapped[Architecture] = relationship(back_populates="ratings")


class Analysis(Base):
    """A saved decision: options under consideration, weights, and the outcome."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    context: Mapped[str] = mapped_column(Text, default="")
    chosen_architecture: Mapped[str | None] = mapped_column(
        ForeignKey("architectures.key"), nullable=True
    )
    decision_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    options: Mapped[list["AnalysisOption"]] = relationship(
        cascade="all, delete-orphan", order_by="AnalysisOption.position"
    )
    weights: Mapped[list["AnalysisWeight"]] = relationship(cascade="all, delete-orphan")
    overrides: Mapped[list["RatingOverride"]] = relationship(cascade="all, delete-orphan")


class AnalysisOption(Base):
    __tablename__ = "analysis_options"

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    architecture_key: Mapped[str] = mapped_column(
        ForeignKey("architectures.key"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)


class AnalysisWeight(Base):
    __tablename__ = "analysis_weights"

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    criterion_key: Mapped[str] = mapped_column(ForeignKey("criteria.key"), primary_key=True)
    weight: Mapped[int] = mapped_column(Integer)


class RatingOverride(Base):
    """A per-analysis replacement for a library rating."""

    __tablename__ = "rating_overrides"

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    architecture_key: Mapped[str] = mapped_column(
        ForeignKey("architectures.key"), primary_key=True
    )
    criterion_key: Mapped[str] = mapped_column(ForeignKey("criteria.key"), primary_key=True)
    score: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(Text, default="")
