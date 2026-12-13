from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Topic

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
