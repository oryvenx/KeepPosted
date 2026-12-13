"""Collects and processes posts. Run it with: python -m src.pipeline"""

from __future__ import annotations

import asyncio

import httpx2
from loguru import logger

from src.clients.groq import create_groq_client
from src.clients.hacker_news import API_URL
from src.clients.link_preview import create_web_client
from src.database import session_factory
from src.services.collector import collect_posts
from src.services.grouper import group_new_posts
from src.services.writer import summarize_topics

REQUEST_TIMEOUT_SECONDS = 10


async def run_pipeline() -> None:
    """Run every step in order."""
    async with (
        httpx2.AsyncClient(base_url=API_URL, timeout=REQUEST_TIMEOUT_SECONDS) as client,
        create_web_client() as web,
        create_groq_client() as groq,
        session_factory() as session,
    ):
        logger.info("Collecting posts from Hacker News")
        post_count = await collect_posts(session, client)
        logger.info("Saved {} posts", post_count)

        logger.info("Grouping new posts into topics")
        grouped_count = await group_new_posts(session)
        logger.info("Grouped {} posts", grouped_count)

        logger.info("Summarizing popular topics")
        summary_count = await summarize_topics(session, groq, client, web)
        logger.info("Wrote {} summaries", summary_count)


if __name__ == "__main__":
    asyncio.run(run_pipeline())
