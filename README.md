# Keep Posted

A personal mobile app that collects tech posts, groups them into topics, summarizes them and explains why they matter to me.

## Set up

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/). Run everything from the root of the project.

1. Create your settings file:

   ```bash
   cp .env.example .env
   ```

2. Fill in `.env`. Git ignores this file: never commit it.

   | Setting | Value |
   |---|---|
   | `POSTGRES_PASSWORD` | The output of `openssl rand -hex 24` |
   | `API_KEY` | The output of `openssl rand -hex 32` |
   | `GROQ_API_KEY` | A free key from [console.groq.com/keys](https://console.groq.com/keys) |
   | The others | Keep the values from the example |

3. Build the backend. The first time takes several minutes:

   ```bash
   docker compose build api
   ```

4. Create the tables:

   ```bash
   docker compose run --rm api alembic upgrade head
   ```

5. Check that everything works:

   ```bash
   docker compose run --rm api python -m pytest
   ```

## Collect, group and summarize posts

```bash
docker compose run --rm api python -m src.pipeline
```

This saves the stories from the top 100 of Hacker News, groups the ones about the same thing into topics,
and asks Groq to summarize the most popular topics (at most 10 per run).
It takes about 30 seconds, and a bit longer the first time because it downloads the embedding model (about 90 MB).
You can run it as often as you like: a story you already have is updated, not saved twice.

To see the most popular ones:

```bash
docker compose exec db sh -c 'psql -U $POSTGRES_USER $POSTGRES_DB -c "SELECT title, score, comment_count FROM posts ORDER BY score DESC LIMIT 10"'
```

To read the summaries:

```bash
docker compose exec db sh -c 'psql -x -U $POSTGRES_USER $POSTGRES_DB -c "SELECT title, what_it_is, why_people_talk FROM topics WHERE title IS NOT NULL ORDER BY id DESC"'
```

To see the topics with more than one post (there are often none, because Hacker News already removes most duplicates):

```bash
docker compose exec db sh -c 'psql -U $POSTGRES_USER $POSTGRES_DB -c "SELECT topic_id, array_agg(title) FROM posts GROUP BY topic_id HAVING count(*) > 1"'
```

## Everyday commands

| To do this | Run this |
|---|---|
| Run the tests | `docker compose run --rm api python -m pytest` |
| Check the types | `docker compose run --rm api mypy src tests alembic/env.py` |
| Open the database | `docker compose exec db sh -c 'psql -U $POSTGRES_USER $POSTGRES_DB'` |
| Stop the containers (data is kept) | `docker compose stop` |

The tests use their own database, so they never touch your real data.

## Python packages

We use [PDM](https://pdm-project.org). It runs inside Docker, so you don't need to install it.

| To do this | Run this |
|---|---|
| Add a package | `docker compose run --rm api pdm add <package>` |
| Add a package only for development, such as a test tool | `docker compose run --rm api pdm add -dG dev <package>` |
| Remove a package | `docker compose run --rm api pdm remove <package>` |

Afterwards, run `docker compose build api` to install the change.

- `backend/pyproject.toml` lists the packages we chose.
- `backend/pdm.lock` lists the exact version of every package they need. PDM writes it: never edit it by hand, and always commit it with `pyproject.toml`.


## Change a table

1. Edit the class in `backend/src/models/`.
2. Generate the migration:

   ```bash
   docker compose run --rm api alembic revision --autogenerate -m "describe the change"
   ```

3. Read the new file in `backend/alembic/versions/` and fix it if needed. Alembic can miss things, such as a renamed column.
4. Apply it with `docker compose run --rm api alembic upgrade head`.

A test fails if you change a model and forget the migration.
