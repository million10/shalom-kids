"""Seed the database with subjects, levels, lessons, questions, stories, achievements.

Usage:  python -m app.seed
"""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_factory, engine
from app.models import (
    Achievement,
    AgeGroup,
    AnswerOption,
    Difficulty,
    Difficulty,
    LearningLevel,
    Lesson,
    Question,
    QuestionType,
    Story,
    Subject,
)
from app.models.base import Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed")


async def seed_subjects(session: AsyncSession) -> dict[str, Subject]:
    data = [
        ("english", "📚", "English", "እንግሊዝኛ", "Learn alphabet, words, grammar and reading.", "ፊደላት፣ ቃላት እና ንባብ ይማሩ።"),
        ("math", "🔢", "Mathematics", "ሂሳብ", "Numbers, addition, multiplication and problem solving.", "ቁጥሮች፣ ስሌት እና ችግር መፍታት።"),
        ("science", "🔬", "Science", "ሳይንስ", "Animals, plants, the human body and the universe.", "እንስሳት፣ እጽዋት፣ ሰውነት እና ዓለም።"),
        ("amharic", "🇪🇹", "Amharic", "አማርኛ", "Learn the Amharic alphabet (Fidel), words and sentences.", "የአማርኛ ፊደል፣ ቃላት እና ዓረፍተ ነገር።"),
        ("general-knowledge", "🌍", "General Knowledge", "አጠቃላይ እውቀት", "Geography, history, Ethiopian culture and fun facts.", "የዓለም እውቀት፣ ታሪክ እና ስነ ጥበብ።"),
    ]
    subjects: dict[str, Subject] = {}
    for slug, icon, en, am, den, dam in data:
        result = await session.execute(select(Subject).where(Subject.slug == slug))
        subject = result.scalar_one_or_none()
        if subject is None:
            subject = Subject(slug=slug, icon=icon, name_en=en, name_am=am, description_en=den, description_am=dam)
            session.add(subject)
            await session.flush()
        subjects[slug] = subject
    return subjects


async def seed_levels(session: AsyncSession, subjects: dict[str, Subject]) -> None:
    for slug, subject in subjects.items():
        levels = [
            ("Beginner", 4, 7, 1),
            ("Intermediate", 8, 12, 2),
            ("Advanced", 13, 16, 3),
        ]
        for name, mn, mx, order in levels:
            result = await session.execute(
                select(LearningLevel).where(
                    LearningLevel.subject_id == subject.id, LearningLevel.name == name
                )
            )
            if result.scalar_one_or_none() is None:
                session.add(LearningLevel(subject_id=subject.id, name=name, min_age=mn, max_age=mx, sort_order=order))
    await session.flush()


