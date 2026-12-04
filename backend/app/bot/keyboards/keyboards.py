from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.models import AGE_GROUP_LABELS, AgeGroup, Difficulty, Lesson, Question, Story, Subject


def main_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📚 Learn English", callback_data="subject:english")
    kb.button(text="🔢 Mathematics", callback_data="subject:math")
    kb.button(text="🔬 Science", callback_data="subject:science")
    kb.button(text="🇪🇹 Amharic", callback_data="subject:amharic")
    kb.button(text="📖 Story Time", callback_data="stories:list")
    kb.button(text="🌍 General Knowledge", callback_data="subject:general-knowledge")
    kb.button(text="🧠 Quiz Challenge", callback_data="quiz:pick")
    kb.button(text="🎮 Learning Games", callback_data="games:menu")
    kb.button(text="⭐ My Progress", callback_data="progress:view")
    kb.button(text="⚙️ Settings", callback_data="settings:menu")
    kb.adjust(2, 2, 2, 2, 2, 2, 1, 1)
    return kb.as_markup()


def back_to_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:main")]
    ])


def age_group_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for group in AgeGroup:
        kb.button(text=AGE_GROUP_LABELS[group], callback_data=f"age:{group.value}")
    kb.adjust(1)
    return kb.as_markup()


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="English", callback_data="lang:en"),
            InlineKeyboardButton(text="አማርኛ", callback_data="lang:am"),
        ]
    ])


def subject_keyboard(subjects: list[Subject]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in subjects:
        kb.button(text=f"{s.icon} {s.name_en}", callback_data=f"subject:{s.slug}")
    kb.button(text="⬅️ Back", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


def subject_menu(subject: Subject) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📖 Lessons", callback_data=f"lessons:list:{subject.slug}")
    kb.button(text="🧠 Take a Quiz", callback_data=f"quiz:start:{subject.slug}")
    kb.button(text="🤖 Ask Leora", callback_data=f"tutor:ask:{subject.slug}")
    kb.button(text="⬅️ Subjects", callback_data="subjects:list")
    kb.adjust(1)
    return kb.as_markup()


def level_keyboard(levels, subject_slug: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for level in levels:
        kb.button(text=level.name, callback_data=f"level:{level.id}:{subject_slug}")
    kb.button(text="📚 All Levels", callback_data=f"lessons:list:{subject_slug}")
    kb.button(text="⬅️ Back", callback_data=f"subject:{subject_slug}")
    kb.adjust(1)
    return kb.as_markup()


def lessons_keyboard(lessons: list[Lesson], subject_slug: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for lesson in lessons:
        kb.button(text=f"📗 {lesson.title_en}", callback_data=f"lesson:view:{lesson.id}")
    kb.button(text="⬅️ Back", callback_data=f"subject:{subject_slug}")
    kb.adjust(1)
    return kb.as_markup()


def lesson_actions(lesson_id) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Mark Complete", callback_data=f"lesson:done:{lesson_id}")
    kb.button(text="🤖 Ask Leora about this", callback_data=f"tutor:lesson:{lesson_id}")
    kb.button(text="🧠 Quiz on this topic", callback_data=f"quiz:lesson:{lesson_id}")
    kb.button(text="⬅️ Back", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


DIFF_EMOJI = {"easy": "🌱", "medium": "🌿", "hard": "🌳"}


def difficulty_keyboard(subject_slug: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for diff in Difficulty:
        kb.button(
            text=f"{DIFF_EMOJI.get(diff.value, '❓')} {diff.value.title()}",
            callback_data=f"quiz:diff:{subject_slug}:{diff.value}",
        )
    kb.button(text="🎲 Any difficulty", callback_data=f"quiz:diff:{subject_slug}:any")
    kb.button(text="⬅️ Back", callback_data=f"subject:{subject_slug}")
    kb.adjust(3)
    return kb.as_markup()


def question_keyboard(question: Question) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for i, option in enumerate(question.options):
        kb.button(text=option.text_en, callback_data=f"quiz:ans:{option.id}")
    kb.adjust(1)
    return kb.as_markup()


def fill_blank_hint_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Type your answer", callback_data="quiz:fill")]
    ])


def stories_keyboard(stories: list[Story]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for story in stories:
        kb.button(text=f"📖 {story.title_en}", callback_data=f"story:view:{story.id}")
    kb.button(text="⬅️ Back", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


def story_actions(story_id) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ I enjoyed it!", callback_data=f"story:done:{story_id}")
    kb.button(text="⬅️ Stories", callback_data="stories:list")
    kb.button(text="🏠 Main Menu", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


def settings_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🌐 Language", callback_data="settings:lang")
    kb.button(text="🎂 Age Group", callback_data="settings:age")
    kb.button(text="🔔 Reminders", callback_data="settings:reminders")
    kb.button(text="🤖 AI Tutor", callback_data="settings:ai")
    kb.button(text="⬅️ Main Menu", callback_data="menu:main")
    kb.adjust(2)
    return kb.as_markup()
