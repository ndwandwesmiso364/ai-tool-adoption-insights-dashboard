from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""


class SentimentLabel(str, Enum):
    positive = "Positive"
    neutral = "Neutral"
    negative = "Negative"


class UsageLog(Base):
    """AI tool usage log captured from internal users."""

    __tablename__ = "usage_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tool_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    task: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[SentimentLabel] = mapped_column(
        SqlEnum(
            SentimentLabel,
            values_callable=lambda labels: [label.value for label in labels],
            native_enum=False,
            length=16,
        ),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

