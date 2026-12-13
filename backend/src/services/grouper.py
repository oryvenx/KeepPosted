from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.posts import find_most_similar_post, list_ungrouped_posts
from src.repositories.topics import TOPIC_ACTIVE_DAYS, create_topic
from src.services.embeddings import embed_texts

# Measured on 399 real titles: most good matches score 0.68 or more, but a few wrong ones reach 0.69.
SIMILARITY_THRESHOLD = 0.65


def remove_label(title: str) -> str:
    """Remove "Ask HN:" and similar labels, which make unrelated titles look alike."""
    return re.sub(r"^(Ask|Show|Tell|Launch) HN: ", "", title)


async def choose_topic_id(session: AsyncSession, embedding: list[float]) -> int | None:
    """Find the active topic a post belongs to, or create one.

    Args:
        session: Database session.
        embedding: The embedding of the post's title.

    Returns:
        The id of the topic.
    """
    active_since = datetime.now(timezone.utc) - timedelta(days=TOPIC_ACTIVE_DAYS)
    match = await find_most_similar_post(session, embedding, since=active_since)
    if match:
        similar_post, similarity = match
        if similarity >= SIMILARITY_THRESHOLD:
            return similar_post.topic_id
    return (await create_topic(session)).id


async def group_new_posts(session: AsyncSession) -> int:
    """Give a topic to every post that has none.

    Args:
        session: Database session.

    Returns:
        How many posts were grouped.
    """
    posts = await list_ungrouped_posts(session)
    if not posts:
        return 0

    embeddings = embed_texts([remove_label(post.title) for post in posts])
    for post, embedding in zip(posts, embeddings, strict=True):
        post.topic_id = await choose_topic_id(session, embedding)
        post.embedding = embedding
        await session.flush()  # so the next post can be compared with this one
    await session.commit()
    return len(posts)
