from __future__ import annotations

from groq import APIError, AsyncGroq
from loguru import logger
from pydantic import ValidationError

from src.config import settings
from src.schemas.topic import TopicSummary

# The free limit is per minute: when we go too fast, the client waits and tries again.
MAX_RETRIES = 5
MAX_ANSWER_TOKENS = 1000


def create_groq_client() -> AsyncGroq:
    """Create the client that talks to Groq."""
    return AsyncGroq(api_key=settings.groq_api_key.get_secret_value(), max_retries=MAX_RETRIES)


async def request_summary(groq: AsyncGroq, instructions: str, prompt: str) -> TopicSummary | None:
    """Ask the AI model for a topic summary.

    Args:
        groq: Groq client.
        instructions: What the model must do.
        prompt: The posts and comments to summarize.

    Returns:
        The summary, or None if the request failed or the answer is unusable.
    """
    try:
        response = await groq.chat.completions.create(
            model=settings.groq_model,
            reasoning_effort="low",
            max_completion_tokens=MAX_ANSWER_TOKENS,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": prompt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "topic_summary",
                    "strict": True,
                    "schema": TopicSummary.model_json_schema(),
                },
            },
        )
        return TopicSummary.model_validate_json(response.choices[0].message.content or "")
    except (APIError, ValidationError) as error:
        logger.warning("No summary from Groq: {}", error)
        return None
