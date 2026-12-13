from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Post, Topic
from src.services.writer import summarize_topics
from tests.fakes import fake_groq, fake_hacker_news, fake_web

ANSWER = '{"title": "Xyz: monitoring", "what_it_is": "A tool.", "why_people_talk": "Easy setup."}'


async def add_topic(
    session: AsyncSession, name: str, scores: list[int], days_old: int = 0, text: str = "", comment_count: int = 0
) -> None:
    topic = Topic()
    session.add(topic)
    await session.flush()
    for number, score in enumerate(scores):
        session.add(
            Post(
                source="hacker_news",
                external_id=f"{name}-{number}",
                title=name,
                url="https://xyz.dev",
                text=text,
                score=score,
                comment_count=comment_count,
                created_at=datetime.now(timezone.utc) - timedelta(days=days_old),
                topic_id=topic.id,
            )
        )
    await session.commit()


async def summary_title(session: AsyncSession, name: str) -> str | None:
    statement = select(Topic.title).join(Post, Post.topic_id == Topic.id).where(Post.title == name)
    return (await session.scalars(statement)).first()


@pytest.mark.asyncio
async def test_only_popular_recent_topics_are_summarized_best_first(
    async_session: AsyncSession,
) -> None:
    await add_topic(async_session, "just enough", [60, 40])
    await add_topic(async_session, "not enough", [99])
    await add_topic(async_session, "too old", [500], days_old=8)
    await add_topic(async_session, "biggest", [300])
    prompts: list[str] = []

    groq = fake_groq([ANSWER, ANSWER], prompts)
    count = await summarize_topics(async_session, groq, fake_hacker_news({}), fake_web({}))

    assert count == 2
    assert "biggest" in prompts[0]
    assert "just enough" in prompts[1]


@pytest.mark.asyncio
async def test_number_of_summaries_per_run_is_limited(async_session: AsyncSession) -> None:
    for number in range(12):
        await add_topic(async_session, f"topic {number}", [200])

    groq = fake_groq([ANSWER] * 12, [])

    assert await summarize_topics(async_session, groq, fake_hacker_news({}), fake_web({})) == 10


@pytest.mark.asyncio
async def test_summary_is_saved_and_not_requested_twice(async_session: AsyncSession) -> None:
    # Arrange: the comments must come from the best post, which is the second one
    await add_topic(async_session, "Xyz", [100, 200])
    hacker_news = fake_hacker_news(
        {
            "item/Xyz-1.json": {"id": 1, "type": "story", "title": "Xyz", "kids": [10]},
            "item/10.json": {"id": 10, "type": "comment", "text": "Great tool"},
        }
    )
    web = fake_web({"https://xyz.dev": "Monitor everything"})
    prompts: list[str] = []
    groq = fake_groq([ANSWER], prompts)

    # Act
    first_count = await summarize_topics(async_session, groq, hacker_news, web)
    second_count = await summarize_topics(async_session, groq, hacker_news, web)

    # Assert
    assert (first_count, second_count) == (1, 0)
    assert len(prompts) == 1
    assert "Xyz" in prompts[0]
    assert "Great tool" in prompts[0]
    assert "Monitor everything" in prompts[0]
    await async_session.rollback()  # only committed data is left after this
    statement = select(Topic.title, Topic.what_it_is, Topic.why_people_talk)
    topic = (await async_session.execute(statement)).one()
    assert tuple(topic) == ("Xyz: monitoring", "A tool.", "Easy setup.")


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_answer", [None, "not json", '{"title": "Only a title"}', ""])
async def test_one_bad_answer_does_not_stop_the_others(
    async_session: AsyncSession, bad_answer: str | None
) -> None:
    await add_topic(async_session, "first", [300])
    await add_topic(async_session, "second", [200])

    groq = fake_groq([bad_answer, ANSWER], [])
    count = await summarize_topics(async_session, groq, fake_hacker_news({}), fake_web({}))

    assert count == 1
    assert await summary_title(async_session, "first") is None
    assert await summary_title(async_session, "second") == "Xyz: monitoring"


@pytest.mark.asyncio
async def test_long_texts_are_cut_to_fit_the_free_limit(async_session: AsyncSession) -> None:
    await add_topic(async_session, "Ask", [200], text="x" * 50_000)
    prompts: list[str] = []

    await summarize_topics(async_session, fake_groq([ANSWER], prompts), fake_hacker_news({}), fake_web({}))

    assert len(prompts[0]) < 3_000


@pytest.mark.asyncio
async def test_topic_waits_when_its_comments_cannot_be_loaded(async_session: AsyncSession) -> None:
    await add_topic(async_session, "Xyz", [200], comment_count=50)
    prompts: list[str] = []

    groq = fake_groq([ANSWER], prompts)
    count = await summarize_topics(async_session, groq, fake_hacker_news({}), fake_web({}))

    assert count == 0
    assert prompts == []
    assert await summary_title(async_session, "Xyz") is None
