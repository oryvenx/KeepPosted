# Keep Posted — Design

Date: 2026-12-13
Status: draft, waiting for approval

## 1. Intent and the why

**Keep Posted** is a personal mobile app that helps me discover **new tools and discussions** in tech that I don't know exist yet.
The hard part of staying updated is "unknown unknowns": you can't search for a tool you've never heard of.
The app collects posts from several tech sites, groups posts about the same thing into **topics**,
summarizes each topic, and explains **why it matters to me** based on what I work on and want to learn.

It is also a **learning project**: I build the main parts myself (collecting, grouping, summarizing, the app).

Example of the insight I want:
> "New tool *xyz* is getting attention on Hacker News and Reddit. It makes it easy to monitor all services
> in a backend. Interesting for you because it removes a lot of the setup you'd need for your NestJS microservices."

## 2. Goals

- Surface new and fast-growing tools and discussions in **AI, DevOps and software engineering**.
- A small **"Beyond your areas"** section: 2–3 items per day that are taking off across all of tech.
- A scrollable **feed of topics** I open whenever I like and dig into.
- For each topic: what it is, why people talk about it, key points, links to the original posts,
  and a **personal insight** ("why this matters to you").
- Personal insights come from a **profile text I write myself** in the app (my stack, what I'm working on, what I want to learn).
- Single user (me). No sign-up.

## 3. Non-goals (v1)

- Facebook, Instagram and X: no usable public access, and scraping breaks their rules. Not included.
- Multiple users, accounts, sharing.
- Reading my GitHub to guess my stack (maybe later).
- Push notifications, offline mode, search.

## 4. Anti-goals (failure even if it "works")

- A feed full of old news or noise unrelated to my areas.
- Generic summaries with no "why it matters to me".
- Breaking a site's terms of use, or getting blocked by it.
- Code too complex for me to understand: the code must stay simple and readable (intern level).
  Clean structure and best practices are there to help with that, not to add complexity.

## 5. Constraints

- Only sources with an official API or public feed. One exception: for each summarized topic, we read the linked page's own
  link-preview description, so the summary doesn't rely on comments alone. Never on Facebook, Instagram or X.
- Running costs stay at zero: summaries use Groq's free tier. It is limited (1,000 requests a day and 8,000 tokens a minute
  on 2026-12-13), so only write summaries for topics that pass a threshold.
- Respect each API's rate limits.
- All credentials and API keys live in `.env`, never in the code or in `compose.yaml`.
- Nothing is open to the whole network: the API and database ports are published on `127.0.0.1` only.

## 6. Approaches considered

| Approach | Trade-off |
|---|---|
| **A. Python (FastAPI) backend + Expo (React Native) app** — chosen | Python is the main language for AI work, so the most useful learning. Expo is close to React, which I know. Two languages. |
| B. All TypeScript (NestJS + Expo) | One language, already known, but less new learning and weaker AI tooling. |
| C. No own server (GitHub Action + Supabase) | Cheapest and simplest, but little backend learning. |

**Picked: A**, because it teaches the AI skills this project is about and reuses my React knowledge.

## 7. How it works

```
[Collector] --posts--> [PostgreSQL] --> [Grouper] --topics--> [Writer (AI)] --> [API] --> [Mobile app]
   every few hours                        embeddings              summaries, labels, insight
```

The backend code is split in layers, each with one job:

| Layer | Job |
|---|---|
| Routers | Receive HTTP requests, return responses |
| Services | The logic: collecting, grouping, writing, building the feed |
| Repositories | The only place that reads and writes the database, with the SQLAlchemy ORM |
| Clients | Call outside APIs such as Hacker News |

Tables are defined as SQLAlchemy models, and every change to them is an Alembic migration.

### 7.1 Collector
Runs on a schedule and saves new posts (title, url, text excerpt, source, score, comment count, created time).
Never saves the same post twice (unique on source + external id).

Sources v1:
- Hacker News (official API)
- Reddit (official API), e.g. r/MachineLearning, r/LocalLLaMA, r/devops, r/kubernetes, r/programming, r/ExperiencedDevs
- Stack Overflow (official API), by tags such as `docker`, `kubernetes`, `llm`, `fastapi`
- GitHub: recently created repositories gaining stars (GitHub search API)
- dev.to (official API)
- RSS feeds of engineering blogs (a list in a config file)

