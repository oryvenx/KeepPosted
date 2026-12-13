from __future__ import annotations

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import settings

engine = create_async_engine(settings.database_url.get_secret_value())

# expire_on_commit=False: objects stay readable after a commit, without a hidden database call.
session_factory = async_sessionmaker(engine, expire_on_commit=False)
