import asyncio
import random
import time
import os

from aiogram import Bot, Dispatcher, types, F
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command

TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# =========================
# 30 ВОПРОСОВ
# =========================
questions = [
    {
        "q": f"{i+1}-сұрақ: Қазақстан астанасы қай қала?",
        "options": ["A) Алматы", "B) Астана", "C) Шымкент", "D) Қарағанды"],
        "answer": "B"
    }
    for i in range(30)
]

# =========================
# MEMORY
# =========================
user_state = {}
user_stats = {}
user_profile = {}

# =========================
# TIMER MAP
# =========================
TIMER_MAP = {
    "❌ Уақыт шектеусіз": 0,
    "⏱ 15 минут": 15,
    "⏱ 30 минут": 30,
    "⏱ 45 минут": 45,
    "⏱ 60 минут": 60,
}

# =========================
# MAIN MENU
# =========================
def get_main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🟢 Тестті бастау")],
            [KeyboardButton(text="🏆 Рейтинг")]
        ],
        resize_keyboard=True
    )

# =========================
# START
# =========================
@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username

    user_profile[user_id] = {
        "name": f"@{username}" if username else f"User {user_id}"
    }

    await message.answer(
        "👋 Қош келдіңіз!",
        reply_markup=get_main_menu()
    )

# =========================
# START TEST + DESCRIPTION
# =========================
@dp.message(F.text == "🟢 Тестті бастау")
async def start_test(message: types.Message):

    text = (
        "📚 ТЕСТ ЖҮЙЕСІНЕ ҚОШ КЕЛДІҢІЗ!\n\n"
        "🟢 ОҚУ РЕЖИМІ — үйренуге арналған\n"
        "✔ Әр жауаптан кейін нәтиже көрсетіледі\n"
        "✔ Дұрыс жауап бірден беріледі\n"
        "✔ Қателер бірден көрсетіледі\n"
        "✔ Материалды меңгеруге көмектеседі\n\n"
        "🔵 ЕМТИХАН РЕЖИМІ — нақты емтихан форматы\n"
        "✔ Нәтиже тек соңында шығады\n"
        "✔ Қателер тест соңында беріледі\n"
        "✔ Уақыт пен білімді тексереді\n\n"
        "👇 Режимді таңдаңыз:"
    )

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🟢 Оқу режимі")],
            [KeyboardButton(text="🔵 Емтихан режимі")]
        ],
        resize_keyboard=True
    )

    user_state[message.from_user.id] = {
        "index": 0,
        "score": 0,
        "questions": [],
        "mode": None,
        "errors": [],
        "timer_min": 0,
        "start_time": 0,
        "task": None
    }

    await message.answer(text, reply_markup=kb)

# =========================
# MODE SELECT
# =========================
@dp.message(F.text.in_(["🟢 Оқу режимі", "🔵 Емтихан режимі"]))
async def set_mode(message: types.Message):
    user_id = message.from_user.id
    state = user_state[user_id]

    state["mode"] = "learn" if "Оқу" in message.text else "exam"

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Уақыт шектеусіз")],
            [KeyboardButton(text="⏱ 15 минут")],
            [KeyboardButton(text="⏱ 30 минут")],
            [KeyboardButton(text="⏱ 45 минут")],
            [KeyboardButton(text="⏱ 60 минут")]
        ],
        resize_keyboard=True
    )

    await message.answer("⏱ Тест уақытын таңдаңыз:", reply_markup=kb)

# =========================
# TIMER SELECT
# =========================
@dp.message(F.text.in_(TIMER_MAP.keys()))
async def set_timer(message: types.Message):
    user_id = message.from_user.id
    state = user_state[user_id]

    state["timer_min"] = TIMER_MAP[message.text]
    state["start_time"] = time.time()

    q_list = questions.copy()
    random.shuffle(q_list)
    state["questions"] = q_list

    if state["timer_min"] > 0:
        state["task"] = asyncio.create_task(global_timer(user_id, state["timer_min"]))

    await send_question(message)

# =========================
# GLOBAL TIMER
# =========================
async def global_timer(user_id, minutes):
    await asyncio.sleep(minutes * 60)
    if user_id not in user_state:
        return
    await bot.send_message(user_id, "⏰ Уақыт аяқталды!")
    await finish_test_by_id(user_id)

