import logging

from openai import AsyncOpenAI
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.config import Settings, get_settings
from src.models.models import SentimentLabel, UsageLog
from src.api.schemas import (
    AnalyticsResponse,
    MetricSummary,
    SentimentPoint,
    ToolRatingPoint,
    TrendPoint,
)

logger = logging.getLogger(__name__)


class SentimentAnalysisError(RuntimeError):
    """Raised when required AI sentiment analysis cannot complete."""


def _normalize_sentiment(raw_value: str) -> SentimentLabel:
    cleaned = raw_value.strip().lower()
    if "positive" in cleaned:
        return SentimentLabel.positive
    if "negative" in cleaned:
        return SentimentLabel.negative
    if "neutral" in cleaned:
        return SentimentLabel.neutral
    logger.warning("Unexpected sentiment label from provider: %s", raw_value)
    return SentimentLabel.neutral


def _local_sentiment_fallback(feedback: str) -> SentimentLabel:
    lowered = feedback.lower()
    positive_terms = {
        "clear",
        "excellent",
        "fast",
        "great",
        "helpful",
        "love",
        "productive",
        "saved",
        "useful",
    }
    negative_terms = {
        "bad",
        "blocked",
        "confusing",
        "failed",
        "frustrating",
        "poor",
        "slow",
        "unhelpful",
        "wrong",
    }
    positive_score = sum(term in lowered for term in positive_terms)
    negative_score = sum(term in lowered for term in negative_terms)

    if positive_score > negative_score:
        return SentimentLabel.positive
    if negative_score > positive_score:
        return SentimentLabel.negative
    return SentimentLabel.neutral


def _provider_client(settings: Settings) -> tuple[AsyncOpenAI | None, str | None]:
    """Return the preferred OpenAI-compatible client and model."""

    if settings.openai_api_key:
        return AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.request_timeout_seconds,
        ), settings.openai_model

    if settings.openrouter_api_key:
        return AsyncOpenAI(
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            timeout=settings.request_timeout_seconds,
            default_headers={
                "HTTP-Referer": settings.openrouter_site_url,
                "X-OpenRouter-Title": settings.openrouter_app_name,
            },
        ), settings.openrouter_model

    return None, None


async def sentiment_analysis(
    feedback: str,
    settings: Settings | None = None,
) -> SentimentLabel:
    """Classify feedback as Positive, Neutral, or Negative.

    Provider order is OpenAI first, OpenRouter second, and a deterministic local
    fallback last so demos and tests can run without paid credentials.
    """

    active_settings = settings or get_settings()
    client, model = _provider_client(active_settings)
    if client is None or model is None:
        return _local_sentiment_fallback(feedback)

    prompt = f"Classify sentiment: {feedback}"
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Return exactly one sentiment label: "
                        "Positive, Neutral, or Negative."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=8,
        )
    except Exception as exc:
        logger.exception("AI sentiment provider failed.")
        if active_settings.require_ai_sentiment:
            raise SentimentAnalysisError("AI sentiment analysis failed.") from exc
        return _local_sentiment_fallback(feedback)

    content = response.choices[0].message.content or ""
    return _normalize_sentiment(content)


