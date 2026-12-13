from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Topic
from src.repositories.topics import TOPIC_ACTIVE_DAYS, list_summarized_topics
from src.schemas.topic import FeedTopic

FEED_LIMIT = 50


def to_feed_topic(topic: Topic) -> FeedTopic:
    """Convert a summarized topic, with its posts loaded, to a feed item."""
    best_post = max(topic.posts, key=lambda post: post.score)
    return FeedTopic(
        id=topic.id,
        title=topic.title or "",
        what_it_is=topic.what_it_is or "",
        why_people_talk=topic.why_people_talk or "",
        url=best_post.url,
        sources=sorted({post.source for post in topic.posts}),
        latest_post_at=max(post.created_at for post in topic.posts),
    )


async def get_feed(session: AsyncSession) -> list[FeedTopic]:
    """Build the feed: recent topics that have a summary.

    Args:
        session: Database session.

    Returns:
        The topics, newest first.
    """
    active_since = datetime.now(timezone.utc) - timedelta(days=TOPIC_ACTIVE_DAYS)
    topics = await list_summarized_topics(session, since=active_since, limit=FEED_LIMIT)
    return [to_feed_topic(topic) for topic in topics]
