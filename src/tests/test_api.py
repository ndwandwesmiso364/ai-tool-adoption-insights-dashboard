import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["OPENAI_API_KEY"] = ""
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["RATE_LIMIT"] = "1000/minute"

from src.api.api import app  # noqa: E402
from src.api.database import engine, init_db  # noqa: E402
from src.models.models import Base  # noqa: E402


@pytest.fixture(autouse=True)
async def reset_database() -> AsyncIterator[None]:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await init_db()
    yield
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as async_client:
        yield async_client


@pytest.mark.asyncio
async def test_create_read_and_list_usage_log(client: AsyncClient) -> None:
    create_response = await client.post(
        "/api/logs",
        json={
            "tool_name": "ChatGPT",
            "task": "Generated test ideas",
            "duration_min": 25,
            "rating": 5,
            "feedback": "Very helpful and productive for brainstorming.",
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["sentiment"] == "Positive"

    read_response = await client.get(f"/api/logs/{created['id']}")
    list_response = await client.get("/api/logs")

    assert read_response.status_code == 200
    assert read_response.json()["tool_name"] == "ChatGPT"
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


@pytest.mark.asyncio
async def test_analytics_summary_and_csv_export(client: AsyncClient) -> None:
    await client.post(
        "/api/logs",
        json={
            "tool_name": "Copilot",
            "task": "Completed boilerplate",
            "duration_min": 40,
            "rating": 4,
            "feedback": "Useful for repetitive code.",
        },
    )

    analytics_response = await client.get("/api/analytics")
    summary_response = await client.get("/api/summary")
    export_response = await client.get("/api/export.csv")

    assert analytics_response.status_code == 200
    analytics = analytics_response.json()
    assert analytics["metrics"]["total_logs"] == 1
    assert analytics["avg_ratings_by_tool"][0]["tool_name"] == "Copilot"
    assert summary_response.status_code == 200
    assert "usage logs" in summary_response.json()["summary"]
    assert export_response.status_code == 200
    assert "Copilot" in export_response.text
    assert "sentiment" in export_response.text


@pytest.mark.asyncio
async def test_update_and_delete_usage_log(client: AsyncClient) -> None:
    create_response = await client.post(
        "/api/logs",
        json={
            "tool_name": "Claude",
            "task": "Reviewed user story",
            "duration_min": 15,
            "rating": 3,
            "feedback": "Clear but needed checking.",
        },
    )
    log_id = create_response.json()["id"]

    update_response = await client.put(
        f"/api/logs/{log_id}",
        json={
            "rating": 2,
            "feedback": "Slow and confusing for this workflow.",
        },
    )
    delete_response = await client.delete(f"/api/logs/{log_id}")
    missing_response = await client.get(f"/api/logs/{log_id}")

    assert update_response.status_code == 200
    assert update_response.json()["rating"] == 2
    assert update_response.json()["sentiment"] == "Negative"
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404

