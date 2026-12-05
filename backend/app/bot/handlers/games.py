"""🎮 Learning Games — Math Sprint and Word Scramble."""

import random
import uuid

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.quiz import CORRECT_PHRASES, OOPS_PHRASES
from app.bot.states.states import GamesFlow
from app.bot.utils import esc
from app.models import AgeGroup, LearnerProfile
from app.services import quiz_service

router = Router(name="games")

# ---------- Word bank for scramble (English vocab by age group) ----------

WORD_BANK = {
    AgeGroup.EARLY: ["cat", "dog", "sun", "moon", "star", "fish", "bird", "tree", "book", "ball"],
    AgeGroup.PRIMARY: ["apple", "house", "water", "happy", "smile", "cloud", "grass", "bread", "chair", "light"],
    AgeGroup.INTERMEDIATE: ["planet", "school", "garden", "friend", "bridge", "market", "doctor", "window", "pencil", "orange"],
    AgeGroup.ADVANCED: ["library", "science", "history", "language", "computer", "elephant", "dinosaur", "volcano", "compass", "hospital"],
}

SCRAMBLE_HINTS = {
    "cat": "A pet that says meow 🐱",
    "dog": "A pet that barks 🐶",
    "sun": "It shines in the daytime ☀️",
    "moon": "It glows at night 🌙",
    "star": "It twinkles in the sky ⭐",
    "fish": "It swims in water 🐟",
    "bird": "It has wings and flies 🐦",
    "tree": "It gives us shade and fruit 🌳",
    "book": "You read it 📖",
    "ball": "You kick or throw it ⚽",
    "apple": "A crunchy red fruit 🍎",
    "house": "Where you live 🏠",
    "water": "You drink it 💧",
    "happy": "A feeling when something good happens 😊",
    "smile": "What your face does when you're happy",
    "cloud": "White and fluffy in the sky ☁️",
    "grass": "Green plants on the ground 🌱",
    "bread": "Baked food for sandwiches 🍞",
    "chair": "You sit on it 🪑",
    "light": "It helps you see 💡",
    "planet": "Earth is one of these 🪐",
    "school": "Where you learn 📚",
    "garden": "Where flowers and vegetables grow 🌷",
    "friend": "Someone who plays with you 🤝",
    "bridge": "It goes over a river 🌉",
    "market": "Where people buy and sell 🛒",
    "doctor": "Helps you when you're sick 🩺",
    "window": "You look through it 🪟",
    "pencil": "You write with it ✏️",
    "orange": "A round citrus fruit 🍊",
    "library": "A place full of books 📚",
    "science": "Learning about how the world works 🔬",
    "history": "Learning about the past 🏛️",
    "language": "How people communicate 🗣️",
    "computer": "A machine that thinks fast 💻",
    "elephant": "The biggest land animal 🐘",
    "dinosaur": "Giant reptile that lived long ago 🦕",
    "volcano": "A mountain that erupts 🌋",
    "compass": "It points to the north 🧭",
    "hospital": "Where doctors work 🏥",
}

DIFFICULTY_RANGE = {
    AgeGroup.EARLY: (1, 10, "+"),
    AgeGroup.PRIMARY: (2, 20, "+"),
    AgeGroup.INTERMEDIATE: (3, 50, random.choice(["+", "-", "×"])),
    AgeGroup.ADVANCED: (4, 99, random.choice(["+", "-", "×"])),
}

SPRINT_LENGTH = 5


def _math_range(learner: LearnerProfile) -> tuple[int, int, str]:
    lo, hi, op = DIFFICULTY_RANGE.get(learner.age_group, DIFFICULTY_RANGE[AgeGroup.PRIMARY])
    op = random.choice(["+", "-"]) if learner.age_group in (AgeGroup.EARLY, AgeGroup.PRIMARY) else op
    if op == "-":
        # ensure positive result
        a = random.randint(hi, hi * 2)
        b = random.randint(lo, min(a - 1, hi * 2))
        return a, b, op
    return random.randint(lo, hi), random.randint(lo, hi), op


def _make_math_question(learner: LearnerProfile) -> tuple[str, int, list[int]]:
    a, b, op = _math_range(learner)
    if op == "+":
        answer = a + b
        text = f"{a} + {b} = ?"
    elif op == "-":
        answer = a - b
        text = f"{a} − {b} = ?"
    else:
        answer = a * b
        text = f"{a} × {b} = ?"
    options = {answer}
    while len(options) < 4:
        options.add(answer + random.choice([-3, -2, -1, 1, 2, 3]))
    choices = list(options)
    random.shuffle(choices)
    return text, answer, choices


