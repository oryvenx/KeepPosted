from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post, Topic
from src.repositories.posts import upsert_posts
from src.schemas.post import NewPost


def make_new_post(score: int = 10, comment_count: int = 2) -> NewPost:
    return NewPost(
        source="hacker_news",
        external_id="1",
        title="Xyz",
        url="https://xyz.dev",
        text="",
        score=score,
        comment_count=comment_count,
        created_at=datetime.now(timezone.utc),
    )


@pytest.mark.asyncio
async def test_upsert_updates_instead_of_duplicating(async_session: AsyncSession) -> None:
    await upsert_posts(async_session, [make_new_post()])
    await upsert_posts(async_session, [make_new_post(score=99, comment_count=50)])

    result = await async_session.execute(select(Post.score, Post.comment_count))
    assert [tuple(row) for row in result] == [(99, 50)]


@pytest.mark.asyncio
async def test_upsert_keeps_topic_and_embedding(async_session: AsyncSession) -> None:
    # Arrange: a post that the Grouper has already handled
    await upsert_posts(async_session, [make_new_post()])
    topic = Topic()
    async_session.add(topic)
    await async_session.flush()
    post = (await async_session.scalars(select(Post))).one()
    post.topic_id = topic.id
    post.embedding = [1.0] * 384
    await async_session.flush()

    # Act
    await upsert_posts(async_session, [make_new_post(score=99)])

    # Assert
    await async_session.refresh(post)
    assert post.score == 99
    assert post.topic_id == topic.id
    assert post.embedding is not None


@pytest.mark.asyncio
async def test_upsert_accepts_an_empty_list(async_session: AsyncSession) -> None:
    await upsert_posts(async_session, [])

    assert await async_session.scalar(select(func.count()).select_from(Post)) == 0
