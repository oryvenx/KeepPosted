from __future__ import annotations

import httpx2
import pytest

from src.clients.link_preview import check_address, fetch_description

URL = "https://xyz.dev/post"


def fake_page(html: str, content_type: str = "text/html; charset=utf-8") -> httpx2.AsyncClient:
    def answer(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, content=html.encode(), headers={"content-type": content_type}
        )

    return httpx2.AsyncClient(transport=httpx2.MockTransport(answer))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "html",
    [
        '<head><meta property="og:description" content="We ask for &amp; need access"></head>',
        "<META content='We ask for &amp; need access' NAME='Description'/>",
        '<meta name="description" content="">'
        '<meta name="twitter:description" content=" We ask for &amp; need access ">',
    ],
)
async def test_description_is_found(html: str) -> None:
    assert await fetch_description(fake_page(html), URL) == "We ask for & need access"


@pytest.mark.asyncio
async def test_page_without_description_gives_nothing() -> None:
    assert await fetch_description(fake_page("<title>Xyz</title>"), URL) == ""


@pytest.mark.asyncio
async def test_other_files_are_not_read() -> None:
    page = fake_page('<meta name="description" content="Xyz">', content_type="application/pdf")

    assert await fetch_description(page, URL) == ""


@pytest.mark.asyncio
async def test_only_the_start_of_a_huge_page_is_read() -> None:
    page = fake_page("x" * 3_000_000 + '<meta name="description" content="Too far">')

    assert await fetch_description(page, URL) == ""


@pytest.mark.asyncio
async def test_failing_page_gives_nothing() -> None:
    client = httpx2.AsyncClient(transport=httpx2.MockTransport(lambda _: httpx2.Response(403)))

    assert await fetch_description(client, URL) == ""
    assert await fetch_description(client, "not a url") == ""


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url",
    [
        "https://x.com/someone/status/1",
        "https://mobile.twitter.com/someone",
        "https://www.facebook.com/page",
        "https://instagram.com/someone",
        "https://news.ycombinator.com/item?id=1",
        "http://127.0.0.1:8000/feed",
        "http://192.168.1.1/",
        "http://169.254.169.254/",
        "http://[::1]/",
    ],
)
async def test_forbidden_addresses_are_refused(url: str) -> None:
    with pytest.raises(httpx2.RequestError):
        await check_address(httpx2.Request("GET", url))


@pytest.mark.asyncio
async def test_public_addresses_are_allowed() -> None:
    await check_address(httpx2.Request("GET", "http://8.8.8.8/"))


@pytest.mark.asyncio
@pytest.mark.parametrize("charset", ["undefined", "hex"])
async def test_impossible_charset_gives_nothing(charset: str) -> None:
    page = fake_page("<title>Xyz</title>", content_type=f"text/html; charset={charset}")

    assert await fetch_description(page, URL) == ""


@pytest.mark.asyncio
async def test_malformed_host_is_refused() -> None:
    with pytest.raises(httpx2.RequestError):
        await check_address(httpx2.Request("GET", "http://foo..com/"))
