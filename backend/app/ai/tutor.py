"""AI tutor engine.

Provides a provider-agnostic interface. The default `RuleBasedTutor` gives
age-appropriate, encouraging responses built from lesson content and subject
templates. Swap in `OpenAITutor` by setting AI_PROVIDER=openai and OPENAI_API_KEY.
"""

import logging
import re
import uuid
from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.text import esc
from app.models import AgeGroup, LearnerProfile, Lesson, Subject
from app.services import content_service

logger = logging.getLogger(__name__)

AGE_TONE = {
    AgeGroup.EARLY: "Use very short sentences, simple words, lots of encouragement, and one idea at a time.",
    AgeGroup.PRIMARY: "Use simple words and friendly examples a 7-9 year old understands.",
    AgeGroup.INTERMEDIATE: "Use clear explanations with examples and a little more depth.",
    AgeGroup.ADVANCED: "You may use richer vocabulary and encourage deeper reasoning.",
}

FORBIDDEN_TOPICS = re.compile(
    r"(violence|weapon|drugs|adult|sex|hate|kill|blood|gore)", re.IGNORECASE
)


class TutorEngine(ABC):
    @abstractmethod
    async def teach_lesson(self, session: AsyncSession, learner: LearnerProfile, lesson: Lesson) -> str:
        ...

    @abstractmethod
    async def answer_question(
        self,
        session: AsyncSession,
        learner: LearnerProfile,
        subject: Subject | None,
        user_message: str,
        lesson: Lesson | None = None,
    ) -> str:
        ...


class RuleBasedTutor(TutorEngine):
    """Safe, offline tutor used until an AI provider key is configured."""

    async def teach_lesson(
        self, session: AsyncSession, learner: LearnerProfile, lesson: Lesson
    ) -> str:
        content = lesson.content_am if learner.preferred_language == "am" else lesson.content_en
        title = lesson.title_am if learner.preferred_language == "am" else lesson.title_en
        prompt = (
            f"📖 *{esc(title)}*\n\n{esc(content)}\n\n"
            "---\n"
            "Try this: answer the quiz questions to practice what you learned! ⭐"
        )
        return self._guard(prompt, learner)

    async def answer_question(
        self,
        session: AsyncSession,
        learner: LearnerProfile,
        subject: Subject | None,
        user_message: str,
        lesson: Lesson | None = None,
    ) -> str:
        msg = user_message.strip()
        if FORBIDDEN_TOPICS.search(msg):
            return (
                "That's not something we talk about here in Leora Kids. 🌈\n"
                "Let's learn something fun instead — pick a subject from the menu!"
            )
        if not msg:
            return "Tell me what you'd like to learn, and I'll do my best to help! 😊"

        lang = learner.preferred_language
        subject_name = (
            (subject.name_am if lang == "am" else subject.name_en) if subject else "learning"
        )

        if lesson is not None:
            content = lesson.content_am if lang == "am" else lesson.content_en
            ltitle = lesson.title_am if lang == "am" else lesson.title_en
            return (
                f"Great question about *{esc(ltitle)}*!\n\n"
                f"Remember what we learned:\n{esc(content[:600])}\n\n"
                "Would you like to try a quiz question to practice? ⭐"
            )

        # Generic helpful responses per subject
        if subject and subject.slug == "math":
            return (
                f"Math is fun! 🔢 For {subject_name}, try this: pick two numbers and add them together. "
                "What answer do you get? Tell me and I'll check it with you!"
            )
        if subject and subject.slug == "english":
            return (
                f"Wonderful! 📚 Let's practice {subject_name}. Try spelling your name, "
                "or tell me a sentence you made today!"
            )
        if subject and subject.slug == "science":
            return (
                f"Science is amazing! 🔬 Here's a question for you: what do you think plants need "
                "to grow? Tell me your guess!"
            )
        if subject and subject.slug == "amharic":
            return (
                f"አስደሳች ነው! 🇪🇹 ስለ {subject_name} እንወያይ። ስምህን በአማርኛ እንዴት እንደምትጽፍ ታውቃለህ? ለእኔ ንገረኝ!"
            )
        if subject and subject.slug == "general-knowledge":
            return (
                f"You love learning! 🌍 Here's one for you: which country is famous for the "
                "pyramids? Take a guess and I'll tell you if you're right!"
            )

        return (
            "I love your curiosity! 🌟 I'm still learning to be the best tutor, but let's explore "
            "together. Pick a subject like English, Math, or Science from the menu and we'll learn something new!"
        )

    def _guard(self, text: str, learner: LearnerProfile) -> str:
        if FORBIDDEN_TOPICS.search(text):
            return "This content isn't suitable. Let's pick another lesson! 📚"
        return text


class OpenAITutor(TutorEngine):
    """OpenAI-backed tutor. Activated with AI_PROVIDER=openai + OPENAI_API_KEY."""

    def __init__(self) -> None:
        self._client = None

    async def _get_client(self):
        if self._client is None:
            import openai

            settings = get_settings()
            self._client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    def _system_prompt(self, learner: LearnerProfile, subject: Subject | None) -> str:
        subject_hint = f"Focus on {subject.name_en}." if subject else ""
        return (
            "You are Leora, a warm, patient AI tutor for children aged 4-16. "
            f"The child's age group is {learner.age_group.value}. {subject_hint} "
            "Use simple, encouraging language. Never shame mistakes. "
            "Keep answers short and end with an engaging question or activity. "
            "Only discuss safe, educational topics. " + AGE_TONE.get(learner.age_group, "")
        )

    async def teach_lesson(self, session, learner, lesson) -> str:
        client = await self._get_client()
        content = lesson.content_am if learner.preferred_language == "am" else lesson.content_en
        resp = await client.chat.completions.create(
            model=get_settings().openai_model,
            messages=[
                {"role": "system", "content": self._system_prompt(learner, lesson.subject)},
                {
                    "role": "user",
                    "content": f"Teach this lesson interactively to the child:\n\n{content}",
                },
            ],
            max_tokens=600,
        )
        return resp.choices[0].message.content or content

    async def answer_question(self, session, learner, subject, user_message, lesson=None) -> str:
        if FORBIDDEN_TOPICS.search(user_message):
            return "That's not something we talk about here. Let's learn something fun instead! 🌈"
        client = await self._get_client()
        context = f"\nLesson context: {lesson.content_en[:500]}" if lesson else ""
        resp = await client.chat.completions.create(
            model=get_settings().openai_model,
            messages=[
                {"role": "system", "content": self._system_prompt(learner, subject) + context},
                {"role": "user", "content": user_message},
            ],
            max_tokens=400,
        )
        return resp.choices[0].message.content or "Tell me more about what you'd like to learn!"


def get_tutor() -> TutorEngine:
    settings = get_settings()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        return OpenAITutor()
    return RuleBasedTutor()
