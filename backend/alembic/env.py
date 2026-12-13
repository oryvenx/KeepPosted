from __future__ import annotations

import asyncio

from alembic import context
from pgvector.sqlalchemy import VECTOR
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from src.config import settings
from src.models import Base


def run_migrations(connection: Connection) -> None:
    """Run the migrations on an open connection."""
    # Teach Alembic the pgvector column type, so it can compare the tables with the models.
    connection.dialect.ischema_names["vector"] = VECTOR  # type: ignore[attr-defined]
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def connect_and_migrate() -> None:
    """Open a database connection and run the migrations on it."""
    engine = create_async_engine(settings.database_url.get_secret_value())
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


asyncio.run(connect_and_migrate())
