from __future__ import annotations

import html
import re

import httpx2
from loguru import logger
from pydantic import TypeAdapter, ValidationError

from src.schemas.hacker_news import HackerNewsItem
from src.schemas.post import NewPost

SOURCE = "hacker_news"
API_URL = "https://hacker-news.firebaseio.com/v0/"
DISCUSSION_URL = "https://news.ycombinator.com/item?id={id}"

story_ids_parser = TypeAdapter(list[int])
item_parser = TypeAdapter(HackerNewsItem | None)  # the API answers null for some ids


def clean_text(html_text: str) -> str:
    """Turn the HTML of a post or comment into plain text.

    Args:
        html_text: Text as the API sends it, with tags and codes such as &amp;.

    Returns:
        The readable text, with one line per paragraph.
    """
    with_line_breaks = html_text.replace("<p>", "\n")
    without_tags = re.sub(r"<[^>]+>", "", with_line_breaks)
    # Must come last: before removing tags, it would turn "&lt;div&gt;" into a tag to remove.
    return html.unescape(without_tags).strip()


async def fetch_item(client: httpx2.AsyncClient, item_id: int | str) -> HackerNewsItem | None:
    """Load one story or comment.

    Args:
        client: HTTP client whose base URL is API_URL.
        item_id: The Hacker News id.

    Returns:
        The item, or None if it is deleted, hidden or could not be loaded.
    """
    try:
        response = await client.get(f"item/{item_id}.json")
        response.raise_for_status()
        item = item_parser.validate_json(response.content)
    except (httpx2.HTTPError, ValidationError) as error:
        logger.warning("Skipped Hacker News item {}: {}", item_id, error)
        return None

    if item is None or item.deleted or item.dead:
        return None
    return item


def to_new_post(item: HackerNewsItem) -> NewPost | None:
    """Convert a Hacker News item to a post.

    Args:
        item: Any item from the API.

    Returns:
        The post, or None if the item is not a complete story (a job, for example).
    """
    if item.type != "story" or not item.title or item.time is None:
        return None
    return NewPost(
        source=SOURCE,
        external_id=str(item.id),
        title=item.title,
        url=item.url or DISCUSSION_URL.format(id=item.id),  # "Ask HN" posts have no url
        text=clean_text(item.text),
        score=item.score,
        comment_count=item.descendants,
        created_at=item.time,
    )


async def fetch_top_stories(client: httpx2.AsyncClient, limit: int) -> list[NewPost]:
    """Load the stories on the Hacker News front page, one request at a time.

    Args:
        client: HTTP client whose base URL is API_URL.
        limit: How many of the top items to look at.

    Returns:
        The stories that could be loaded, best first.

    Raises:
        httpx2.HTTPError: If the list of top stories can't be loaded.
    """
    response = await client.get("topstories.json")
    response.raise_for_status()
    story_ids = story_ids_parser.validate_json(response.content)

    posts = []
    for story_id in story_ids[:limit]:
        item = await fetch_item(client, story_id)
        post = to_new_post(item) if item else None
        if post:
            posts.append(post)
    return posts


async def fetch_top_comments(
    client: httpx2.AsyncClient, story_id: str, limit: int
) -> list[str]:
    """Load the best comments of a story, one request at a time.

    Args:
        client: HTTP client whose base URL is API_URL.
        story_id: The Hacker News id of the story.
        limit: How many of the best comments to look at.

    Returns:
        The comments as plain text, best first. Empty if the story can't be loaded.
    """
    story = await fetch_item(client, story_id)
    if story is None:
        return []

    comments = []
    for comment_id in story.kids[:limit]:
        comment = await fetch_item(client, comment_id)
        if comment and comment.text:
            comments.append(clean_text(comment.text))
    return comments
