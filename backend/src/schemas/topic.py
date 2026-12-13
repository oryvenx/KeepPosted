from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TopicSummary(BaseModel):
    """The texts the AI model writes about a topic."""

    model_config = ConfigDict(extra="forbid")  # Groq requires this to follow the format strictly

    title: str
    what_it_is: str
    why_people_talk: str


class FeedTopic(BaseModel):
    """One topic as the app receives it."""

    id: int
    title: str
    what_it_is: str
    why_people_talk: str
    url: str  # of the post with the highest score
    sources: list[str]
    latest_post_at: datetime
