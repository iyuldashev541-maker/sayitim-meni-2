import os
import io
import asyncio
import requests
import re
import random
import matplotlib.pyplot as plt
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    BufferedInputFile,
    WebAppInfo,
    ContentType
)
from dotenv import load_dotenv

# Sozlamalar
load_dotenv()
API_TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

user_data = {}


class ExpenseState(StatesGroup):
    waiting_for_amount = State()


# --- KLAVIATURA ---
def main_keyboard():
    # DIQQAT: Vercel bergan linkni shu yerga qo'ying
    web_app_url = "https://iyuldashev-maker.vercel.app"

    kb = [
        [KeyboardButton(text="🚀 Launcherni oching", web_app=WebAppInfo(url=web_app_url))],
        [KeyboardButton(text="➕ Xarajat qo'shish")],
        [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="💱 Valyuta kursi")],
        [KeyboardButton(text="💡 Aqlli maslahat")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


# --- TUZATILGAN GRAFIK FUNKSIYASI ---
def create_cool_chart(data):
    plt.style.use('default')
    fig, ax = plt.subplots(figsize=(8, 6))

    labels = list(data.keys())
    values = list(data.values())
    colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF']

    # Diagramma yozuvlari ko'rinishi uchun textprops qo'shildi
    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        autopct='%1.1f%%',
        startangle=140,
        colors=colors,
        textprops={'color': "black", 'fontsize': 12, 'weight': 'bold'}
    )

    plt.title("💰 Xarajatlar Tahlili", fontsize=16, pad=20)

    buf = io.BytesIO()
    # facecolor='white' rasm orqasi oq bo'lishini ta'minlaydi
    plt.savefig(buf, format='png', bbox_inches='tight', facecolor='white')
    buf.seek(0)
    plt.close()
    return buf


# --- HANDLERLAR ---
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("🏦 **Hamyon Plus - Launcher rejimi ishga tushdi!**",
                         reply_markup=main_keyboard(), parse_mode="Markdown")


@dp.message(F.content_type == ContentType.WEB_APP_DATA)
async def web_app_receive(message: types.Message, state: FSMContext):
    category = message.web_app_data.data
    await state.update_data(chosen_cat=category)
    await message.answer(f"📂 **{category}** tanlandi. \nMiqdorni kiriting (masalan: `15000 non`):",
                         parse_mode="Markdown")
    await state.set_state(ExpenseState.waiting_for_amount)


@dp.message(ExpenseState.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    match = re.search(r'(\d+)', message.text)
    if not match:
        return await message.answer("❌ Iltimos, raqam bilan yozing!")

    amount = int(match.group(1))
    data = await state.get_data()
    cat = data.get('chosen_cat', "Boshqa")
    uid = message.from_user.id

    if uid not in user_data: user_data[uid] = {}
    user_data[uid][cat] = user_data[uid].get(cat, 0) + amount

    await state.clear()
    await message.answer(f"✅ Saqlandi: {amount:,} so'm", reply_markup=main_keyboard())


@dp.message(F.text == "📊 Statistika")
async def show_stats(message: types.Message):
    uid = message.from_user.id
    if uid not in user_data or not user_data[uid]:
        return await message.answer("📭 Ma'lumot yo'q.")

    chart = create_cool_chart(user_data[uid])
    photo = BufferedInputFile(chart.read(), filename="stats.png")
    await message.answer_photo(photo=photo, caption="📊 Sizning xarajatlaringiz")


async def main():
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())