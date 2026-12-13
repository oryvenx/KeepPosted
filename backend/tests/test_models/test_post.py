from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post, Topic


def make_post(external_id: str, embedding: list[float] | None = None) -> Post:
    return Post(
        source="hacker_news",
        external_id=external_id,
        title="Xyz",
        url="https://xyz.dev",
        text="",
        score=1,
        comment_count=0,
        created_at=datetime.now(timezone.utc),
        embedding=embedding,
    )


@pytest.mark.asyncio
async def test_same_post_cannot_be_saved_twice(async_session: AsyncSession) -> None:
    # Arrange
    async_session.add(make_post("1"))
    await async_session.commit()

    # Act and assert
    async_session.add(make_post("1"))
    with pytest.raises(IntegrityError):
        await async_session.commit()


@pytest.mark.asyncio
async def test_posts_can_be_compared_by_embedding(async_session: AsyncSession) -> None:
    # Arrange
    east = [1.0] + [0.0] * 383
    north = [0.0, 1.0] + [0.0] * 382
    async_session.add_all([make_post("east", east), make_post("north", north)])
    await async_session.commit()

    # Act
    distance = Post.embedding.cosine_distance(east)
    result = await async_session.execute(select(Post.external_id, distance).order_by(distance))

    # Assert
    assert [tuple(row) for row in result] == [("east", 0.0), ("north", 1.0)]


@pytest.mark.asyncio
async def test_each_test_starts_with_empty_tables(async_session: AsyncSession) -> None:
    # The tests above committed posts. The fixture must have undone that.
    assert await async_session.scalar(select(func.count()).select_from(Post)) == 0
    assert await async_session.scalar(select(func.count()).select_from(Topic)) == 0
