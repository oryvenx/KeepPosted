# Keep Posted

Keep Posted is a personal mobile app that collects tech posts, groups them into topics, summarizes them and explains why they matter to me.
Full design: `docs/superpowers/specs/keep_posted_design.md`. Read it before starting any task.

## Stack
- Backend: Python, FastAPI, PostgreSQL + pgvector, sentence-transformers, Claude API, APScheduler
- Mobile: Expo (React Native), TypeScript
- Local run: Docker Compose

## Architecture
- Layers: Router → Service → Repository
- No DB calls in Routers
- No HTTP types in Services
- DI via FastAPI's Depends()

## Code Rules
- Type annotations required (mypy strict)
- No `Any` type without justification comment
- No `print()` in production code (use loguru)
- All async functions must handle errors

## Security
- All SQL via SQLAlchemy ORM (no raw strings)
- All external input validated with Pydantic
- Secrets only via python-dotenv, never hardcoded
- No passwords/tokens in logs

## Testing
- pytest + pytest-asyncio
- `@pytest.mark.asyncio` decorator required
- DB: SQLite in-memory for tests
- Pattern: AAA (Arrange, Act, Assert)

## SQLAlchemy Rules
- Use AsyncSession (never sync Session)
- Use `select()` style queries (not old query() style)
- Use `selectinload()` for eager loading
- Always use AsyncSession as context manager

## Pydantic Rules
- Use Pydantic v2 (no v1 @validator decorators)
- Use `model_config = ConfigDict(from_attributes=True)` for ORM models
- Use `model_validator` and `field_validator` (v2 style)
- Use `model_dump()` not `.dict()`

## Testing Details
- Framework: pytest + pytest-asyncio
- HTTP client: httpx.AsyncClient
- DB: SQLite in-memory
- Fixtures in conftest.py: async_session, async_client

## Project Structure

- `src/` — application source code
  - `src/main.py` — FastAPI app entrypoint and router mounting
  - `src/models/` — SQLAlchemy ORM models
  - `src/schemas/` — Pydantic request/response schemas
  - `src/routers/` — API route handlers, one file per resource
  - `src/services/` — business logic layer (routers call services, services call repositories)
  - `src/repositories/` — database access layer
  - `src/dependencies.py` — FastAPI dependency injection (db sessions, auth)
- `tests/` — mirrors src/ structure: `tests/test_routers/`, `tests/test_services/`, etc.
- `alembic/` — database migrations

## Coding Conventions

- Type hints on all function signatures — parameters and return types
- Use `from __future__ import annotations` at the top of every module
- Pydantic models for all API input/output — never pass raw dicts across boundaries
- Use `pathlib.Path` instead of `os.path`
- f-strings for string formatting (no .format() or % formatting)
- Docstrings on public functions using Google style

```python
def get_item(item_id: int, db: Session) -> Item:
    """Fetch a single item by ID.

    Args:
        item_id: The item's primary key.
        db: Database session.

    Returns:
        The matching Item.

    Raises:
        NotFoundError: If no item matches the ID.
    """
```

## Do NOT

- Do not use `import *`
- Do not use `objects.raw()` or raw SQL — use the repository layer
- Do not use `print()` — use the configured `logging` module
- Do not use `*` imports


## How to work with me
- This is a **learning project**. Before writing code for a task, explain in a few lines what you're about to do and why.
- Keep code **simple and readable, intern level**: plain functions, clear names, no clever tricks, no unnecessary abstractions.
- Work on **one task at a time**. After each task, stop and tell me what changed and how to try it.
- Write tests first where there is behavior to test (pytest for backend).
- **Never run `git commit`, `git push`, `git merge` or any other command that changes git history.** I make all commits myself.
  When a task is done, suggest a commit message and the files to include, then stop.
- If a skill or plan step says to commit, skip that step and give me the suggested commit message instead.
- Never scrape Facebook, Instagram or X. Only use official APIs and public feeds, and respect rate limits.
- Never commit secrets. API keys go in `.env` (listed in `.gitignore`).