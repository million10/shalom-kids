"""FastAPI application: health checks + content/learner REST API.

Run standalone:  uvicorn app.api.main:app --port 8000
"""

import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin import router as admin_router
from app.core.config import get_settings
from app.database.session import async_session_factory
from app.models import (
    LearnerProfile,
    Lesson,
    ParentAccount,
    QuizAttempt,
    Story,
    Subject,
)
from app.services import content_service, quiz_service


async def get_db():
    async with async_session_factory() as session:
        yield session


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="Leora Kids API", version="0.1.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(admin_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "leora-kids"}


@app.get("/api/v1/subjects")
async def list_subjects(db: AsyncSession = Depends(get_db)) -> list[dict]:
    subjects = await content_service.list_subjects(db)
    return [
        {
            "id": str(s.id),
            "slug": s.slug,
            "name_en": s.name_en,
            "name_am": s.name_am,
            "icon": s.icon,
        }
        for s in subjects
    ]


@app.get("/api/v1/subjects/{slug}/lessons")
async def subject_lessons(slug: str, db: AsyncSession = Depends(get_db)) -> list[dict]:
    subject = await content_service.get_subject_by_slug(db, slug)
    if subject is None:
        raise HTTPException(404, "Subject not found")
    lessons = await content_service.list_lessons(db, subject.id)
    return [
        {
            "id": str(l.id),
            "title_en": l.title_en,
            "title_am": l.title_am,
            "difficulty": l.difficulty.value,
        }
        for l in lessons
    ]


@app.get("/api/v1/stories")
async def list_stories(db: AsyncSession = Depends(get_db)) -> list[dict]:
    stories = await content_service.list_stories(db)
    return [
        {
            "id": str(s.id),
            "title_en": s.title_en,
            "title_am": s.title_am,
            "difficulty": s.difficulty.value,
        }
        for s in stories
    ]


class ProgressOut(BaseModel):
    stars: int
    level: int
    quizzes_taken: int
    lessons_completed: int
    average_score: float


@app.get("/api/v1/learners/{learner_id}/progress", response_model=ProgressOut)
async def learner_progress(learner_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ProgressOut:
    learner = await db.get(LearnerProfile, learner_id)
    if learner is None:
        raise HTTPException(404, "Learner not found")
    from app.services import quiz_service

    stats = await quiz_service.learner_stats(db, learner)
    return ProgressOut(
        stars=stats["stars"],
        level=stats["level"],
        quizzes_taken=stats["quizzes_taken"],
        lessons_completed=stats["lessons_completed"],
        average_score=stats["average_score"],
    )
