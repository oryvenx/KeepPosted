from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post, Topic
from src.services.grouper import group_new_posts


def vector(similarity: float) -> list[float]:
    """Build a vector whose similarity to vector(1) is exactly the given number."""
    return [similarity, (1 - similarity**2) ** 0.5] + [0.0] * 382


VECTORS = {"base": vector(1), "close": vector(0.70), "far": vector(0.60)}


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch: pytest.MonkeyPatch) -> None:
    def embed(texts: list[str]) -> list[list[float]]:
        return [VECTORS[text] for text in texts]

    monkeypatch.setattr("src.services.grouper.embed_texts", embed)


async def add_post(session: AsyncSession, title: str, days_old: int = 0) -> None:
    session.add(
        Post(
            source="hacker_news",
            external_id=title,
            title=title,
            url="https://xyz.dev",
            text="",
            score=1,
            comment_count=0,
            created_at=datetime.now(timezone.utc) - timedelta(days=days_old),
        )
    )
    await session.commit()


async def topic_of(session: AsyncSession, title: str) -> int:
    topic_id = await session.scalar(select(Post.topic_id).where(Post.title == title))
    assert topic_id is not None
    return topic_id


@pytest.mark.asyncio
async def test_similar_posts_in_one_run_share_a_topic(async_session: AsyncSession) -> None:
    await add_post(async_session, "base")
    await add_post(async_session, "close")

    assert await group_new_posts(async_session) == 2

    await async_session.rollback()  # only committed data is left after this
    assert await topic_of(async_session, "base") == await topic_of(async_session, "close")


@pytest.mark.asyncio
async def test_different_post_starts_a_new_topic(async_session: AsyncSession) -> None:
    await add_post(async_session, "base")
    await add_post(async_session, "far")

    await group_new_posts(async_session)

    assert await topic_of(async_session, "base") != await topic_of(async_session, "far")


@pytest.mark.asyncio
async def test_topics_older_than_7_days_are_ignored(async_session: AsyncSession) -> None:
    await add_post(async_session, "base", days_old=8)
    await add_post(async_session, "close")

    await group_new_posts(async_session)

    assert await topic_of(async_session, "base") != await topic_of(async_session, "close")


@pytest.mark.asyncio
async def test_running_again_changes_nothing(async_session: AsyncSession) -> None:
    await add_post(async_session, "base")
    await group_new_posts(async_session)
    first_topic = await topic_of(async_session, "base")

    assert await group_new_posts(async_session) == 0

    assert await topic_of(async_session, "base") == first_topic
    assert await async_session.scalar(select(func.count()).select_from(Topic)) == 1


@pytest.mark.asyncio
async def test_hacker_news_label_is_ignored(async_session: AsyncSession) -> None:
    # The fake embeddings only know "base" and "far", so this fails if a label is left in.
    await add_post(async_session, "Ask HN: base")
    await add_post(async_session, "Show HN: far")

    assert await group_new_posts(async_session) == 2
