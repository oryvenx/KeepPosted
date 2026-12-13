from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies import get_session, require_api_key
from src.schemas.topic import FeedTopic
from src.services.feed import get_feed

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/feed")
async def read_feed(session: Annotated[AsyncSession, Depends(get_session)]) -> list[FeedTopic]:
    """Return the recent topics, newest first."""
    return await get_feed(session)