LESSONS = {
    "english": [
        ("Alphabet Fun", "Alphabet Fun", "The English alphabet has 26 letters: A B C D E F G H I J K L M N O P Q R S T U V W X Y Z. Each letter has a sound! Try saying: A says /æ/ like apple, B says /b/ like ball.", "የእንግሊዝኛ ፊደል ፊደላት አሉ። እያንዳንዱ ፊደል ድምጽ አለው!", Difficulty.EASY),
        ("My First Words", "My First Words", "Words are made of letters. 'Cat' = C + A + T. 'Dog' = D + O + G. Try sounding out new words letter by letter!", "ቃላት ከፊደላት ይፈጠራሉ።", Difficulty.EASY),
        ("Simple Sentences", "Simple Sentences", "A sentence needs a subject and a verb. 'I play.' 'She reads.' 'They run.' Sentences start with a capital letter and end with a full stop.", "ዓረፍተ ነገር ርዕስ እና ተሳታፊ ያስፈልገዋል።", Difficulty.MEDIUM),
    ],
    "math": [
        ("Counting Numbers", "Counting Numbers", "Numbers help us count! 1, 2, 3, 4, 5... Each number is one more than the last. Count your fingers: you have 10!", "ቁጥሮች ለመቁጠር ይረዳናል።", Difficulty.EASY),
        ("Addition", "Addition", "Addition means putting together. 2 + 3 = 5. If you have 2 apples and get 3 more, you have 5 apples!", "ስልጠና ማለት አብሮ ማካለል ነው። 2 + 3 = 5።", Difficulty.EASY),
        ("Multiplication Basics", "Multiplication Basics", "Multiplication is repeated addition. 3 × 4 means 3 + 3 + 3 + 3 = 12. Or 4 groups of 3!", "ማባዛት ተደጋጋሚ መደመር ነው።", Difficulty.MEDIUM),
    ],
    "science": [
        ("Amazing Animals", "Amazing Animals", "Animals come in all shapes and sizes! The blue whale is the biggest animal — bigger than a bus! Ants can carry 50 times their own body weight!", "እንስሳት በተለያዩ ቅርጾች ይገኛሉ።", Difficulty.EASY),
        ("Plants and Trees", "Plants and Trees", "Plants need sunlight, water and air to grow. Their leaves make food from sunlight through photosynthesis — like a tiny kitchen!", "እጽዋት ለእድገት ፀሐይ፣ ውሃ እና አየር ያስፈልጋቸዋል።", Difficulty.EASY),
        ("Our Solar System", "Our Solar System", "Our solar system has 8 planets orbiting the Sun. Mercury is closest, Neptune is farthest. Earth is the only planet we know with life!", "የእኛ የፀሐይ ስርዓት 8 ፕላኔቶች አሉት።", Difficulty.MEDIUM),
    ],
    "amharic": [
        ("Fidel: ሀ አ አ", "Fidel Basics", "The Amharic alphabet is called Fidel. It has 26 orders, each with 7 forms. ሀ (ha), አ (a), አ (a). Each letter shape changes based on the vowel!", "የአማርኛ ፊደል ፊደል ተብሎ ይጠራል።", Difficulty.EASY),
        ("Common Words", "Common Words", "Hello = ሰላም (selam). Thank you = አመሰግናለሁ (ameseginalehu). Goodbye = ደህና ሁን (dehna hun). My name is... = ስሜ... ነው (sime... new).", "ሰላም፣ አመሰግናለሁ፣ ደህና ሁን።", Difficulty.EASY),
    ],
    "general-knowledge": [
        ("Countries of the World", "Countries of the World", "There are almost 200 countries! Ethiopia is in Africa. Japan is famous for sushi. Brazil is known for the Amazon rainforest!", "በዓለም ላይ 200 ሀገራት ይገኛሉ። ኢትዮጵያ በአፍሪካ ውስጥ ናት።", Difficulty.EASY),
        ("Ethiopian History & Culture", "Ethiopian History", "Ethiopia is one of the oldest countries in the world! It has its own calendar, its own alphabet, and famous coffee ceremony. Lalibela has rock-hewn churches!", "ኢትዮጵያ ከዓለም አሮጌዎች ሀገራት አንዷ ናት።", Difficulty.MEDIUM),
    ],
}

