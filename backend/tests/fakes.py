"""Stand-ins for outside services, shared by several test files."""

from __future__ import annotations

import json

import httpx
import httpx2
from groq import AsyncGroq

type Json = dict[str, Json] | list[Json] | str | int | float | bool | None


def fake_hacker_news(answers: dict[str, Json]) -> httpx2.AsyncClient:
    """Build a client that answers from a dict of path -> JSON, without using the network.

    Args:
        answers: The JSON to return for each path. Any other path gives a 500 error.

    Returns:
        A client to use in place of the real one.
    """

    def answer(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/v0/")
        if path not in answers:
            return httpx2.Response(500)
        return httpx2.Response(200, json=answers[path])

    return httpx2.AsyncClient(
        base_url="https://hacker-news.test/v0/", transport=httpx2.MockTransport(answer)
    )


def fake_groq(answers: list[str | None], prompts: list[str]) -> AsyncGroq:
    """Build a Groq client that gives prepared answers, without using the network.

    Args:
        answers: The text of each answer, in order. None means a network error.
        prompts: An empty list. Every prompt received is added to it.

    Returns:
        A client to use in place of the real one.
    """
    remaining = iter(answers)

    def answer(request: httpx.Request) -> httpx.Response:
        prompts.append(json.loads(request.content)["messages"][-1]["content"])
        text = next(remaining)
        if text is None:
            raise httpx.ConnectError("no network")
        message = {"role": "assistant", "content": text}
        choice = {"index": 0, "finish_reason": "stop", "message": message}
        return httpx.Response(
            200,
            json={
                "id": "1",
                "object": "chat.completion",
                "created": 0,
                "model": "fake",
                "choices": [choice],
            },
        )

    return AsyncGroq(
        api_key="test-key",
        max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(answer)),
    )


def fake_web(pages: dict[str, str]) -> httpx2.AsyncClient:
    """Build a client for web pages, without using the network.

    Args:
        pages: The description of the page at each address. Any other address gives a 404 error.

    Returns:
        A client to use in place of the real one.
    """

    def answer(request: httpx2.Request) -> httpx2.Response:
        description = pages.get(str(request.url))
        if description is None:
            return httpx2.Response(404)
        return httpx2.Response(200, html=f'<meta name="description" content="{description}">')

    return httpx2.AsyncClient(transport=httpx2.MockTransport(answer))
