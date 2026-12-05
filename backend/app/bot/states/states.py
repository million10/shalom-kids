from aiogram.fsm.state import State, StatesGroup


class Onboarding(StatesGroup):
    choose_age_group = State()
    set_display_name = State()


class QuizFlow(StatesGroup):
    answering = State()


class LessonFlow(StatesGroup):
    ask_tutor = State()


class SettingsFlow(StatesGroup):
    choose_language = State()
    choose_age_group = State()


class GamesFlow(StatesGroup):
    math_sprint = State()
    word_scramble = State()
