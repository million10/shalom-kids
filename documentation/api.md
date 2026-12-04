# API

Base: `http://localhost:8000` (FastAPI). Interactive docs at `/docs` when running uvicorn.

## Endpoints (Phase 1-2)

| Method | Path | Description |
|---|---|---|
| GET | /health | Health check |
| GET | /api/v1/subjects | List active subjects |
| GET | /api/v1/subjects/{slug}/lessons | Lessons for a subject |
| GET | /api/v1/stories | Published stories |
| GET | /api/v1/learners/{id}/progress | Learner stats (stars, quizzes, avg score) |

## Planned (later phases)

- JWT auth for parents/admins
- Content CRUD for admins (subjects, lessons, questions, stories)
- Reports: daily/weekly/monthly learning analytics
- Webhook endpoint for Telegram (`POST /telegram/webhook`) with secret verification