QUESTIONS = {
    "math": [
        ("What is 7 + 5?", [("11", False), ("12", True), ("13", False), ("10", False)], "7 + 5 = 12. Count: 7, 8, 9, 10, 11, 12!"),
        ("What is 6 × 3?", [("12", False), ("15", False), ("18", True), ("9", False)], "6 × 3 means 6 + 6 + 6 = 18."),
        ("What is 20 - 8?", [("14", False), ("11", False), ("12", True), ("13", False)], "20 - 8 = 12."),
        ("How many sides does a triangle have?", [("2", False), ("3", True), ("4", False), ("5", False)], "A triangle has 3 sides — that's why it's called 'tri' (three)!"),
        ("What is half of 10?", [("4", False), ("6", False), ("5", True), ("20", False)], "Half of 10 is 5 — split 10 into two equal groups!"),
    ],
    "english": [
        ("Which letter comes after B?", [("A", False), ("C", True), ("D", False), ("E", False)], "The alphabet order is A, B, C, D..."),
        ("How do you spell 'cat'?", [("kat", False), ("cat", True), ("kat", False), ("ct", False)], "C-A-T spells 'cat'."),
        ("Which word is a color?", [("run", False), ("blue", True), ("jump", False), ("happy", False)], "'Blue' is a color!"),
        ("True or False: A sentence starts with a capital letter.", [("True", True), ("False", False)], "Yes! Sentences always start with a capital letter."),
        ("Which is correct? 'She ___ to school.'", [("go", False), ("goes", True), ("going", False), ("gone", False)], "'She goes' — we add -es for she/he/it in present tense."),
    ],
    "science": [
        ("What do plants need to grow?", [("Candy", False), ("Sunlight, water and air", True), ("Toys", False), ("Television", False)], "Plants need sunlight, water and air — plus soil!"),
        ("Which is the biggest animal?", [("Elephant", False), ("Blue whale", True), ("Giraffe", False), ("Lion", False)], "The blue whale is the biggest animal ever — bigger than a bus!"),
        ("How many planets are in our solar system?", [("7", False), ("8", True), ("9", False), ("10", False)], "There are 8 planets. Pluto is now called a dwarf planet."),
        ("What gas do we breathe in to live?", [("Carbon dioxide", False), ("Oxygen", True), ("Nitrogen", False), ("Helium", False)], "We breathe in oxygen and breathe out carbon dioxide."),
        ("True or False: The Earth goes around the Sun.", [("True", True), ("False", False)], "Yes! Earth orbits (goes around) the Sun once every year."),
    ],
    "amharic": [
        ("What does 'ሰላም' mean?", [("Goodbye", False), ("Hello", True), ("Thank you", False), ("Sorry", False)], "ሰላም (selam) means Hello!"),
        ("How do you say 'Thank you' in Amharic?", [("ደህና ሁን", False), ("አመሰግናለሁ", True), ("ሰላም", False), ("እባክዎ", False)], "አመሰግናለሁ (ameseginalehu) means Thank you."),
        ("What is the name of the Amharic alphabet?", [("ABC", False), ("Fidel", True), ("Hanzi", False), ("Latin", False)], "The Amharic alphabet is called Fidel (ፊደል)."),
        ("True or False: Amharic is written left to right.", [("True", True), ("False", False)], "Yes, Amharic is written left to right like English."),
    ],
    "general-knowledge": [
        ("Which country is famous for the pyramids?", [("Egypt", True), ("Japan", False), ("Brazil", False), ("Canada", False)], "The Great Pyramids of Giza are in Egypt!"),
        ("What is the capital of Ethiopia?", [("Dire Dawa", False), ("Addis Ababa", True), ("Bahir Dar", False), ("Mekelle", False)], "Addis Ababa is the capital of Ethiopia."),
        ("Which is the longest river in the world?", [("Nile", True), ("Amazon", False), ("Yangtze", False), ("Mississippi", False)], "The Nile in Africa is usually considered the longest river."),
        ("Ethiopia is located on which continent?", [("Asia", False), ("Europe", False), ("Africa", True), ("South America", False)], "Ethiopia is in the Horn of Africa."),
        ("True or False: Coffee originally comes from Ethiopia.", [("True", True), ("False", False)], "Yes! Coffee (ቡና) is native to Ethiopia — it's part of our culture!"),
    ],
}

