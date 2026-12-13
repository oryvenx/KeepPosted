from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TopicSummary(BaseModel):
    """The texts the AI model writes about a topic."""

    model_config = ConfigDict(extra="forbid")  # Groq requires this to follow the format strictly

    title: str
    what_it_is: str
    why_people_talk: str
