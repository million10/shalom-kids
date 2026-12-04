import enum
import uuid

from sqlalchemy import BigInteger, Boolean, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedModel


class UserRole(str, enum.Enum):
    LEARNER = "learner"
    PARENT = "parent"
    ADMIN = "admin"


class AgeGroup(str, enum.Enum):
    EARLY = "4-6"
    PRIMARY = "7-9"
    INTERMEDIATE = "10-12"
    ADVANCED = "13-16"


AGE_GROUP_LABELS = {
    AgeGroup.EARLY: "Ages 4-6 (Early Learners)",
    AgeGroup.PRIMARY: "Ages 7-9 (Primary Learners)",
    AgeGroup.INTERMEDIATE: "Ages 10-12 (Intermediate Learners)",
    AgeGroup.ADVANCED: "Ages 13-16 (Advanced Young Learners)",
}


class User(TimestampedModel):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str | None] = mapped_column(String(128))
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False, length=20), default=UserRole.LEARNER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    learner_profile: Mapped["LearnerProfile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    parent_account: Mapped["ParentAccount"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    settings: Mapped["UserSettings"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class LearnerProfile(TimestampedModel):
    __tablename__ = "learner_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    age_group: Mapped[AgeGroup] = mapped_column(
        Enum(AgeGroup, native_enum=False, length=20), default=AgeGroup.PRIMARY, nullable=False
    )
    preferred_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped[User] = relationship(back_populates="learner_profile")
    quiz_attempts: Mapped[list["QuizAttempt"]] = relationship(back_populates="learner")
    progress: Mapped[list["LearningProgress"]] = relationship(back_populates="learner")
    rewards: Mapped[list["LearnerReward"]] = relationship(back_populates="learner")
    sessions: Mapped[list["LearningSession"]] = relationship(back_populates="learner")


class ParentAccount(TimestampedModel):
    __tablename__ = "parent_accounts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    full_name: Mapped[str | None] = mapped_column(String(128))
    phone: Mapped[str | None] = mapped_column(String(32))

    user: Mapped[User] = relationship(back_populates="parent_account")
    relationships: Mapped[list["ParentLearnerRelationship"]] = relationship(back_populates="parent")


class ParentLearnerRelationship(TimestampedModel):
    __tablename__ = "parent_learner_relationships"

    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("parent_accounts.id", ondelete="CASCADE")
    )
    learner_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learner_profiles.id", ondelete="CASCADE"), nullable=False
    )
    link_code: Mapped[str | None] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)

    parent: Mapped[ParentAccount] = relationship(back_populates="relationships")
    learner: Mapped[LearnerProfile] = relationship()


class UserSettings(TimestampedModel):
    __tablename__ = "user_settings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    daily_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ai_tutor_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quiet_hours_start: Mapped[int] = mapped_column(Integer, default=21, nullable=False)
    quiet_hours_end: Mapped[int] = mapped_column(Integer, default=7, nullable=False)

    user: Mapped[User] = relationship(back_populates="settings")
