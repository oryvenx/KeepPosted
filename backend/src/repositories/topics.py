from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import Post, Topic

TOPIC_ACTIVE_DAYS = 7


async def create_topic(session: AsyncSession) -> Topic:
    """Create an empty topic.

    Args:
        session: Database session. The caller commits.

    Returns:
        The new topic, with its id.
    """
    topic = Topic()
    session.add(topic)
    await session.flush()  # sends it to the database, which gives it an id
    return topic


async def list_topics_to_summarize(
    session: AsyncSession, min_score: int, since: datetime, limit: int
) -> list[Topic]:
    """List the most popular active topics that have no summary yet.

    Args:
        session: Database session.
        min_score: Ignore topics whose posts have fewer points in total.
        since: Ignore topics whose newest post was created before this time.
        limit: How many topics to return at most.

    Returns:
        The topics with their posts loaded, most popular first.
    """
    total_score = func.sum(Post.score)
    # shortcut: a topic is summarized only once, rewrite it when it grows in milestone 2
    statement = (
        select(Topic)
        .join(Topic.posts)
        .where(Topic.title.is_(None))
        .group_by(Topic.id)
        .having(total_score >= min_score, func.max(Post.created_at) >= since)
        .order_by(total_score.desc())
        .limit(limit)
        .options(selectinload(Topic.posts))
    )
    return list(await session.scalars(statement))


async def list_summarized_topics(
    session: AsyncSession, since: datetime, limit: int
) -> list[Topic]:
    """List the active topics that have a summary.

    Args:
        session: Database session.
        since: Ignore topics whose newest post was created before this time.
        limit: How many topics to return at most.

    Returns:
        The topics with their posts loaded, newest first.
    """
    newest_post = func.max(Post.created_at)
    statement = (
        select(Topic)
        .join(Topic.posts)
        .where(Topic.title.is_not(None))
        .group_by(Topic.id)
        .having(newest_post >= since)
        .order_by(newest_post.desc())
        .limit(limit)
        .options(selectinload(Topic.posts))
    )
    return list(await session.scalars(statement))