# =========================
# SEND QUESTION
# =========================
async def send_question(message: types.Message):
    user_id = message.from_user.id
    state = user_state[user_id]

    q = state["questions"][state["index"]]

    if state["timer_min"] > 0:
        elapsed = time.time() - state["start_time"]
        remaining = max(0, state["timer_min"] * 60 - elapsed)
        time_text = f"⏳ Қалған уақыт: {int(remaining//60)}:{int(remaining%60):02d}"
    else:
        time_text = "⏳ Уақыт шектеусіз"

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="A"), KeyboardButton(text="B")],
            [KeyboardButton(text="C"), KeyboardButton(text="D")],
            [KeyboardButton(text="📊 Прогресс"), KeyboardButton(text="🔄 Қайта бастау")],
            [KeyboardButton(text="🔙 Бас мәзірге оралу")]
        ],
        resize_keyboard=True
    )

    await message.answer(
        f"{q['q']}\n\n"
        f"{time_text}\n\n"
        f"{state['index'] + 1} / {len(state['questions'])}\n\n"
        + "\n".join(q["options"]),
        reply_markup=kb
    )

# =========================
# ANSWER
# =========================
@dp.message(F.text.in_(["A", "B", "C", "D"]))
async def answer(message: types.Message):
    user_id = message.from_user.id
    state = user_state[user_id]

    q = state["questions"][state["index"]]
    is_correct = message.text == q["answer"]

    if is_correct:
        state["score"] += 1
    else:
        state["errors"].append(q)

    if state["mode"] == "learn":
        await message.answer("✔ Дұрыс!" if is_correct else f"❌ Қате! Дұрыс: {q['answer']}")

    state["index"] += 1

    if state["index"] < len(state["questions"]):
        await send_question(message)
    else:
        await finish_test(message)

# =========================
# FINISH TEST
# =========================
async def finish_test(message: types.Message):
    await finish_test_by_id(message.from_user.id)

async def finish_test_by_id(user_id):
    state = user_state[user_id]
    score = state["score"]
    total = len(state["questions"])

    user_stats.setdefault(user_id, {"attempts": 0, "best": 0})
    user_stats[user_id]["attempts"] += 1
    user_stats[user_id]["best"] = max(user_stats[user_id]["best"], score)

    elapsed = time.time() - state["start_time"]

    text = (
        f"🏁 ТЕСТ АЯҚТАЛДЫ\n\n"
        f"Нәтиже: {score} / {total}\n"
        f"⏱ Уақыт: {int(elapsed//60)}:{int(elapsed%60):02d}\n"
        f"Ең жақсы нәтиже: {user_stats[user_id]['best']}\n"
    )

    if state["mode"] == "exam" and state["errors"]:
        text += "\n❌ Қателер:\n\n"
        for i, q in enumerate(state["errors"][:10], 1):
            text += f"{i}. {q['q']}\n   Дұрыс: {q['answer']}\n\n"

    await bot.send_message(user_id, text, reply_markup=get_main_menu())

    if state.get("task"):
        state["task"].cancel()

    del user_state[user_id]

# =========================
# PROGRESS
# =========================
@dp.message(F.text == "📊 Прогресс")
async def progress(message: types.Message):
    state = user_state.get(message.from_user.id)
    if not state:
        return await message.answer("Тест жоқ")

    if state["timer_min"] > 0:
        elapsed = time.time() - state["start_time"]
        remaining = max(0, state["timer_min"] * 60 - elapsed)
        timer_text = f"⏳ Қалған уақыт: {int(remaining//60)}:{int(remaining%60):02d}"
    else:
        timer_text = "⏳ Уақыт шектеусіз"

    await message.answer(
        f"📊 ПРОГРЕСС\n\n"
        f"📌 {state['index']} / {len(state['questions'])}\n"
        f"✔ {state['score']}\n\n"
        f"{timer_text}"
    )

# =========================
# RESTART
# =========================
@dp.message(F.text == "🔄 Қайта бастау")
async def restart(message: types.Message):
    user_state.pop(message.from_user.id, None)
    await message.answer("🔄 /start арқылы қайта бастаңыз")

# =========================
# BACK MENU
# =========================
@dp.message(F.text == "🔙 Бас мәзірге оралу")
async def back(message: types.Message):
    user_state.pop(message.from_user.id, None)
    await message.answer("🏠 Бас мәзір", reply_markup=get_main_menu())

# =========================
# RATING
# =========================
@dp.message(F.text == "🏆 Рейтинг")
async def rating(message: types.Message):
    if not user_stats:
        return await message.answer("Деректер жоқ")

    sorted_users = sorted(user_stats.items(), key=lambda x: x[1]["best"], reverse=True)

    text = "🏆 РЕЙТИНГ:\n\n"
    for i, (uid, data) in enumerate(sorted_users[:10], 1):
        name = user_profile.get(uid, {}).get("name", f"User {uid}")
        text += f"{i}. {name}\n   {data['best']}/30\n   {data['attempts']} попыток\n\n"

    await message.answer(text)

# =========================
# RUN
# =========================
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