# Extra engaging questions — appended to QUESTIONS per subject.
EXTRA_QUESTIONS = {
    "math": [
        ("What is 9 + 6?", [("14", False), ("15", True), ("16", False), ("13", False)], "9 + 6 = 15. Count on from 9: 10, 11, 12, 13, 14, 15!"),
        ("What is 8 × 2?", [("14", False), ("16", True), ("18", False), ("10", False)], "8 × 2 means 8 + 8 = 16."),
        ("What is 15 - 7?", [("7", False), ("9", False), ("8", True), ("6", False)], "15 - 7 = 8."),
        ("How many corners does a square have?", [("3", False), ("4", True), ("5", False), ("6", False)], "A square has 4 corners and 4 equal sides."),
        ("What number comes after 19?", [("18", False), ("20", True), ("21", False), ("10", False)], "After 19 comes 20!"),
        ("What is double of 6?", [("10", False), ("11", False), ("12", True), ("14", False)], "Double of 6 is 6 + 6 = 12."),
        ("Which is bigger: 45 or 54?", [("45", False), ("54", True), ("They are equal", False), ("Cannot tell", False)], "54 > 45 because 5 tens beats 4 tens."),
        ("What is 3 + 3 + 3?", [("6", False), ("9", True), ("12", False), ("33", False)], "3 + 3 + 3 = 9."),
        ("How many fingers do you have on both hands?", [("8", False), ("12", False), ("10", True), ("6", False)], "You have 10 fingers — count them!"),
        ("True or False: A circle has corners.", [("True", False), ("False", True)], "A circle is round and has no corners!"),
    ],
    "english": [
        ("Which word rhymes with 'cat'?", [("dog", False), ("hat", True), ("sun", False), ("tree", False)], "'Cat' and 'hat' rhyme — they end with the same sound!"),
        ("How do you spell 'fish'?", [("fich", False), ("fish", True), ("fesh", False), ("phish", False)], "F-I-S-H spells 'fish'."),
        ("Which is a vowel?", [("B", False), ("A", True), ("T", False), ("S", False)], "The vowels are A, E, I, O, U!"),
        ("Which word names a person?", [("run", False), ("teacher", True), ("happy", False), ("quickly", False)], "A 'teacher' is a person — a noun!"),
        ("Fill in the blank: 'I ___ an apple.'", [("eat", True), ("eats", False), ("eating", False), ("ate", False)], "'I eat' — with 'I' we use the base verb form."),
        ("Which sentence is correct?", [("She don't like math.", False), ("She doesn't like math.", True), ("She not like math.", False), ("She no like math.", False)], "'Doesn't' is correct for she/he/it."),
        ("How many letters are in the word 'apple'?", [("4", False), ("5", True), ("6", False), ("3", False)], "A-P-P-L-E = 5 letters."),
        ("True or False: 'Beautiful' is an adjective.", [("True", True), ("False", False)], "Yes! 'Beautiful' describes a noun — it's an adjective."),
        ("Which word means the opposite of 'hot'?", [("warm", False), ("cold", True), ("sunny", False), ("big", False)], "Hot and cold are opposites!"),
        ("What do we call a word that describes an action?", [("Noun", False), ("Verb", True), ("Adjective", False), ("Letter", False)], "Verbs are action words: run, jump, read, write!"),
    ],
    "science": [
        ("What do caterpillars turn into?", [("Butterflies", True), ("Bees", False), ("Ladybugs", False), ("Beetles", False)], "Caterpillars become butterflies in a process called metamorphosis!"),
        ("Which planet is closest to the Sun?", [("Earth", False), ("Mercury", True), ("Venus", False), ("Mars", False)], "Mercury is the closest planet to the Sun."),
        ("What part of the plant takes in water?", [("Leaves", False), ("Flowers", False), ("Roots", True), ("Fruit", False)], "Roots absorb water and nutrients from the soil."),
        ("True or False: Humans have 206 bones.", [("True", True), ("False", False)], "Yes! Adult humans have 206 bones."),
        ("Which animal is known for its stripes?", [("Zebra", True), ("Elephant", False), ("Giraffe", False), ("Hippo", False)], "Zebras have unique black-and-white stripes!"),
        ("What force pulls things toward the Earth?", [("Magnetism", False), ("Gravity", True), ("Friction", False), ("Wind", False)], "Gravity pulls everything down toward Earth's center."),
        ("Which of these is a source of light?", [("Moon", False), ("Sun", True), ("Mirror", False), ("Shadow", False)], "The Sun is our main source of light and heat."),
        ("What do bees make?", [("Honey", True), ("Milk", False), ("Silk", False), ("Wax paper", False)], "Bees collect nectar and turn it into honey!"),
        ("Which season is usually the coldest?", [("Summer", False), ("Winter", True), ("Spring", False), ("Autumn", False)], "Winter is the coldest season in most places."),
        ("True or False: Water boils at 100°C.", [("True", True), ("False", False)], "Yes! At sea level, water boils at 100 degrees Celsius."),
    ],
    "amharic": [
        ("What does 'እንደምን አደርክ?' mean?", [("How are you?", True), ("What is your name?", False), ("Where are you?", False), ("Goodbye", False)], "እንደምን አደርክ? (endihmin aderk?) means 'How are you?'"),
        ("What does 'ስሜ... ነው' mean?", [("My name is...", True), ("I am from...", False), ("I like...", False), ("See you...", False)], "ስሜ አበበ ነው (sime Abebe new) = 'My name is Abebe.'"),
        ("Which word means 'water' in Amharic?", [("እርሻ", False), ("ውሃ", True), ("እንቁ", False), ("አየር", False)], "ውሃ (wuha) means water."),
        ("What does 'እዚህ' mean?", [("There", False), ("Here", True), ("Where", False), ("Now", False)], "እዚህ (ezih) means 'here'."),
        ("How do you say 'yes' in Amharic?", [("አዎ", True), ("ደህና", False), ("እባክዎ", False), ("ደህና ሁን", False)], "አዎ (awo) means 'yes'."),
        ("What does 'አመሰግናለሁ' mean?", [("Hello", False), ("Goodbye", False), ("Thank you", True), ("Sorry", False)], "አመሰግናለሁ means 'Thank you' — a polite word to know!"),
        ("True or False: Amharic has its own unique alphabet.", [("True", True), ("False", False)], "Yes! Fidel is unique to Ethiopia — it's beautiful and ancient."),
        ("What does 'ቤት' mean?", [("School", False), ("House/Home", True), ("Market", False), ("River", False)], "ቤት (bet) means house or home."),
        ("How do you say 'friend' in Amharic?", [("ጓደኛ", True), ("መምህር", False), ("አስተማሪ", False), ("ልጅ", False)], "ጓደኛ (gwadena) means friend."),
        ("What does 'እንኳን ደህና መጡ' mean?", [("Welcome!", True), ("Good night", False), ("Congratulations", False), ("See you later", False)], "እንኳን ደህና መጡ (enquan dehna metu) means 'Welcome!'"),
    ],
    "general-knowledge": [
        ("What is the largest ocean on Earth?", [("Atlantic", False), ("Indian", False), ("Pacific", True), ("Arctic", False)], "The Pacific Ocean is the biggest — it covers about a third of Earth!"),
        ("Which country is famous for sushi and samurai?", [("China", False), ("Korea", False), ("Japan", True), ("Thailand", False)], "Japan is famous for sushi, anime and samurai!"),
        ("What is the capital of France?", [("London", False), ("Berlin", False), ("Paris", True), ("Madrid", False)], "Paris is the capital and biggest city of France."),
        ("Which African country has the most people?", [("Ethiopia", False), ("Egypt", False), ("Nigeria", True), ("Kenya", False)], "Nigeria is Africa's most populous country!"),
        ("True or False: The Great Wall of China is very long.", [("True", True), ("False", False)], "Yes — it's over 21,000 km long, the longest wall ever built!"),
        ("Which holiday celebrates the end of Ramadan?", [("Eid al-Fitr", True), ("Christmas", False), ("New Year", False), ("Easter", False)], "Eid al-Fitr marks the end of Ramadan with family and food!"),
        ("What do you call a baby dog?", [("Kitten", False), ("Cub", False), ("Puppy", True), ("Calf", False)], "A baby dog is a puppy!"),
        ("Which is the smallest country in the world?", [("Monaco", False), ("Vatican City", True), ("Malta", False), ("San Marino", False)], "Vatican City is the tiniest country — you could walk across it!"),
        ("Ethiopia's traditional coffee ceremony uses what?", [("Tea leaves", False), ("Coffee beans (ቡና)", True), ("Cacao", False), ("Barley", False)], "The coffee ceremony (ቡና ማፍላት) is a special Ethiopian tradition!"),
        ("What do you call frozen water that falls from the sky?", [("Rain", False), ("Snow", True), ("Hail", False), ("Fog", False)], "Snow is ice crystals that fall when it's cold!"),
    ],
}

