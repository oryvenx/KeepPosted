"""Stand-ins for outside services, shared by several test files."""

from __future__ import annotations

import httpx2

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
