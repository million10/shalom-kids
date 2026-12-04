# Deployment

## Local development

See README → Quick start. SQLite + polling mode; no external services needed.

## Docker Compose (production-like)

```bash
cp .env.example .env   # set BOT_TOKEN, OPENAI_API_KEY if used
docker compose -f deployment/docker-compose.yml up --build -d
```

Services: `db` (Postgres 16), `backend` (bot + API). Nginx config in `deployment/nginx/` proxies `/api/` to the backend.

## Database migrations

```bash
docker compose exec backend alembic upgrade head
```

## Telegram webhook (production)

1. Set `WEBHOOK_URL=https://your-domain/api/telegram/webhook` and `WEBHOOK_SECRET`.
2. The bot registers the webhook on startup; route Telegram updates through nginx → FastAPI webhook handler (Phase 7).

## Backups

```bash
docker compose exec db pg_dump -U leora leora_kids > backup_$(date +%F).sql
```

Schedule daily dumps (cron) and store offsite. Retention policy for child data: delete learner profiles on parent request (to be implemented in Phase 5).

## Environment variables

All config via `.env` — see `.env.example`. Never commit real secrets.