STORIES = [
    {
        "title_en": "The Clever Hare",
        "title_am": "ብልህ አንበሳ",
        "content_en": "Once upon a time, a clever hare tricked a slow lion into racing him across a river. The hare rode on a floating log and won easily. 'Speed isn't everything,' said the hare, 'smart thinking is too!'",
        "content_am": "አንድ ጊዜ ብልህ አንበሳ ዝግተኛውን አንበሳ በወንዝ ውስጥ በሚያደርገው ውድድር አሸነፈ።",
        "age_group": AgeGroup.EARLY,
        "difficulty": Difficulty.EASY,
        "moral_en": "Being clever is just as important as being fast.",
        "moral_am": "ልብስና ብልህነት ፍጥነት እኩል አስፈላጊ ነው።",
    },
    {
        "title_en": "Sara and the Solar System",
        "title_am": "ሳራ እና የፀሐይ ስርዓት",
        "content_en": "Sara loved looking at the night sky. Her father showed her the planets through a telescope. 'Each planet is a world!' he said. Sara dreamed of visiting Mars someday.",
        "content_am": "ሳራ የሌሊት ሰማይን መመልከት ይወድ ነበር። አባቷ በቴሌስኮፕ ፕላኔቶችን አሳየዋት።",
        "age_group": AgeGroup.PRIMARY,
        "difficulty": Difficulty.MEDIUM,
        "moral_en": "Curiosity helps us discover amazing things about our universe.",
        "moral_am": "ጥያቄ መጠየቅ ስለ ዓለም አቀፍ ድንቅ ነገሮች እንድንዘጋጅ ያግዘናል።",
    },
    {
        "title_en": "Abebe's Amharic Alphabet Adventure",
        "title_am": "የአበበ ፊደል ተለዋዋጭ",
        "content_en": "Little Abebe found a magic Fidel book. Each letter glowed and taught him a word! By the end of the day, he could read his first Amharic sentence.",
        "content_am": "ትንሽ አበበ ድንቅ የፊደል መጽሐፍ አገኘ። እያንዳንዱ ፊደል ብርሃኑን ሰጥቶት ቃል አስተማረው።",
        "age_group": AgeGroup.PRIMARY,
        "difficulty": Difficulty.MEDIUM,
        "moral_en": "Practice every day makes learning easy and fun.",
        "moral_am": "በየቀኑ መልማመድ ትምህርትን ቀላል እና ደስታ ያደርገዋል።",
    },
]

