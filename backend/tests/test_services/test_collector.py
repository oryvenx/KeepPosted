from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post
from src.services.collector import collect_posts
from tests.fakes import fake_hacker_news


@pytest.mark.asyncio
async def test_collect_posts_saves_stories(async_session: AsyncSession) -> None:
    client = fake_hacker_news(
        {
            "topstories.json": [1],
            "item/1.json": {"id": 1, "type": "story", "title": "Xyz", "time": 1700000000},
        }
    )

    assert await collect_posts(async_session, client) == 1

    await async_session.rollback()  # only committed data is left after this
    assert (await async_session.scalars(select(Post.title))).all() == ["Xyz"]
