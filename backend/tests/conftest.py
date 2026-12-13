from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

import httpx2
import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

load_dotenv(Path(__file__).parents[2] / ".env")

# Tests use their own database. This must be set before anything from src is imported.
REAL_URL = make_url(os.environ["DATABASE_URL"])
TEST_URL = REAL_URL.set(database=f"{REAL_URL.database}_test")
os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
os.environ["API_KEY"] = "test-key"
os.environ["GROQ_API_KEY"] = "test-key"


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database() -> None:
    """Recreate the test database and build its tables with the real migrations."""
    engine = create_engine(REAL_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{TEST_URL.database}"'))
        connection.execute(text(f'CREATE DATABASE "{TEST_URL.database}"'))
    engine.dispose()
    command.upgrade(Config("alembic.ini"), "head")


@pytest_asyncio.fixture
async def async_session() -> AsyncIterator[AsyncSession]:
    """Give each test a session whose changes, even committed ones, are undone afterwards."""
    engine = create_async_engine(TEST_URL, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        await transaction.rollback()
    await engine.dispose()


@pytest_asyncio.fixture
async def async_client(async_session: AsyncSession) -> AsyncIterator[httpx2.AsyncClient]:
    """Give a client that calls the API directly, using the same session as the test."""
    # Imported here because src must not be imported before DATABASE_URL is changed above.
    from src.dependencies import get_session
    from src.main import app

    app.dependency_overrides[get_session] = lambda: async_session
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
