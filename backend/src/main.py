from __future__ import annotations

from fastapi import FastAPI

from src.routers import feed

app = FastAPI(title="Keep Posted")
app.include_router(feed.router)
