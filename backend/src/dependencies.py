from __future__ import annotations

import secrets
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import session_factory


async def get_session() -> AsyncIterator[AsyncSession]:
    """Open a database session for one request, and close it afterwards."""
    async with session_factory() as session:
        yield session


def require_api_key(x_api_key: Annotated[str, Header()] = "") -> None:
    """Refuse requests without the right X-API-Key header.

    Args:
        x_api_key: The value of the header.

    Raises:
        HTTPException: 401 if the key is missing or wrong.
    """
    expected_key = settings.api_key.get_secret_value()
    # compare_digest takes the same time for every wrong key, so timing reveals nothing.
    # It needs bytes, because it refuses text with accents.
    if not secrets.compare_digest(x_api_key.encode(), expected_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Wrong or missing API key")
