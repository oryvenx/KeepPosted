# Keep Posted

A personal mobile app that collects tech posts, groups them into topics, summarizes them and explains why they matter to me.

## Launch

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [PDM](https://pdm-project.org).

The first time, create the settings file and fill in its empty values:

```bash
cp .env.example .env
```

Start the database and the API:

```bash
docker compose up -d --build
```

Collect and summarize the latest posts:

```bash
cd backend
pdm install
pdm run python -m src.pipeline
```

The API is at http://127.0.0.1:8000/docs.
