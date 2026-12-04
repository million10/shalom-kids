import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import LearnerProfile, ParentAccount, ParentLearnerRelationship, User
from app.services import user_service


def _generate_code() -> str:
    return secrets.token_hex(3).upper()


async def create_link_code(
    session: AsyncSession, learner: LearnerProfile
) -> ParentLearnerRelationship:
    """Learner generates a code a parent can use to link to this profile."""
    result = await session.execute(
        select(ParentLearnerRelationship).where(
            ParentLearnerRelationship.learner_profile_id == learner.id,
            ParentLearnerRelationship.status == "pending",
        )
    )
    rel = result.scalar_one_or_none()
    if rel is None:
        rel = ParentLearnerRelationship(
            parent_id=None,  # filled on approval
            learner_profile_id=learner.id,
            link_code=_generate_code(),
            status="pending",
        )
        session.add(rel)
    else:
        rel.link_code = _generate_code()
    await session.flush()
    return rel


async def approve_link(
    session: AsyncSession, parent: ParentAccount, code: str
) -> LearnerProfile | None:
    result = await session.execute(
        select(ParentLearnerRelationship)
        .where(
            ParentLearnerRelationship.link_code == code.upper(),
            ParentLearnerRelationship.status == "pending",
        )
        .options(selectinload(ParentLearnerRelationship.learner))
    )
    rel = result.scalar_one_or_none()
    if rel is None:
        return None
    rel.parent_id = parent.id
    rel.status = "approved"
    rel.link_code = None
    await session.flush()
    return rel.learner


async def linked_children(session: AsyncSession, parent: ParentAccount) -> list[LearnerProfile]:
    result = await session.execute(
        select(LearnerProfile)
        .join(
            ParentLearnerRelationship,
            ParentLearnerRelationship.learner_profile_id == LearnerProfile.id,
        )
        .where(
            ParentLearnerRelationship.parent_id == parent.id,
            ParentLearnerRelationship.status == "approved",
        )
        .options(selectinload(LearnerProfile.user))
    )
    return list(result.scalars())
