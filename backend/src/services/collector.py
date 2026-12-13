from __future__ import annotations

import httpx2
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.hacker_news import fetch_top_stories
from src.repositories.posts import upsert_posts

STORY_LIMIT = 100


async def collect_posts(session: AsyncSession, client: httpx2.AsyncClient) -> int:
    """Fetch the top Hacker News stories and save them.

    Args:
        session: Database session.
        client: HTTP client for the Hacker News API.

    Returns:
        How many posts were fetched, new and already known together.
    """
    posts = await fetch_top_stories(client, limit=STORY_LIMIT)
    await upsert_posts(session, posts)
    await session.commit()
    return len(posts)
