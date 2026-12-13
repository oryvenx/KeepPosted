from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.clients.hacker_news import clean_text, fetch_top_comments, fetch_top_stories
from src.schemas.post import NewPost
from tests.fakes import Json, fake_hacker_news

STORY: dict[str, Json] = {
    "id": 1,
    "type": "story",
    "title": "Xyz",
    "url": "https://xyz.dev",
    "score": 120,
    "descendants": 45,
    "time": 1700000000,
    "kids": [10, 11, 12],
}
ASK_STORY: dict[str, Json] = {
    "id": 2,
    "type": "story",
    "title": "Ask HN: Why?",
    "text": "I&#x27;m <i>curious</i>",
    "score": 5,
    "time": 1700000000,
}


@pytest.mark.asyncio
async def test_story_becomes_a_post() -> None:
    client = fake_hacker_news({"topstories.json": [1], "item/1.json": STORY})

    posts = await fetch_top_stories(client, limit=10)

    assert posts == [
        NewPost(
            source="hacker_news",
            external_id="1",
            title="Xyz",
            url="https://xyz.dev",
            text="",
            score=120,
            comment_count=45,
            created_at=datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc),
        )
    ]


@pytest.mark.asyncio
async def test_ask_hn_links_to_the_discussion() -> None:
    client = fake_hacker_news({"topstories.json": [2], "item/2.json": ASK_STORY})

    [post] = await fetch_top_stories(client, limit=10)

    assert post.url == "https://news.ycombinator.com/item?id=2"
    assert post.text == "I'm curious"
    assert post.comment_count == 0


@pytest.mark.asyncio
async def test_unusable_items_are_skipped() -> None:
    client = fake_hacker_news(
        {
            "topstories.json": [3, 4, 5, 6, 7, 8, 9, 1],
            "item/3.json": None,
            "item/4.json": {**STORY, "id": 4, "type": "job"},
            "item/5.json": {"id": 5, "type": "story", "time": 1700000000, "deleted": True},
            "item/6.json": {**STORY, "id": 6, "dead": True},
            "item/7.json": {"id": 7, "type": "story", "time": 1700000000},  # no title
            "item/8.json": {**STORY, "id": 8, "score": "not a number"},
            # No answer for item 9: the request fails with a 500 error.
            "item/1.json": STORY,
        }
    )

    posts = await fetch_top_stories(client, limit=10)

    assert [post.external_id for post in posts] == ["1"]


@pytest.mark.asyncio
async def test_limit_is_respected() -> None:
    client = fake_hacker_news(
        {"topstories.json": [1, 2], "item/1.json": STORY, "item/2.json": ASK_STORY}
    )

    posts = await fetch_top_stories(client, limit=1)

    assert [post.external_id for post in posts] == ["1"]


@pytest.mark.asyncio
async def test_comments_are_cleaned() -> None:
    client = fake_hacker_news(
        {
            "item/1.json": STORY,
            "item/10.json": {"id": 10, "type": "comment", "text": "Nice<p>Really &amp; truly"},
            "item/11.json": {"id": 11, "type": "comment", "deleted": True},
            "item/12.json": {"id": 12, "type": "comment", "text": "Meh"},
        }
    )

    comments = await fetch_top_comments(client, story_id="1", limit=10)

    assert comments == ["Nice\nReally & truly", "Meh"]


@pytest.mark.asyncio
async def test_no_comments_when_the_story_fails() -> None:
    client = fake_hacker_news({})

    assert await fetch_top_comments(client, story_id="1", limit=10) == []


def test_escaped_code_survives_cleaning() -> None:
    assert clean_text("use &lt;div&gt;") == "use <div>"
