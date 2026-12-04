"""Admin CRUD API for content management.

Auth: X-Admin-Key header must match API_SECRET_KEY env var.
This is a lightweight guard for the admin dashboard; replace with
JWT role-based auth in production.
"""

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.session import async_session_factory
from app.models import (
    Achievement,
    AnswerOption,
    Difficulty,
    LearningLevel,
    Lesson,
    Question,
    QuestionType,
    Story,
    Subject,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


async def get_db():
    async with async_session_factory() as session:
        yield session


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    expected = get_settings().api_secret_key
    if not x_admin_key or x_admin_key != expected:
        raise HTTPException(status_code=401, detail="Invalid admin key")


# ---------- Stats & Learners ----------

@router.get("/stats", dependencies=[Depends(require_admin)])
async def admin_stats(db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy import func

    from app.models import LearnerProfile, ParentAccount, QuizAttempt, Story

    async def count(model) -> int:
        return (await db.execute(select(func.count()).select_from(model))).scalar_one()

    return {
        "learners": await count(LearnerProfile),
        "parents": await count(ParentAccount),
        "subjects": await count(Subject),
        "lessons": await count(Lesson),
        "stories": await count(Story),
        "quiz_attempts": await count(QuizAttempt),
    }


@router.get("/learners", dependencies=[Depends(require_admin)])
async def admin_learners(db: AsyncSession = Depends(get_db)) -> list[dict]:
    from app.models import LearnerProfile
    from app.services import quiz_service

    result = await db.execute(select(LearnerProfile))
    learners = result.scalars().all()
    out = []
    for lp in learners:
        stats = await quiz_service.learner_stats(db, lp)
        out.append({
            "id": str(lp.id),
            "display_name": lp.display_name,
            "age_group": lp.age_group.value,
            "stars": stats["stars"],
            "level": stats["level"],
            "quizzes_taken": stats["quizzes_taken"],
            "lessons_completed": stats["lessons_completed"],
        })
    return out


# ---------- Subjects ----------

class SubjectIn(BaseModel):
    slug: str = Field(min_length=1, max_length=50)
    name_en: str
    name_am: str = ""
    icon: str = "📚"
    description_en: str = ""
    description_am: str = ""
    is_active: bool = True


@router.get("/subjects", dependencies=[Depends(require_admin)])
async def admin_list_subjects(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(Subject).order_by(Subject.name_en))
    return [
        {"id": str(s.id), "slug": s.slug, "name_en": s.name_en, "name_am": s.name_am,
         "icon": s.icon, "is_active": s.is_active}
        for s in result.scalars()
    ]


@router.post("/subjects", status_code=201, dependencies=[Depends(require_admin)])
async def admin_create_subject(data: SubjectIn, db: AsyncSession = Depends(get_db)) -> dict:
    exists = await db.execute(select(Subject).where(Subject.slug == data.slug))
    if exists.scalar_one_or_none():
        raise HTTPException(409, "Subject slug already exists")
    subject = Subject(**data.model_dump())
    db.add(subject)
    await db.commit()
    return {"id": str(subject.id)}


@router.put("/subjects/{subject_id}", dependencies=[Depends(require_admin)])
async def admin_update_subject(subject_id: uuid.UUID, data: SubjectIn, db: AsyncSession = Depends(get_db)) -> dict:
    subject = await db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(404, "Subject not found")
    for k, v in data.model_dump().items():
        setattr(subject, k, v)
    await db.commit()
    return {"ok": True}


@router.delete("/subjects/{subject_id}", dependencies=[Depends(require_admin)])
async def admin_delete_subject(subject_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    subject = await db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(404, "Subject not found")
    await db.delete(subject)
    await db.commit()
    return {"ok": True}


# ---------- Lessons ----------

class LessonIn(BaseModel):
    subject_id: uuid.UUID
    level_id: uuid.UUID | None = None
    title_en: str
    title_am: str = ""
    content_en: str
    content_am: str = ""
    difficulty: Difficulty = Difficulty.EASY
    sort_order: int = 0
    is_published: bool = True


@router.get("/lessons", dependencies=[Depends(require_admin)])
async def admin_list_lessons(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(Lesson).order_by(Lesson.sort_order))
    return [
        {"id": str(l.id), "subject_id": str(l.subject_id), "title_en": l.title_en,
         "title_am": l.title_am, "difficulty": l.difficulty.value,
         "is_published": l.is_published, "sort_order": l.sort_order}
        for l in result.scalars()
    ]


@router.post("/lessons", status_code=201, dependencies=[Depends(require_admin)])
async def admin_create_lesson(data: LessonIn, db: AsyncSession = Depends(get_db)) -> dict:
    lesson = Lesson(**data.model_dump())
    db.add(lesson)
    await db.commit()
    return {"id": str(lesson.id)}


@router.put("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
async def admin_update_lesson(lesson_id: uuid.UUID, data: LessonIn, db: AsyncSession = Depends(get_db)) -> dict:
    lesson = await db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    for k, v in data.model_dump().items():
        setattr(lesson, k, v)
    await db.commit()
    return {"ok": True}


@router.delete("/lessons/{lesson_id}", dependencies=[Depends(require_admin)])
async def admin_delete_lesson(lesson_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    lesson = await db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    await db.delete(lesson)
    await db.commit()
    return {"ok": True}


# ---------- Questions ----------

class OptionIn(BaseModel):
    text_en: str
    text_am: str = ""
    is_correct: bool = False
    sort_order: int = 0


class QuestionIn(BaseModel):
    subject_id: uuid.UUID
    lesson_id: uuid.UUID | None = None
    type: QuestionType = QuestionType.MCQ
    question_en: str
    question_am: str = ""
    explanation_en: str = ""
    explanation_am: str = ""
    difficulty: Difficulty = Difficulty.EASY
    is_active: bool = True
    options: list[OptionIn] = []


@router.get("/questions", dependencies=[Depends(require_admin)])
async def admin_list_questions(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(Question))
    return [
        {"id": str(q.id), "subject_id": str(q.subject_id), "type": q.type.value,
         "question_en": q.question_en, "difficulty": q.difficulty.value,
         "is_active": q.is_active, "options_count": len(q.options)}
        for q in result.scalars()
    ]


@router.post("/questions", status_code=201, dependencies=[Depends(require_admin)])
async def admin_create_question(data: QuestionIn, db: AsyncSession = Depends(get_db)) -> dict:
    payload = data.model_dump()
    options = payload.pop("options", [])
    question = Question(**payload)
    db.add(question)
    await db.flush()
    for opt in options:
        db.add(AnswerOption(question_id=question.id, **opt))
    await db.commit()
    return {"id": str(question.id)}


@router.delete("/questions/{question_id}", dependencies=[Depends(require_admin)])
async def admin_delete_question(question_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    question = await db.get(Question, question_id)
    if question is None:
        raise HTTPException(404, "Question not found")
    await db.delete(question)
    await db.commit()
    return {"ok": True}


# ---------- Stories ----------

class StoryIn(BaseModel):
    subject_id: uuid.UUID | None = None
    title_en: str
    title_am: str = ""
    content_en: str
    content_am: str = ""
    age_group: str | None = None
    difficulty: Difficulty = Difficulty.EASY
    moral_en: str = ""
    moral_am: str = ""
    is_published: bool = True


@router.get("/stories", dependencies=[Depends(require_admin)])
async def admin_list_stories(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(Story))
    return [
        {"id": str(s.id), "title_en": s.title_en, "title_am": s.title_am,
         "difficulty": s.difficulty.value, "is_published": s.is_published}
        for s in result.scalars()
    ]


@router.post("/stories", status_code=201, dependencies=[Depends(require_admin)])
async def admin_create_story(data: StoryIn, db: AsyncSession = Depends(get_db)) -> dict:
    payload = data.model_dump()
    if payload.get("age_group"):
        from app.models import AgeGroup

        payload["age_group"] = AgeGroup(payload["age_group"])
    story = Story(**payload)
    db.add(story)
    await db.commit()
    return {"id": str(story.id)}


@router.delete("/stories/{story_id}", dependencies=[Depends(require_admin)])
async def admin_delete_story(story_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    story = await db.get(Story, story_id)
    if story is None:
        raise HTTPException(404, "Story not found")
    await db.delete(story)
    await db.commit()
    return {"ok": True}


# ---------- Achievements ----------

@router.get("/achievements", dependencies=[Depends(require_admin)])
async def admin_list_achievements(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.execute(select(Achievement))
    return [
        {"id": str(a.id), "code": a.code, "name_en": a.name_en, "icon": a.icon,
         "stars_reward": a.stars_reward}
        for a in result.scalars()
    ]
