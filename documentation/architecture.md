# Architecture

## Overview

Leora Kids is a modular monolith: a single Python backend hosting the Telegram bot (aiogram 3), a FastAPI REST API, background jobs, and a PostgreSQL database via async SQLAlchemy 2.0 + Alembic.

```
Telegram <-> aiogram Dispatcher <-> Handlers <-> Services <-> Repositories/Models <-> PostgreSQL
React Admin (later) <-> FastAPI <-> same services
```

## Layers

- **bot/** — aiogram routers per feature (start, lessons, quiz, stories, progress, misc), FSM states, inline keyboards, user-context middleware.
- **services/** — business logic: user profiles, content queries, quiz lifecycle, achievements/stars.
- **ai/** — `TutorEngine` abstraction. `RuleBasedTutor` (default, offline, safe) and `OpenAITutor` (activated by env). Content filtering applied in both.
- **models/** — SQLAlchemy declarative models grouped by domain: users/parents, content, learning/quiz/progress.
- **api/** — FastAPI app for dashboards and integrations.
- **database/** — async engine/session factory; SQLite default for dev, Postgres via `DATABASE_URL`.

## Data flow (quiz)

1. `quiz:start:<slug>` → `quiz:diff` → `quiz_service.start_quiz` picks N random questions.
2. Question IDs + attempt ID stored in FSM state.
3. Each `quiz:ans:` callback → `quiz_service.answer_question` records `QuizAnswer`, updates score.
4. Final question → `finish_quiz` computes stars, awards achievements, updates learner.

## Safety

- Age groups drive content selection and AI prompt tone.
- `FORBIDDEN_TOPICS` regex blocks unsafe topics in the tutor.
- No children-to-children messaging; parent linking uses codes (Phase 5).
- Secrets only via environment variables.
