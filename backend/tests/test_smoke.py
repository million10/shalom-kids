import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.base import Base
from app.services import content_service, quiz_service, user_service
from app.models import User


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()


@pytest.mark.asyncio
async def test_user_and_profile_creation(session):
    user = await user_service.get_or_create_user(session, 12345, "testuser", "Test")
    profile = await user_service.get_or_create_learner_profile(session, user, "Test")
    await session.commit()
    assert profile.stars == 0
    assert profile.user_id == user.id


@pytest.mark.asyncio
async def test_seeded_content_queries(session):
    # minimal content
    from app.models import Subject, Question, AnswerOption, QuestionType, Difficulty

    subject = Subject(slug="math", icon="🔢", name_en="Math", name_am="ሂሳብ")
    session.add(subject)
    await session.flush()
    q = Question(
        subject_id=subject.id,
        type=QuestionType.MCQ,
        question_en="What is 2+2?",
        difficulty=Difficulty.EASY,
    )
    session.add(q)
    await session.flush()
    session.add(AnswerOption(question_id=q.id, text_en="4", is_correct=True, sort_order=0))
    session.add(AnswerOption(question_id=q.id, text_en="5", is_correct=False, sort_order=1))
    await session.commit()

    subjects = await content_service.list_subjects(session)
    assert len(subjects) == 1
    questions = await content_service.random_questions(session, subject.id, limit=5)
    assert len(questions) == 1
    assert questions[0].options[0].is_correct is True


@pytest.mark.asyncio
async def test_parent_linking_flow(session):
    from app.models import LearnerProfile, ParentAccount
    from app.services import parent_service

    learner_user = await user_service.get_or_create_user(session, 111, "kid", "Kid")
    learner = await user_service.get_or_create_learner_profile(session, learner_user, "Kid")
    parent_user = await user_service.get_or_create_user(session, 222, "dad", "Dad")
    parent = await user_service.make_parent(session, parent_user, "Dad")
    await session.commit()

    rel = await parent_service.create_link_code(session, learner)
    await session.commit()
    assert rel.link_code

    linked = await parent_service.approve_link(session, parent, rel.link_code)
    await session.commit()
    assert linked is not None and linked.id == learner.id

    children = await parent_service.linked_children(session, parent)
    assert len(children) == 1


@pytest.mark.asyncio
async def test_daily_stats(session):
    from app.services import quiz_service

    user = await user_service.get_or_create_user(session, 333, "t", "T")
    learner = await user_service.get_or_create_learner_profile(session, user, "T")
    await session.commit()
    stats = await quiz_service.daily_stats(session, learner)
    assert stats["daily_goal"] == 10
    assert stats["stars_today"] == 0
