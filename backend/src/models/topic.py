from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base
from src.models.post import Post


class Topic(Base):
    """A group of posts about the same thing. The texts stay empty until the Writer fills them."""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str | None]
    what_it_is: Mapped[str | None]
    why_people_talk: Mapped[str | None]
    posts: Mapped[list[Post]] = relationship()
