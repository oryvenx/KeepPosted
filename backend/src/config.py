from __future__ import annotations

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).parents[2] / ".env"


class Settings(BaseSettings):
    """Settings read from .env. Environment variables win, which is how Docker Compose sets them.

    SecretStr prints as ******, so a secret can't end up in the logs by accident.
    """

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        extra="ignore",
        hide_input_in_errors=True,  # errors would show secrets otherwise
    )

    database_url: SecretStr
    api_key: SecretStr
    groq_api_key: SecretStr
    groq_model: str


settings = Settings()  # raises an error at startup if a setting is missing
