import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    AgeGroup,
    Difficulty,
    LearningLevel,
    Lesson,
    Question,
    QuestionType,
    Story,
    Subject,
)


async def list_subjects(session: AsyncSession) -> list[Subject]:
    result = await session.execute(
        select(Subject).where(Subject.is_active.is_(True)).order_by(Subject.name_en)
    )
    return list(result.scalars())


async def get_subject_by_slug(session: AsyncSession, slug: str) -> Subject | None:
    result = await session.execute(select(Subject).where(Subject.slug == slug))
    return result.scalar_one_or_none()


async def get_levels_for_subject(session: AsyncSession, subject_id: uuid.UUID) -> list[LearningLevel]:
    result = await session.execute(
        select(LearningLevel)
        .where(LearningLevel.subject_id == subject_id)
        .order_by(LearningLevel.sort_order)
    )
    return list(result.scalars())


async def list_lessons(
    session: AsyncSession,
    subject_id: uuid.UUID,
    level_id: uuid.UUID | None = None,
) -> list[Lesson]:
    stmt = (
        select(Lesson)
        .where(Lesson.subject_id == subject_id, Lesson.is_published.is_(True))
        .order_by(Lesson.sort_order)
    )
    if level_id:
        stmt = stmt.where((Lesson.level_id == level_id) | (Lesson.level_id.is_(None)))
    result = await session.execute(stmt)
    return list(result.scalars())


async def get_lesson(session: AsyncSession, lesson_id: uuid.UUID) -> Lesson | None:
    result = await session.execute(
        select(Lesson)
        .where(Lesson.id == lesson_id)
        .options(selectinload(Lesson.subject))
    )
    return result.scalar_one_or_none()


async def random_questions(
    session: AsyncSession,
    subject_id: uuid.UUID,
    limit: int = 5,
    difficulty: Difficulty | None = None,
    level_id: uuid.UUID | None = None,
) -> list[Question]:
    stmt = (
        select(Question)
        .where(Question.subject_id == subject_id, Question.is_active.is_(True))
        .options(selectinload(Question.options))
        .order_by(func.random())
        .limit(limit)
    )
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    if level_id:
        stmt = stmt.where((Question.level_id == level_id) | (Question.level_id.is_(None)))
    result = await session.execute(stmt)
    return list(result.scalars())


async def get_question(session: AsyncSession, question_id: uuid.UUID) -> Question | None:
    result = await session.execute(
        select(Question)
        .where(Question.id == question_id)
        .options(selectinload(Question.options))
    )
    return result.scalar_one_or_none()


async def list_stories(
    session: AsyncSession, age_group: AgeGroup | None = None, limit: int = 20
) -> list[Story]:
    stmt = (
        select(Story)
        .where(Story.is_published.is_(True))
        .order_by(Story.created_at.desc())
        .limit(limit)
    )
    if age_group:
        stmt = stmt.where((Story.age_group == age_group) | (Story.age_group.is_(None)))
    result = await session.execute(stmt)
    return list(result.scalars())


async def get_story(session: AsyncSession, story_id: uuid.UUID) -> Story | None:
    result = await session.execute(select(Story).where(Story.id == story_id))
    return result.scalar_one_or_none()