def _math_keyboard(qid: str, choices: list[int]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in choices:
        kb.button(text=str(c), callback_data=f"game:ms:ans:{qid}:{c}")
    kb.adjust(2)
    return kb.as_markup()


@router.callback_query(F.data == "games:menu")
async def cb_games_menu(callback: CallbackQuery) -> None:
    kb = InlineKeyboardBuilder()
    kb.button(text="⚡ Math Sprint", callback_data="game:math")
    kb.button(text="🔤 Word Scramble", callback_data="game:scramble")
    kb.button(text="🧠 Quiz Challenge", callback_data="quiz:pick")
    kb.button(text="🏠 Main Menu", callback_data="menu:main")
    kb.adjust(2)
    await callback.message.edit_text(
        "🎮 *Learning Games*\n\n"
        "Challenge yourself and earn stars! ⭐\n\n"
        "⚡ *Math Sprint* — 5 quick math questions\n"
        "🔤 *Word Scramble* — unscramble vocabulary words",
        reply_markup=kb.as_markup(),
    )
    await callback.answer()


# ---------- Math Sprint ----------

@router.callback_query(F.data == "game:math")
async def cb_math_start(callback: CallbackQuery, learner, state: FSMContext) -> None:
    questions = []
    for _ in range(SPRINT_LENGTH):
        text, answer, choices = _make_math_question(learner)
        qid = uuid.uuid4().hex[:8]
        questions.append({"qid": qid, "text": text, "answer": answer, "choices": choices})

    await state.set_state(GamesFlow.math_sprint)
    await state.update_data(questions=questions, index=0, score=0)

    first = questions[0]
    await callback.message.edit_text(
        f"⚡ *Math Sprint!* ⚡\n\n"
        f"Answer {SPRINT_LENGTH} questions as fast as you can!\n"
        f"Question 1/{SPRINT_LENGTH} 🔥\n\n{esc(first['text'])}",
        reply_markup=_math_keyboard(first["qid"], first["choices"]),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("game:ms:ans:"), GamesFlow.math_sprint)
async def cb_math_answer(callback: CallbackQuery, learner, state: FSMContext, session: AsyncSession) -> None:
    _, _, _, qid, choice_str = callback.data.split(":", 4)
    data = await state.get_data()
    questions = data["questions"]
    index = data["index"]
    current = questions[index]

    if qid != current["qid"]:
        await callback.answer("That question expired!", show_alert=True)
        return

    correct = int(choice_str) == current["answer"]
    if correct:
        data["score"] = data.get("score", 0) + 1

    feedback = random.choice(CORRECT_PHRASES) if correct else random.choice(OOPS_PHRASES)
    await callback.message.answer(feedback)

    index += 1
    data["index"] = index
    if index >= len(questions):
        await state.clear()
        stars = data["score"] * 3
        learner.stars += stars
        await session.commit()
        pct = data["score"] / len(questions) * 100
        header = "🏆 SPRINT CHAMPION!" if pct == 100 else "🎉 Sprint finished!" if pct >= 60 else "💪 Keep practicing!"
        await callback.message.answer(
            f"{header}\n\n"
            f"Score: {data['score']}/{len(questions)}\n"
            f"⭐ You earned {stars} stars! Total: {learner.stars} ⭐",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎮 More Games", callback_data="games:menu")],
                [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:main")],
            ]),
        )
        await callback.answer()
        return

    nxt = questions[index]
    await state.set_data(data)
    await callback.message.answer(
        f"⚡ Question {index + 1}/{len(questions)} 🔥\n\n{esc(nxt['text'])}",
        reply_markup=_math_keyboard(nxt["qid"], nxt["choices"]),
    )
    await callback.answer()


# ---------- Word Scramble ----------

@router.callback_query(F.data == "game:scramble")
async def cb_scramble_start(callback: CallbackQuery, learner, state: FSMContext) -> None:
    words = WORD_BANK.get(learner.age_group, WORD_BANK[AgeGroup.PRIMARY])
    word = random.choice(words)
    scrambled = "".join(random.sample(word, len(word)))
    while scrambled == word and len(word) > 1:
        scrambled = "".join(random.sample(word, len(word)))

    hint = SCRAMBLE_HINTS.get(word, "A vocabulary word!")
    await state.set_state(GamesFlow.word_scramble)
    await state.update_data(word=word, hint=hint, round_score=0)

    await callback.message.edit_text(
        "🔤 *Word Scramble!* 🔤\n\n"
        f"Hint: {hint}\n\n"
        f"Unscramble this word:\n`{scrambled}`\n\n"
        "Type your answer!",
    )
    await callback.answer()


@router.message(GamesFlow.word_scramble)
async def scramble_answer(
    message: Message, learner, state: FSMContext, session: AsyncSession
) -> None:
    if not message.text:
        return
    data = await state.get_data()
    word = data["word"]
    guess = message.text.strip().lower()

    if guess == word:
        await state.clear()
        stars = 4
        learner.stars += stars
        await session.commit()
        await message.answer(
            f"🎉 Correct! The word is *{esc(word)}* — {data['hint']}\n\n"
            f"⭐ +{stars} stars! Total: {learner.stars} ⭐",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔤 Play Again", callback_data="game:scramble")],
                [InlineKeyboardButton(text="🎮 More Games", callback_data="games:menu")],
                [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:main")],
            ]),
        )
    else:
        await message.answer(
            f"❌ Not quite! Try again — or type /cancel to stop.\n"
            f"Hint: {data['hint']}"
        )


@router.message(GamesFlow.math_sprint)
async def math_sprint_text_guard(message: Message) -> None:
    await message.answer("⚡ Tap one of the answer buttons above to continue the sprint!")