ACHIEVEMENTS = [
    ("first_star", "First Star", "First Star", "⭐", "You earned your first star!", "የመጀመሪያ ኮከብህን አግኝተሃል!", 5),
    ("star_collector", "Star Collector", "Star Collector", "🌟", "Collected 50 stars!", "50 ኮከቦችን ሰብስበሃል!", 20),
    ("quiz_master", "Quiz Master", "Quiz Master", "🧠", "Reached level 3 as a learner!", "ደረጃ 3 ላይ ደርስሃል!", 25),
    ("book_worm", "Book Worm", "Book Worm", "📚", "Completed 3 lessons!", "3 ትምህርቶችን ጨርስሃል!", 15),
    ("perfect_quiz", "Perfect Score", "Perfect Score", "💯", "Got every quiz question right!", "ሁሉንም ጥያቄዎች በትክክል መለስሃል!", 15),
    ("quiz_enthusiast", "Quiz Enthusiast", "Quiz Enthusiast", "🏅", "Completed 5 quizzes!", "5 ኩዊዞችን ጨርስሃል!", 20),
    ("lesson_explorer", "Lesson Explorer", "Lesson Explorer", "🗺️", "Completed your first lesson!", "የመጀመሪያ ትምህርትህን ጨርስሃል!", 10),
]


async def seed_questions(session: AsyncSession, subjects: dict[str, Subject]) -> None:
    all_questions: dict[str, list] = {k: list(v) for k, v in QUESTIONS.items()}
    for slug, items in EXTRA_QUESTIONS.items():
        all_questions.setdefault(slug, []).extend(items)

    for slug, items in all_questions.items():
        subject = subjects[slug]
        for qtext, options, explanation in items:
            result = await session.execute(
                select(Question).where(Question.question_en == qtext, Question.subject_id == subject.id)
            )
            if result.scalar_one_or_none():
                continue
            qtype = QuestionType.TRUE_FALSE if len(options) == 2 and options[0][0] in ("True", "False") else QuestionType.MCQ
            question = Question(
                subject_id=subject.id,
                type=qtype,
                question_en=qtext,
                explanation_en=explanation,
                difficulty=Difficulty.EASY if slug in ("math", "english") else Difficulty.MEDIUM,
            )
            session.add(question)
            await session.flush()
            for i, (otext, correct) in enumerate(options):
                session.add(
                    AnswerOption(
                        question_id=question.id,
                        text_en=otext,
                        is_correct=correct,
                        sort_order=i,
                    )
                )
    await session.flush()


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        subjects = await seed_subjects(session)
        await seed_levels(session, subjects)

        for slug, lessons in LESSONS.items():
            subject = subjects[slug]
            for i, (ten, tam, cen, cam, diff) in enumerate(lessons):
                result = await session.execute(
                    select(Lesson).where(Lesson.title_en == ten, Lesson.subject_id == subject.id)
                )
                if result.scalar_one_or_none() is None:
                    session.add(
                        Lesson(
                            subject_id=subject.id,
                            title_en=ten,
                            title_am=tam,
                            content_en=cen,
                            content_am=cam,
                            difficulty=diff,
                            sort_order=i,
                        )
                    )

        for s in STORIES:
            result = await session.execute(
                select(Story).where(Story.title_en == s["title_en"])
            )
            if result.scalar_one_or_none() is None:
                session.add(Story(**s))

        for code, en, am, icon, den, dam, stars in ACHIEVEMENTS:
            result = await session.execute(select(Achievement).where(Achievement.code == code))
            if result.scalar_one_or_none() is None:
                session.add(
                    Achievement(
                        code=code, name_en=en, name_am=am, icon=icon,
                        description_en=den, description_am=dam, stars_reward=stars,
                    )
                )

        await seed_questions(session, subjects)
        await session.commit()
        logger.info("Seed complete: %d subjects", len(subjects))


if __name__ == "__main__":
    asyncio.run(main())
