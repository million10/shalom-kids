import uuid
from datetime import datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Achievement,
    Difficulty,
    LearnerProfile,
    LearnerReward,
    LearningProgress,
    QuizAnswer,
    QuizAttempt,
    Question,
)
from app.services import content_service

QUIZ_LENGTH = 5
STARS_PER_CORRECT = 2
STARS_PER_LEVEL = 50
DAILY_STAR_GOAL = 10
QUIZ_COUNT_FOR_ACHIEVEMENT = 5


async def start_quiz(
    session: AsyncSession, learner: LearnerProfile, subject_id: uuid.UUID, difficulty: Difficulty | None = None
) -> tuple[QuizAttempt, list[Question]]:
    questions = await content_service.random_questions(
        session, subject_id, limit=QUIZ_LENGTH, difficulty=difficulty
    )
    attempt = QuizAttempt(
        learner_profile_id=learner.id,
        subject_id=subject_id,
        total=len(questions),
    )
    session.add(attempt)
    await session.flush()
    return attempt, questions


async def answer_question(
    session: AsyncSession,
    attempt_id: uuid.UUID,
    question: Question,
    selected_option_id: uuid.UUID | None = None,
    answer_text: str | None = None,
) -> bool:
    attempt = await session.get(QuizAttempt, attempt_id)
    if attempt is None:
        return False
    correct = False
    if question.type.value == "fill_blank":
        correct_option = next((o for o in question.options if o.is_correct), None)
        correct = bool(
            correct_option
            and answer_text
            and answer_text.strip().lower() == correct_option.text_en.strip().lower()
        )
    else:
        correct_option = next((o for o in question.options if o.is_correct), None)
        correct = bool(
            correct_option and selected_option_id == correct_option.id
        )

    session.add(
        QuizAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            selected_option_id=selected_option_id,
            answer_text=answer_text,
            is_correct=correct,
        )
    )
    if correct:
        attempt.score += 1
    return correct


async def finish_quiz(session: AsyncSession, attempt: QuizAttempt, learner: LearnerProfile) -> dict:
    attempt.finished_at = datetime.now(timezone.utc)
    stars = attempt.score * STARS_PER_CORRECT
    attempt.stars_earned = stars
    learner.stars += stars
    learner.level = 1 + learner.stars // STARS_PER_LEVEL

    achievements_earned = await check_and_award_achievements(session, learner, attempt)
    await session.flush()

    return {
        "score": attempt.score,
        "total": attempt.total,
        "stars_earned": stars,
        "total_stars": learner.stars,
        "achievements": achievements_earned,
    }


async def check_and_award_achievements(
    session: AsyncSession,
    learner: LearnerProfile,
    last_attempt: QuizAttempt | None = None,
) -> list[Achievement]:
    earned = []
    existing = {
        r.achievement.code
        for r in (
            await session.execute(
                select(LearnerReward).where(LearnerReward.learner_profile_id == learner.id)
            )
        ).scalars()
    }
    quizzes_taken = (
        await session.execute(
            select(func.count())
            .select_from(QuizAttempt)
            .where(QuizAttempt.learner_profile_id == learner.id)
        )
    ).scalar_one()
    lessons_done = await _completed_lesson_count(session, learner)

    for ach in (
        await session.execute(select(Achievement))
    ).scalars():
        if ach.code in existing:
            continue
        if ach.code == "first_star" and learner.stars >= 1:
            qualifies = True
        elif ach.code == "star_collector" and learner.stars >= 50:
            qualifies = True
        elif ach.code == "quiz_master" and learner.level >= 3:
            qualifies = True
        elif ach.code == "book_worm" and lessons_done >= 3:
            qualifies = True
        elif ach.code == "perfect_quiz" and last_attempt and last_attempt.total > 0 and last_attempt.score == last_attempt.total:
            qualifies = True
        elif ach.code == "quiz_enthusiast" and quizzes_taken >= QUIZ_COUNT_FOR_ACHIEVEMENT:
            qualifies = True
        elif ach.code == "lesson_explorer" and lessons_done >= 1:
            qualifies = True
        else:
            qualifies = False
        if qualifies:
            session.add(
                LearnerReward(
                    learner_profile_id=learner.id,
                    achievement_id=ach.id,
                    stars_awarded=ach.stars_reward,
                )
            )
            learner.stars += ach.stars_reward
            earned.append(ach)
    await session.flush()
    return earned


async def _completed_lesson_count(session: AsyncSession, learner: LearnerProfile) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(LearningProgress)
        .where(LearningProgress.learner_profile_id == learner.id)
    )
    return result.scalar_one()


async def mark_lesson_complete(
    session: AsyncSession,
    learner: LearnerProfile,
    lesson_id: uuid.UUID,
    quiz_score: int | None = None,
) -> LearningProgress:
    existing = await session.execute(
        select(LearningProgress).where(
            LearningProgress.learner_profile_id == learner.id,
            LearningProgress.lesson_id == lesson_id,
        )
    )
    progress = existing.scalar_one_or_none()
    if progress is None:
        progress = LearningProgress(
            learner_profile_id=learner.id,
            lesson_id=lesson_id,
            quiz_score=quiz_score,
            stars_earned=5,
        )
        session.add(progress)
        learner.stars += 5
    else:
        progress.quiz_score = quiz_score
    await check_and_award_achievements(session, learner)
    await session.flush()
    return progress


async def daily_stats(session: AsyncSession, learner: LearnerProfile) -> dict:
    """Today's activity for the daily learning goal."""
    today = datetime.now(timezone.utc).date()
    day_start = datetime.combine(today, time.min, tzinfo=timezone.utc)

    quizzes_today = (
        await session.execute(
            select(func.count())
            .select_from(QuizAttempt)
            .where(
                QuizAttempt.learner_profile_id == learner.id,
                QuizAttempt.started_at >= day_start,
            )
        )
    ).scalar_one()

    stars_today = (
        await session.execute(
            select(func.coalesce(func.sum(QuizAttempt.stars_earned), 0))
            .where(
                QuizAttempt.learner_profile_id == learner.id,
                QuizAttempt.started_at >= day_start,
            )
        )
    ).scalar_one()

    return {
        "quizzes_today": quizzes_today,
        "stars_today": stars_today,
        "daily_goal": DAILY_STAR_GOAL,
        "goal_met": stars_today >= DAILY_STAR_GOAL,
    }


async def learner_stats(session: AsyncSession, learner: LearnerProfile) -> dict:
    attempts = (
        await session.execute(
            select(QuizAttempt).where(QuizAttempt.learner_profile_id == learner.id)
        )
    ).scalars().all()
    lessons_done = await _completed_lesson_count(session, learner)
    rewards = (
        await session.execute(
            select(LearnerReward)
            .where(LearnerReward.learner_profile_id == learner.id)
            .options(selectinload(LearnerReward.achievement))
        )
    ).scalars().all()
    avg_score = (
        sum(a.score / a.total * 100 for a in attempts if a.total) / len(attempts)
        if attempts
        else 0
    )
    daily = await daily_stats(session, learner)
    return {
        "stars": learner.stars,
        "level": learner.level,
        "quizzes_taken": len(attempts),
        "lessons_completed": lessons_done,
        "average_score": round(avg_score, 1),
        "achievements": [r.achievement for r in rewards],
        **daily,
    }
