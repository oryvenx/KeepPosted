# Keep Posted

Keep Posted is a personal mobile app that collects tech posts, groups them into topics, summarizes them and explains why they matter to me.
Full design: `docs/superpowers/specs/keep_posted_design.md`. Read it before starting any task.

## Stack
- Backend: Python, FastAPI, SQLAlchemy 2 (async ORM) + Alembic, PostgreSQL + pgvector, sentence-transformers, Groq API, APScheduler
- Mobile: Expo (React Native), TypeScript
- Python packages: PDM (`backend/pyproject.toml` + `backend/pdm.lock`). No `requirements.txt`, no `pip install`
- Local run: Docker Compose for the database and the API, PDM in the terminal for everything else

## Architecture
- Layers: Router → Service → Repository
- No DB calls in Routers
- No HTTP types in Services
- DI via FastAPI's Depends()
- Calls to outside APIs (Hacker News, Reddit...) live in `src/clients/`, not in Services

## Clean Code
- One responsibility per function and per file. If a function needs "and" to describe it, split it
- Names say what a thing is or does. No abbreviations, no magic numbers: named constants or settings
- No duplicated logic and no dead code
- Comments explain why, not what
- Best practices serve readability: add a layer, class or pattern only when it makes the code easier to follow

## Code Rules
- Type annotations required (mypy strict)
- No `Any` type without justification comment
- No `print()` in production code (use loguru)
- All async functions must handle errors

## Security
- All SQL via SQLAlchemy ORM (no raw strings). Only exceptions, because SQLAlchemy has no function for them:
  `CREATE EXTENSION` in a migration, and creating/dropping the test database in `conftest.py`
- All external input validated with Pydantic
- Secrets and credentials (database user, password, name, URL, API keys) only in `.env`, never hardcoded, not even in `compose.yaml`.
  Docker Compose loads `.env`, and the code reads it only through `src/config.py` (pydantic-settings, `SecretStr` for secrets)
- Every new setting also goes in `.env.example`, without its secret value
- Published ports bind to `127.0.0.1` only, never to the whole network. The API and the database are both published that way
- No passwords/tokens in logs

## Dependencies
- Run Python commands in the terminal, from `backend/`: `pdm run pytest`, `pdm run mypy src tests alembic/env.py`, `pdm run alembic ...`.
  Never document or suggest running them inside a container (`docker compose run`, `docker compose exec`)
- Add or remove packages with `pdm add <package>` / `pdm remove <package>`, then `docker compose up -d --build` to update the API container
- Test and typing tools go in the `dev` group (`pdm add -dG dev <package>`)
- `pdm.lock` is never edited by hand, and always committed with `pyproject.toml`
- Lock for all platforms with plain `pdm lock`. With `--platform ... --append`, PDM silently skips installing `torch`

## Testing
- pytest + pytest-asyncio
- `@pytest.mark.asyncio` decorator required
- DB: a separate PostgreSQL database (`<POSTGRES_DB>_test`), never the real one. Not SQLite: it has no pgvector
- Pattern: AAA (Arrange, Act, Assert)

## SQLAlchemy Rules
- Use AsyncSession (never sync Session)
- Use `select()` style queries (not old query() style)
- Use `selectinload()` for eager loading
- Always use AsyncSession as context manager
- Every model change comes with an Alembic migration (`alembic revision --autogenerate`, then read and fix it)

## Pydantic Rules
- Use Pydantic v2 (no v1 @validator decorators)
- Use `model_config = ConfigDict(from_attributes=True)` for ORM models
- Use `model_validator` and `field_validator` (v2 style)
- Use `model_dump()` not `.dict()`

## Testing Details
- Framework: pytest + pytest-asyncio
- HTTP client: httpx2.AsyncClient (same usage as httpx)
- DB: PostgreSQL test database, built with the Alembic migrations. Each test's changes are rolled back
- Fixtures in conftest.py: async_session, async_client

## Project Structure

Inside `backend/`:

- `src/` — application source code
  - `src/main.py` — FastAPI app entrypoint and router mounting
  - `src/config.py` — settings read from the environment
  - `src/database.py` — SQLAlchemy engine and session factory
  - `src/clients/` — calls to outside APIs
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
async def get_item(session: AsyncSession, item_id: int) -> Item:
    """Fetch a single item by ID.

    Args:
        session: Database session.
        item_id: The item's primary key.

    Returns:
        The matching Item.

    Raises:
        NotFoundError: If no item matches the ID.
    """
```

## Do NOT

- Do not use `import *`
- Do not use `objects.raw()` or raw SQL — use the repository layer
- Do not use `print()` — use loguru
- Do not use `*` imports


## How to work with me
- This is a **learning project**. Before writing code for a task, explain in a few lines what you're about to do and why.
- Keep code **simple and readable, intern level**, inside the structure above: plain functions, clear names, no clever tricks, no unnecessary abstractions.
- Work on **one task at a time**. After each task, stop and tell me what changed and how to try it.
- **Keep `README.md` minimal**: only the commands to launch the project. Update it only when those change, and run every command in it before saying it works.
- Write tests first where there is behavior to test (pytest for backend).
- **Never run `git commit`, `git push`, `git merge` or any other command that changes git history.** I make all commits myself.
  When a task is done, suggest a commit message and the files to include, then stop.
- If a skill or plan step says to commit, skip that step and give me the suggested commit message instead.
- Never scrape Facebook, Instagram or X. Only use official APIs and public feeds, and respect rate limits.
- Never commit secrets. API keys go in `.env` (listed in `.gitignore`).