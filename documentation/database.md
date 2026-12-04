# Database

PostgreSQL (production) / SQLite (dev). All tables use UUID primary keys and `created_at`/`updated_at` timestamps.

## Core tables

| Table | Purpose |
|---|---|
| users | Telegram users; role: learner/parent/admin |
| learner_profiles | Child profile: age group, language, stars, level |
| parent_accounts | Parent accounts linked to users |
| parent_learner_relationships | Parent↔child links with approval codes |
| user_settings | Language, reminders, AI toggle, quiet hours |

## Content tables

| Table | Purpose |
|---|---|
| subjects | English, Math, Science, Amharic, GK |
| learning_levels | Per-subject age bands |
| lessons | Bilingual lesson content (en/am) |
| questions / answer_options | Quiz items, MCQ / true-false / fill-blank |
| stories | Educational stories with morals |

## Progress tables

| Table | Purpose |
|---|---|
| quiz_attempts / quiz_answers | Quiz sessions and per-question results |
| learning_progress | Completed lessons + scores |
| achievements / learner_rewards | Badges and earned rewards |
| learning_sessions | Bot session telemetry |
| notifications | Reminder queue |
| audit_logs | Admin/security audit trail |

## Migrations

```bash
cd backend
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

For local dev, `python -m app.main` also runs `create_all` so tables exist without migrations.
