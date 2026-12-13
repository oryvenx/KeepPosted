# Keep Posted

A personal mobile app that collects tech posts, groups them into topics, summarizes them and explains why they matter to me.

## Launch

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), [PDM](https://pdm-project.org), [Node.js](https://nodejs.org) and Xcode (for the iPhone simulator).

The first time, create the settings files and fill in their empty values (the API key is the same in both):

```bash
cp .env.example .env
cp mobile/.env.example mobile/.env.local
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

Start the app, from the root of the project:

```bash
cd mobile
npm install
npx expo start --ios
```
