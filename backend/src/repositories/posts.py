from __future__ import annotations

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
