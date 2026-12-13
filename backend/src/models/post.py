from __future__ import annotations

from datetime import datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base

EMBEDDING_SIZE = 384  # output size of the all-MiniLM-L6-v2 model


class Post(Base):
    """One post collected from a source such as Hacker News."""

    __tablename__ = "posts"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_posts_source_external_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str]
    external_id: Mapped[str]
    title: Mapped[str]
    url: Mapped[str]
    text: Mapped[str]
    score: Mapped[int]
    comment_count: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(EMBEDDING_SIZE))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"))