The subreddit, tag and RSS lists live in a config file so I can change them without touching code.

### 7.2 Grouper
- Turns each post into an embedding (a vector representing its meaning).
- Compares a new post with topics active in the last 7 days. If it's similar enough to one, it joins that topic; otherwise it starts a new topic.
- Classifies each topic into: AI, DevOps, Software engineering, or Other.

### 7.3 Labels and ranking (simple rules)
- **New**: topic first seen in the last 7 days and mentions something not seen before.
- **Rising**: many more posts / points in the last 24h than the day before.
- **Debated**: many comments compared with its score.
- Ranking favors topics seen on **several different sources**, then growth, then relevance to my profile.
- "Other" topics only show in "Beyond your areas" if they appear on 3+ sources; max 3 per day.

### 7.4 Writer (AI)
For topics that pass the threshold, an AI model writes:
- a one-line title and a short "what is this"
- why people are talking about it
- 3–5 key points from the discussion
- a personal insight, using my profile text

It rewrites the summary only when the topic has grown noticeably, to limit cost.

### 7.5 API
A small FastAPI app, protected by one secret key (single user):
- `GET /feed` — ranked topics with label, area, sources, time
- `GET /topics/{id}` — full summary, key points, insight, links to original posts
- `GET /profile`, `PUT /profile` — my profile text

### 7.6 Mobile app (Expo)
Three screens:

```
Feed                          Topic detail                  Profile
┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
│ 🔥 Rising · AI        │      │ xyz — agent framework │      │ About me             │
│ xyz — open-source...  │ tap  │ What it is ...        │      │ Backend: NestJS,     │
│ HN · Reddit · GitHub  │ ───> │ Why people talk ...   │      │ Docker. Learning:    │
├──────────────────────┤      │ Key points • • •      │      │ Kubernetes, LLMs...  │
│ 💬 Debated · DevOps   │      │ 💡 Why it matters to  │      │                      │
│ ...                  │      │    you ...            │      │ [Save]               │
├──────────────────────┤      │ Sources: links        │      └──────────────────────┘
│ 🌍 Beyond your areas  │      └──────────────────────┘
└──────────────────────┘
```
Pull down to refresh the feed.

## 8. Decided by me (the user)
- Areas: AI, DevOps, software engineering, plus a small "Beyond your areas" section.
- A feed I scroll and dig into, not a fixed daily briefing.
- Insights based on a profile text I write (option A), not on reading GitHub.
- Stack approach A: Python backend + React Native app.
- It's a learning project.
- The app is called **Keep Posted**.
- I make all git commits myself. The AI never commits.
- Database access with the SQLAlchemy ORM (async), not hand-written SQL.
- Credentials only in `.env`, and no port open to the whole network.
- Summaries with Groq instead of Claude, because it is free.
- Python packages managed with PDM, not `requirements.txt`.
- Clean code, a layered structure and design best practices from now on. Detailed rules are in `CLAUDE.md`.
- Tests run on a separate PostgreSQL database, because SQLite has no pgvector. Logging uses loguru.

## 9. Calls made by Claude (easy to change)
- Topics as cards, with labels Rising / New / Debated; multi-source topics rank higher.
- Just for me, sign in can be enable with face recognition
- Collect every 3 hours.
- PostgreSQL with the `pgvector` extension to store embeddings.
- Embeddings with a free local model (`sentence-transformers`); summaries with the Groq API (free tier, model `openai/gpt-oss-120b`).
- Simple scheduling inside the backend (e.g. APScheduler) rather than a separate job system.
- Run everything with Docker Compose locally; deploy on one small server later.
- Until then, the app runs in the iOS simulator on my Mac. A real phone can't reach a port bound to `127.0.0.1`,
  so that needs a secure way in, to be chosen (for example a private VPN, or the deployed server with HTTPS).

## 10. Left to the builder
- Exact similarity threshold for grouping, and the ranking numbers (tune by looking at real data).
- Exact prompt wording for the Writer.
- Database table design.
- Hosting provider.

## 11. Suggested milestones
1. **Thin slice**: Hacker News only → save posts → group → summarize → `GET /feed` → app shows a simple list.
2. Add the other sources.
3. Labels, ranking, areas and "Beyond your areas".
4. Profile screen and personal insights.
5. Topic detail screen polish.
6. Deploy and run on a schedule.