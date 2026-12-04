import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    AgeGroup,
    LearnerProfile,
    ParentAccount,
    User,
    UserRole,
    UserSettings,
)


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None = None,
    first_name: str | None = None,
) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, username=username, first_name=first_name)
        session.add(user)
        await session.flush()
        session.add(UserSettings(user_id=user.id))
    else:
        if username and user.username != username:
            user.username = username
        if first_name and user.first_name != first_name:
            user.first_name = first_name
    return user


async def get_learner_profile(
    session: AsyncSession, user_id: uuid.UUID
) -> LearnerProfile | None:
    result = await session.execute(
        select(LearnerProfile).where(LearnerProfile.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_or_create_learner_profile(
    session: AsyncSession, user: User, display_name: str | None = None
) -> LearnerProfile:
    profile = await get_learner_profile(session, user.id)
    if profile is None:
        profile = LearnerProfile(
            user_id=user.id,
            display_name=display_name or user.first_name or "Learner",
            age_group=AgeGroup.PRIMARY,
        )
        session.add(profile)
        await session.flush()
    return profile


async def update_age_group(
    session: AsyncSession, profile: LearnerProfile, age_group: AgeGroup
) -> None:
    profile.age_group = age_group


async def get_parent_account(session: AsyncSession, user_id: uuid.UUID) -> ParentAccount | None:
    result = await session.execute(
        select(ParentAccount).where(ParentAccount.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def make_parent(session: AsyncSession, user: User, full_name: str | None = None) -> ParentAccount:
    user.role = UserRole.PARENT
    result = await session.execute(
        select(ParentAccount).where(ParentAccount.user_id == user.id)
    )
    account = result.scalar_one_or_none()
    if account is None:
        account = ParentAccount(user_id=user.id, full_name=full_name)
        session.add(account)
        await session.flush()
    return account
