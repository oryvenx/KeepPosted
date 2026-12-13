from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class NewPost(BaseModel):
    """A post collected from any source, ready to be saved."""

    source: str
    external_id: str
    title: str
    url: str
    text: str
    score: int
    comment_count: int
    created_at: datetime
