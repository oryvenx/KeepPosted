from __future__ import annotations

import asyncio
import ipaddress
import socket
from html.parser import HTMLParser

import httpx2
from loguru import logger

# Never opened: social networks that don't allow it, and Hacker News, which we read through its API.
FORBIDDEN_SITES = (
    "facebook.com",
    "fb.com",
    "instagram.com",
    "twitter.com",
    "x.com",
    "news.ycombinator.com",
)
DESCRIPTION_NAMES = ("og:description", "description", "twitter:description")
MAX_PAGE_BYTES = 500_000  # descriptions are near the top of the page
TIMEOUT_SECONDS = 10
MAX_REDIRECTS = 5


class DescriptionParser(HTMLParser):
    """Keeps the first description found in the meta tags of a page."""

    def __init__(self) -> None:
        super().__init__()
        self.description = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Look at one opening tag. HTMLParser calls this for each of them."""
        if tag != "meta" or self.description:
            return
        attributes = dict(attrs)
        name = attributes.get("property") or attributes.get("name") or ""
        if name.lower() in DESCRIPTION_NAMES:
            self.description = (attributes.get("content") or "").strip()


async def check_address(request: httpx2.Request) -> None:
    """Refuse forbidden sites and addresses that are not on the public internet.

    The links come from strangers, so one could point to this computer or the home network.

    Args:
        request: The request about to be sent.

    Raises:
        httpx2.RequestError: If the address must not be visited.
    """
    host = request.url.host
    if any(host == site or host.endswith(f".{site}") for site in FORBIDDEN_SITES):
        raise httpx2.RequestError(f"{host} must not be visited", request=request)

    try:
        results = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError) as error:  # UnicodeError: malformed name such as foo..com
        raise httpx2.RequestError(f"{host} was not found", request=request) from error
    if not all(ipaddress.ip_address(result[4][0]).is_global for result in results):
        raise httpx2.RequestError(f"{host} is not a public address", request=request)


def create_web_client() -> httpx2.AsyncClient:
    """Create the client that visits linked pages. It checks every address, redirects included."""
    return httpx2.AsyncClient(
        follow_redirects=True,
        max_redirects=MAX_REDIRECTS,
        timeout=TIMEOUT_SECONDS,
        headers={"User-Agent": "link-preview/1.0"},
        event_hooks={"request": [check_address]},
    )


async def fetch_description(client: httpx2.AsyncClient, url: str) -> str:
    """Read the short description a page offers for link previews.

    Args:
        client: Client made by create_web_client.
        url: Address of the page.

    Returns:
        The description, or an empty string if there is none or the page can't be read.
    """
    content = b""
    try:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            if "text/html" not in response.headers.get("content-type", ""):
                return ""
            async for chunk in response.aiter_bytes(chunk_size=10_000):
                content += chunk
                if len(content) >= MAX_PAGE_BYTES:
                    break
            html = content[:MAX_PAGE_BYTES].decode(response.encoding or "utf-8", errors="replace")
    # UnicodeError and LookupError: the page announces an encoding that can't be used.
    except (httpx2.HTTPError, httpx2.InvalidURL, UnicodeError, LookupError) as error:
        logger.warning("No description for {}: {}", url, error)
        return ""

    parser = DescriptionParser()
    parser.feed(html)
    return parser.description
