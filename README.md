# Leora Kids

An AI-powered educational Telegram bot for children — interactive lessons, quizzes, stories, progress tracking and rewards, in English and Amharic.

## Status

**Phases 1–6 implemented:**

- Telegram bot: main menu, subjects, lessons, quiz engine, stories, progress, settings
- AI tutor engine (rule-based now; OpenAI via `AI_PROVIDER=openai`)
- Gamification: stars, levels, daily goals, 7 achievements
- Parent linking: `/linkcode` → `/parentlink CODE` → `/childprogress`
- Daily reminder scheduler (APScheduler, quiet hours aware)
- FastAPI: public content API + key-protected admin CRUD API
- React + TypeScript + Tailwind admin dashboard (`frontend/`)

Remaining: webhook deployment hardening, JWT auth replacing the admin key, reports/analytics endpoints, expanded test coverage.

## Quick start (local dev)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
cp ..\.env.example .env         # then edit BOT_TOKEN
python -m app.seed              # create tables + sample content
python -m app.main              # start the bot (polling)
```

The bot uses SQLite by default (`DATABASE_URL` in `.env`). No token? The app starts but the bot stays idle — set `BOT_TOKEN` from [@BotFather](https://t.me/BotFather).

### Run the API too

```bash
uvicorn app.api.main:app --reload --port 8000
# GET http://localhost:8000/health
# GET http://localhost:8000/api/v1/subjects
```

## Docker

```bash
docker compose -f deployment/docker-compose.yml up --build
# Admin UI: http://localhost:8080 — backend API: http://localhost:8000
```

Postgres runs on port 5432. Set `BOT_TOKEN` in `.env` first.

## Project layout

```
backend/app/
  api/          FastAPI REST API (health, subjects, lessons, stories, progress)
  bot/          aiogram 3 bot: handlers, keyboards, states, middlewares
  ai/           TutorEngine — rule-based now, OpenAI provider ready
  core/         config + logging
  database/     async SQLAlchemy engine/session
  models/       users, learners, parents, content, quizzes, progress, stories
  services/     user/content/quiz business logic
  seed.py       sample educational content (EN/AM)
deployment/     docker-compose + nginx
migrations/     Alembic
```

## Bot commands

`/start` `/help` `/subjects` `/quiz` `/stories` `/progress` `/settings` `/parent` `/linkcode` `/parentlink` `/childprogress`

## Admin dashboard

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to :8000)
```

Sign in with `API_SECRET_KEY` from `.env`. Manage subjects, lessons, questions, stories and view learner stats.

## Switching to a real AI tutor

Set in `.env`:

```
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

The `OpenAITutor` enforces age-appropriate prompts and content filtering. Until a key is set, `RuleBasedTutor` provides safe offline responses built from lesson content.

## Tests

```bash
cd backend
pytest tests/ -v
```

## Documentation

See `documentation/` for architecture, database schema, API and deployment notes.
