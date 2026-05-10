from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.models.models import SentimentLabel

RequiredText120 = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]
RequiredText255 = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]
FeedbackText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
]


class UsageLogCreate(BaseModel):
    tool_name: RequiredText120
    task: RequiredText255
    duration_min: int = Field(gt=0, le=1440)
    rating: int = Field(ge=1, le=5)
    feedback: FeedbackText


class UsageLogUpdate(BaseModel):
    tool_name: RequiredText120 | None = None
    task: RequiredText255 | None = None
    duration_min: int | None = Field(default=None, gt=0, le=1440)
    rating: int | None = Field(default=None, ge=1, le=5)
    feedback: FeedbackText | None = None


class UsageLogRead(UsageLogCreate):
    id: int
    sentiment: SentimentLabel
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MetricSummary(BaseModel):
    total_logs: int
    avg_rating: float
    avg_duration_min: float


class TrendPoint(BaseModel):
    date: str
    count: int
    total_duration_min: int


class ToolRatingPoint(BaseModel):
    tool_name: str
    avg_rating: float
    log_count: int


class SentimentPoint(BaseModel):
    sentiment: SentimentLabel
    count: int


class AnalyticsResponse(BaseModel):
    metrics: MetricSummary
    usage_trend: list[TrendPoint]
    avg_ratings_by_tool: list[ToolRatingPoint]
    sentiment_breakdown: list[SentimentPoint]


class SummaryResponse(BaseModel):
    summary: str


class HealthResponse(BaseModel):
    status: str
    environment: str

