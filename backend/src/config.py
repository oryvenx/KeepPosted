from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Settings read from environment variables. Docker Compose fills them from .env.

    SecretStr prints as ******, so a secret can't end up in the logs by accident.
    """

    database_url: SecretStr
    groq_api_key: SecretStr
    groq_model: str


settings = Settings()  # raises an error at startup if a setting is missing
