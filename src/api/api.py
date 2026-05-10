import csv
import io
import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from slowapi import _rate_limit_exceeded_handler
from sqlalchemy import desc, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.config import get_settings
from src.api.database import close_db, get_session, init_db
from src.api.schemas import (
    AnalyticsResponse,
    HealthResponse,
    SummaryResponse,
    UsageLogCreate,
    UsageLogRead,
    UsageLogUpdate,
)
from src.models.models import UsageLog
from src.utils.utils import (
    SentimentAnalysisError,
    build_analytics,
    generate_adoption_summary,
    sentiment_analysis,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if settings.auto_create_tables:
        await init_db()
    yield
    await close_db()


app = FastAPI(
    title="AI Tool Adoption Insights API",
    description="REST API for logging and analyzing internal AI tool adoption.",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _get_usage_log_or_404(
    log_id: int,
    session: AsyncSession,
) -> UsageLog:
    usage_log = await session.get(UsageLog, log_id)
    if usage_log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usage log not found.",
        )
    return usage_log


@app.get("/health", response_model=HealthResponse)
@limiter.limit(settings.rate_limit)
async def health(request: Request) -> HealthResponse:
    return HealthResponse(status="ok", environment=settings.app_env)


@app.post(
    "/api/logs",
    response_model=UsageLogRead,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(settings.rate_limit)
async def create_usage_log(
    request: Request,
    payload: UsageLogCreate,
    session: AsyncSession = Depends(get_session),
) -> UsageLog:
    try:
        sentiment = await sentiment_analysis(payload.feedback, settings)
    except SentimentAnalysisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sentiment analysis is unavailable.",
        ) from exc

    usage_log = UsageLog(
        tool_name=payload.tool_name,
        task=payload.task,
        duration_min=payload.duration_min,
        rating=payload.rating,
        feedback=payload.feedback,
        sentiment=sentiment,
    )
    session.add(usage_log)

    try:
        await session.commit()
        await session.refresh(usage_log)
    except SQLAlchemyError as exc:
        await session.rollback()
        logger.exception("Failed to create usage log.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save usage log.",
        ) from exc

    return usage_log


@app.get("/api/logs", response_model=list[UsageLogRead])
@limiter.limit(settings.rate_limit)
async def list_usage_logs(
    request: Request,
    limit: int = 200,
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
) -> list[UsageLog]:
    bounded_limit = min(max(limit, 1), 1000)
    bounded_offset = max(offset, 0)
    result = await session.execute(
        select(UsageLog)
        .order_by(desc(UsageLog.created_at))
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(result.scalars().all())


@app.get("/api/logs/{log_id}", response_model=UsageLogRead)
@limiter.limit(settings.rate_limit)
async def get_usage_log(
    request: Request,
    log_id: int,
    session: AsyncSession = Depends(get_session),
) -> UsageLog:
    return await _get_usage_log_or_404(log_id, session)


@app.put("/api/logs/{log_id}", response_model=UsageLogRead)
@limiter.limit(settings.rate_limit)
async def update_usage_log(
    request: Request,
    log_id: int,
    payload: UsageLogUpdate,
    session: AsyncSession = Depends(get_session),
) -> UsageLog:
    usage_log = await _get_usage_log_or_404(log_id, session)
    update_data = payload.model_dump(exclude_unset=True)

    if "feedback" in update_data:
        try:
            usage_log.sentiment = await sentiment_analysis(
                update_data["feedback"],
                settings,
            )
        except SentimentAnalysisError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sentiment analysis is unavailable.",
            ) from exc

    for field, value in update_data.items():
        setattr(usage_log, field, value)

    try:
        await session.commit()
        await session.refresh(usage_log)
    except SQLAlchemyError as exc:
        await session.rollback()
        logger.exception("Failed to update usage log %s.", log_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update usage log.",
        ) from exc

    return usage_log


@app.delete("/api/logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.rate_limit)
async def delete_usage_log(
    request: Request,
    log_id: int,
    session: AsyncSession = Depends(get_session),
) -> Response:
    usage_log = await _get_usage_log_or_404(log_id, session)
    try:
        await session.delete(usage_log)
        await session.commit()
    except SQLAlchemyError as exc:
        await session.rollback()
        logger.exception("Failed to delete usage log %s.", log_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete usage log.",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/analytics", response_model=AnalyticsResponse)
@limiter.limit(settings.rate_limit)
async def analytics(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> AnalyticsResponse:
    return await build_analytics(session)


@app.get("/api/summary", response_model=SummaryResponse)
@limiter.limit(settings.rate_limit)
async def adoption_summary(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> SummaryResponse:
    analytics_payload = await build_analytics(session)
    summary = await generate_adoption_summary(session, analytics_payload, settings)
    return SummaryResponse(summary=summary)


@app.get("/api/export.csv")
@limiter.limit(settings.rate_limit)
async def export_csv(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    result = await session.execute(select(UsageLog).order_by(desc(UsageLog.created_at)))
    logs = result.scalars().all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "created_at",
            "tool_name",
            "task",
            "duration_min",
            "rating",
            "feedback",
            "sentiment",
        ]
    )
    for log in logs:
        writer.writerow(
            [
                log.id,
                log.created_at.isoformat(),
                log.tool_name,
                log.task,
                log.duration_min,
                log.rating,
                log.feedback,
                log.sentiment.value,
            ]
        )

    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="ai_usage_logs.csv"'},
    )

