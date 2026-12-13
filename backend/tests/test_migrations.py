from __future__ import annotations

from alembic import command
from alembic.config import Config


def test_migrations_match_the_models() -> None:
    # Raises an error if a model changed and nobody wrote a migration for it.
    command.check(Config("alembic.ini"))
