from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post
from src.schemas.post import NewPost


async def upsert_posts(session: AsyncSession, posts: list[NewPost]) -> None:
    """Save new posts, and update the ones we already have.

    Only the title, score and comment count are updated, so a post keeps its topic and embedding.

    Args:
        session: Database session. The caller commits.
        posts: The posts to save. The same post must not appear twice in the list.
    """
    if not posts:
        return

    statement = insert(Post).values([post.model_dump() for post in posts])
    statement = statement.on_conflict_do_update(
        index_elements=[Post.source, Post.external_id],
        set_={
            # "excluded" is the PostgreSQL name for the row we tried to insert.
            "title": statement.excluded.title,
            "score": statement.excluded.score,
            "comment_count": statement.excluded.comment_count,
        },
    )
    await session.execute(statement)


async def list_ungrouped_posts(session: AsyncSession) -> list[Post]:
    """List the posts that have no topic yet.

    Args:
        session: Database session.

    Returns:
        The posts, oldest first.
    """
    statement = select(Post).where(Post.topic_id.is_(None)).order_by(Post.created_at)
    return list(await session.scalars(statement))


async def find_most_similar_post(
    session: AsyncSession, embedding: list[float], since: datetime
) -> tuple[Post, float] | None:
    """Find the post closest in meaning, among those that already have a topic.

    Args:
        session: Database session.
        embedding: The embedding to compare with.
        since: Ignore posts created before this time.

    Returns:
        The post and its similarity (1 means same meaning), or None if there is no post.
    """
    distance = Post.embedding.cosine_distance(embedding)
    statement = (
        select(Post, 1 - distance)
        .where(Post.topic_id.is_not(None), Post.created_at >= since)
        .order_by(distance)
        .limit(1)
    )
    row = (await session.execute(statement)).first()
    return (row[0], row[1]) if row else None