async def build_analytics(session: AsyncSession) -> AnalyticsResponse:
    """Build dashboard metrics and chart-ready aggregates."""

    total_logs = await session.scalar(select(func.count(UsageLog.id))) or 0
    avg_rating = await session.scalar(select(func.avg(UsageLog.rating))) or 0
    avg_duration = await session.scalar(select(func.avg(UsageLog.duration_min))) or 0

    day_expr = func.date(UsageLog.created_at)
    trend_rows = await session.execute(
        select(
            day_expr.label("date"),
            func.count(UsageLog.id).label("count"),
            func.coalesce(func.sum(UsageLog.duration_min), 0).label(
                "total_duration_min"
            ),
        )
        .group_by(day_expr)
        .order_by(day_expr)
    )
    rating_rows = await session.execute(
        select(
            UsageLog.tool_name,
            func.avg(UsageLog.rating).label("avg_rating"),
            func.count(UsageLog.id).label("log_count"),
        )
        .group_by(UsageLog.tool_name)
        .order_by(desc("avg_rating"))
    )
    sentiment_rows = await session.execute(
        select(UsageLog.sentiment, func.count(UsageLog.id).label("count"))
        .group_by(UsageLog.sentiment)
        .order_by(UsageLog.sentiment)
    )

    sentiment_counts = {row.sentiment: row.count for row in sentiment_rows}
    return AnalyticsResponse(
        metrics=MetricSummary(
            total_logs=total_logs,
            avg_rating=round(float(avg_rating), 2),
            avg_duration_min=round(float(avg_duration), 2),
        ),
        usage_trend=[
            TrendPoint(
                date=str(row.date),
                count=row.count,
                total_duration_min=row.total_duration_min,
            )
            for row in trend_rows
        ],
        avg_ratings_by_tool=[
            ToolRatingPoint(
                tool_name=row.tool_name,
                avg_rating=round(float(row.avg_rating), 2),
                log_count=row.log_count,
            )
            for row in rating_rows
        ],
        sentiment_breakdown=[
            SentimentPoint(sentiment=label, count=sentiment_counts.get(label, 0))
            for label in SentimentLabel
        ],
    )


async def generate_adoption_summary(
    session: AsyncSession,
    analytics: AnalyticsResponse,
    settings: Settings | None = None,
) -> str:
    """Generate a concise AI adoption summary with provider fallback."""

    active_settings = settings or get_settings()
    client, model = _provider_client(active_settings)
    recent_result = await session.execute(
        select(UsageLog).order_by(desc(UsageLog.created_at)).limit(25)
    )
    recent_logs = list(recent_result.scalars().all())

    if client is None or model is None:
        return _local_summary(analytics)

    recent_lines = [
        (
            f"- Tool={log.tool_name}; task={log.task}; rating={log.rating}; "
            f"duration_min={log.duration_min}; sentiment={log.sentiment.value}"
        )
        for log in recent_logs
    ]
    prompt = (
        "Summarize AI tool adoption in 3 short bullets. Include one risk or "
        "coaching opportunity if visible.\n\n"
        f"Metrics: {analytics.metrics.model_dump()}\n"
        f"Sentiment: {[point.model_dump() for point in analytics.sentiment_breakdown]}\n"
        f"Average ratings by tool: "
        f"{[point.model_dump() for point in analytics.avg_ratings_by_tool]}\n"
        f"Recent logs:\n{chr(10).join(recent_lines)}"
    )

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an internal AI adoption analyst. Write concise, "
                        "practical rollout insights for engineering leaders."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=180,
        )
    except Exception:
        logger.exception("AI adoption summary provider failed.")
        return _local_summary(analytics)

    content = response.choices[0].message.content
    return content.strip() if content else _local_summary(analytics)


def _local_summary(analytics: AnalyticsResponse) -> str:
    metrics = analytics.metrics
    if metrics.total_logs == 0:
        return (
            "No AI usage has been logged yet. Once teams begin submitting logs, "
            "this summary will highlight adoption patterns, satisfaction, and "
            "coaching opportunities."
        )

    best_tool = (
        analytics.avg_ratings_by_tool[0].tool_name
        if analytics.avg_ratings_by_tool
        else "the logged tools"
    )
    sentiment_lookup = {
        point.sentiment.value: point.count for point in analytics.sentiment_breakdown
    }
    positive = sentiment_lookup.get("Positive", 0)
    negative = sentiment_lookup.get("Negative", 0)

    if negative > positive:
        tone = "Feedback is cautious, so rollout support should focus on blockers."
    elif positive > negative:
        tone = "Feedback is positive, suggesting practical value is emerging."
    else:
        tone = "Feedback is mixed, so enablement should target clearer use cases."

    return (
        f"{metrics.total_logs} usage logs have been captured with an average "
        f"rating of {metrics.avg_rating:.2f}/5. {best_tool} is currently the "
        f"strongest-rated tool. {tone}"
    )

