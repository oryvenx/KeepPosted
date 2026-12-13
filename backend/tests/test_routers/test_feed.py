from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx2
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post, Topic

KEY = {"X-API-Key": "test-key"}


async def add_topic(
    session: AsyncSession, title: str | None, posts: list[tuple[int, int]]
) -> None:
    """Add a topic. Each post is (score, days old). No title means no summary yet."""
    topic = Topic(title=title, what_it_is="what", why_people_talk="why")
    session.add(topic)
    await session.flush()
    for score, days_old in posts:
        session.add(
            Post(
                source="hacker_news",
                external_id=f"{topic.id}-{score}",
                title="Xyz",
                url=f"https://xyz.dev/{score}",
                text="",
                score=score,
                comment_count=0,
                created_at=datetime.now(timezone.utc) - timedelta(days=days_old),
                topic_id=topic.id,
            )
        )
    await session.commit()
    session.expunge_all()  # so the API loads everything from the database, like in real life


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": "clé".encode()}])
async def test_feed_needs_the_right_key(
    async_client: httpx2.AsyncClient, headers: dict[str, str | bytes]
) -> None:
    raw_headers = [
        (name.encode(), value if isinstance(value, bytes) else value.encode())
        for name, value in headers.items()
    ]
    response = await async_client.get("/feed", headers=raw_headers)

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_feed_is_empty_before_the_first_run(async_client: httpx2.AsyncClient) -> None:
    response = await async_client.get("/feed", headers=KEY)

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_feed_shows_recent_summarized_topics_newest_first(
    async_client: httpx2.AsyncClient, async_session: AsyncSession
) -> None:
    # Arrange
    await add_topic(async_session, "older", [(100, 2)])
    await add_topic(async_session, "newer", [(150, 3), (300, 1)])
    await add_topic(async_session, "too old", [(900, 8)])
    await add_topic(async_session, None, [(500, 0)])

    # Act
    feed = (await async_client.get("/feed", headers=KEY)).json()

    # Assert
    assert [topic["title"] for topic in feed] == ["newer", "older"]
    assert set(feed[0]) == {
        "id",
        "title",
        "what_it_is",
        "why_people_talk",
        "url",
        "sources",
        "latest_post_at",
    }
    assert feed[0]["url"] == "https://xyz.dev/300"
    assert feed[0]["sources"] == ["hacker_news"]
    newest = datetime.fromisoformat(feed[0]["latest_post_at"])
    assert timedelta(days=1) <= datetime.now(timezone.utc) - newest < timedelta(days=1, minutes=1)
