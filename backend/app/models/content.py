import enum
import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedModel


class Difficulty(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(str, enum.Enum):
    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    FILL_BLANK = "fill_blank"


class Subject(TimestampedModel):
    __tablename__ = "subjects"

    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(128), nullable=False)
    name_am: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    icon: Mapped[str] = mapped_column(String(16), default="📚", nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_am: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    levels: Mapped[list["LearningLevel"]] = relationship(back_populates="subject")
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="subject")
    questions: Mapped[list["Question"]] = relationship(back_populates="subject")
    stories: Mapped[list["Story"]] = relationship(back_populates="subject")


class LearningLevel(TimestampedModel):
    __tablename__ = "learning_levels"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    min_age: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    max_age: Mapped[int] = mapped_column(Integer, default=16, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="levels")
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="level")


class Lesson(TimestampedModel):
    __tablename__ = "lessons"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    level_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_levels.id", ondelete="SET NULL")
    )
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_am: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    content_en: Mapped[str] = mapped_column(Text, nullable=False)
    content_am: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(
        Enum(Difficulty, native_enum=False, length=10), default=Difficulty.EASY, nullable=False
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="lessons")
    level: Mapped[LearningLevel | None] = relationship(back_populates="lessons")
    questions: Mapped[list["Question"]] = relationship(back_populates="lesson")
    progress: Mapped[list["LearningProgress"]] = relationship(back_populates="lesson")


class Question(TimestampedModel):
    __tablename__ = "questions"

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="SET NULL")
    )
    level_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_levels.id", ondelete="SET NULL")
    )
    type: Mapped[QuestionType] = mapped_column(
        Enum(QuestionType, native_enum=False, length=20), default=QuestionType.MCQ, nullable=False
    )
    question_en: Mapped[str] = mapped_column(Text, nullable=False)
    question_am: Mapped[str] = mapped_column(Text, default="", nullable=False)
    explanation_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    explanation_am: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(
        Enum(Difficulty, native_enum=False, length=10), default=Difficulty.EASY, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="questions")
    lesson: Mapped[Lesson | None] = relationship(back_populates="questions")
    options: Mapped[list["AnswerOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="AnswerOption.sort_order"
    )


class AnswerOption(TimestampedModel):
    __tablename__ = "answer_options"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    text_en: Mapped[str] = mapped_column(String(300), nullable=False)
    text_am: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    question: Mapped[Question] = relationship(back_populates="options")
