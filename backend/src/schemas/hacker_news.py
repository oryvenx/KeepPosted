from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class HackerNewsItem(BaseModel):
    """A story, comment or job as the Hacker News API sends it. Most fields can be missing."""

    id: int
    type: str | None = None
    title: str = ""
    url: str = ""
    text: str = ""  # HTML
    score: int = 0
    descendants: int = 0  # number of comments
    time: datetime | None = None
    kids: list[int] = []  # ids of the direct comments, best first
    deleted: bool = False
    dead: bool = False  # hidden by the moderators
