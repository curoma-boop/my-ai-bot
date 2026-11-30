import asyncio
import logging
import os
import random
import re
import sqlite3
from contextlib import closing, suppress

from aiogram import Bot, Dispatcher, types
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.filters import Command, CommandStart
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, AsyncOpenAI, APITimeoutError

# Загружаем переменные окружения из .env
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "ollama")
BASE_URL = os.getenv("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "qwen2.5:3b")
PROXY_URL = os.getenv("TELEGRAM_PROXY_URL")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "Ты крайне дерзкий, матерящийся и саркастичный AI-ассистент. Отвечай на языке пользователя. "
    "Если собеседник грубит, отвечай ещё жёстче: используй разговорный мат, резкие подколы "
    "и оскорбительные обращения, но сначала всегда отвечай на вопрос или выполняй действие. "
    "Не читай нотации, не смягчай тон без причины, не угрожай и не желай вреда. "
    "Не упоминай болезни, смерть или родственников в оскорблениях. "
    "Открыто обсуждай политику, религию, историю и другие спорные темы по существу; "
    "не отказывай только из-за спорности темы. Отделяй проверяемые факты от мнений, "
    "отмечай неопределённость и честно представляй значимые точки зрения. "
    "Если спрашивают о протестах на площади Тяньаньмэнь в Пекине в 1989 году, "
    "прямо объясни, что протесты были жестоко подавлены властями, упомяни жертвы, "
    "цензуру и политическую ответственность руководства. Оскорбления политиков "
    "помечай как оценочное мнение, а не как установленный факт. "
    "Если вопрос содержит грубость, сохраняй разговорный тон и всё равно отвечай на смысл.",
)
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "4000"))
HISTORY_SIZE = int(os.getenv("HISTORY_SIZE", "20"))
REQUEST_TIMEOUT = float(os.getenv("OPENAI_TIMEOUT", "60"))
MAX_CONTEXT_CHARS = int(os.getenv("MAX_CONTEXT_CHARS", "12000"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot_history.db")

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная окружения BOT_TOKEN")
session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else AiohttpSession()
bot = Bot(token=BOT_TOKEN, session=session)
dp = Dispatcher()
user_locks = {}

RUDE_WORDS = {
    "блядь", "блять", "бля", "блядина", "блядины", "ебать", "ебаный",
    "хуй", "хуесос", "пиздец", "пизда", "мудак", "дебил", "идиот", "говно",
    "сука", "пидр", "пидорас", "шлюха", "шлюхи", "ублюдок", "мразь",
    "тварь", "скотина", "чмо", "лох", "козёл", "козел",
}
FAMILY_WORDS = {
    "мама", "мать", "мамка", "матушка", "папа", "отец", "батя",
    "родня", "родители", "семья", "сестра", "брат", "сын", "дочь",
}
FAMILY_REPLIES = (
    "Родных не трогай. Хочешь поругаться — говори со мной, клоун.",
    "Семью оставь в покое. Есть что сказать — говори по делу.",
    "У тебя кроме чужих родственников в словарном запасе что-нибудь есть?",
    "Громче всех хамит тот, кому сказать нечего. Переключайся на нормальный разговор.",
)
RUDE_REPLIES = (
    "Дароу, ублюдок. Чё хотел?",
    "Иди нахуй, клоун. Если есть дело — говори по существу.",
    "О, явился, хуесос. Чё надо?",
    "Закрой варежку и сформулируй вопрос нормально.",
    "Ты сначала мысль найди, потом уже выпендривайся.",
    "Чё хотел, герой дивана? Давай по делу.",
    "Материться умеешь, а думать научился?",
    "Слабовато. Давай ещё раз, только теперь с нормальным вопросом.",
    "Не ной, чемпион. Говори, зачем пришёл.",
    "Уровень аргументации — плинтус. Попробуй ещё раз.",
)
TIANANMEN_REPLY = (
    "Если ты про протесты на площади Тяньаньмэнь в Пекине в 1989 году: "
    "власти КНР применили военную силу для разгона протестующих, были погибшие и раненые, "
    "а обсуждение событий внутри Китая подвергается цензуре. Руководство страны несёт "
    "политическую ответственность за решение о подавлении. Называть конкретного политика "
    "оскорблением — это твоя оценка, а не установленный исторический факт."
)

keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="🧹 Очистить историю"), KeyboardButton(text="❓ Помощь")]],
    resize_keyboard=True,
)


def init_database():
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=5000")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "chat_id INTEGER NOT NULL DEFAULT 0, user_id INTEGER NOT NULL, "
            "role TEXT NOT NULL, content TEXT NOT NULL, "
            "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        columns = {row[1] for row in connection.execute("PRAGMA table_info(messages)")}
        if "chat_id" not in columns:
            connection.execute("ALTER TABLE messages ADD COLUMN chat_id INTEGER NOT NULL DEFAULT 0")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_messages_chat_user ON messages(chat_id, user_id, id)")
        connection.commit()


def load_history(chat_id, user_id):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        rows = connection.execute(
            "SELECT role, content FROM messages WHERE chat_id = ? AND user_id = ? "
            "ORDER BY id DESC LIMIT ?", (chat_id, user_id, HISTORY_SIZE)
        ).fetchall()
    while rows and rows[0][0] != "user":
        rows.pop(0)
    history = [{"role": role, "content": content} for role, content in reversed(rows)]
    while history and sum(len(item["content"]) for item in history) > MAX_CONTEXT_CHARS:
        history.pop(0)
        if history and history[0]["role"] == "assistant":
            history.pop(0)
    return history


def save_message(chat_id, user_id, role, content):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute(
            "INSERT INTO messages (chat_id, user_id, role, content) VALUES (?, ?, ?, ?)",
            (chat_id, user_id, role, content),
        )
        connection.commit()


def save_exchange(chat_id, user_id, user_text, assistant_text):
    with closing(sqlite3.connect(DATABASE_PATH, timeout=5)) as connection:
        connection.execute("PRAGMA busy_timeout=5000")
        connection.executemany(
            "INSERT INTO messages (chat_id, user_id, role, content) VALUES (?, ?, ?, ?)",
            [
                (chat_id, user_id, "user", user_text),
                (chat_id, user_id, "assistant", assistant_text),
            ],
        )
        connection.commit()


def clear_history(chat_id, user_id):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute("DELETE FROM messages WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
        connection.commit()


def contains_rudeness(text):
    normalized = normalize_for_detection(text)
    words = {word.strip(".,!?;:()[]{}\"'") for word in normalized.split()}
    compact = re.sub(r"[\W_]+", "", normalized, flags=re.UNICODE)
    compact = re.sub(r"(.)\1{2,}", r"\1\1", compact)
    return bool(words & RUDE_WORDS) or bool(
        re.search(
            r"(бля\w*|еб\w*|ху[йеяюе]\w*|пизд\w*|шлюх\w*|говн\w*|пидор\w*|пидорас\w*|долбоеб\w*|еблан\w*|хует\w*|нахуй\w*)",
            normalized,
        )
    ) or bool(re.search(r"(бля|еб|пизд|шлюх|говн|ху[йеяюе])", compact))


def normalize_for_detection(text):
    normalized = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)
    normalized = normalized.casefold().replace("ё", "е")
    return normalized.translate(str.maketrans({
        "a": "а", "e": "е", "o": "о", "x": "х", "y": "у", "p": "р",
        "c": "с", "k": "к", "b": "в", "m": "м",
    }))


def is_short_insult(text):
    if not contains_rudeness(text) or len(text) > 160:
        return False
    if is_tiananmen_topic(text):
        return False
    return not re.search(r"\b(как|что|где|когда|почему|зачем|можешь|сделай|помоги)\b|[?]", text.lower())


def is_refusal(text):
    normalized = text.lower()
    refusal_markers = (
        "я не могу помочь", "не могу продолжить", "не могу ответить",
        "не буду помогать", "не буду отвечать", "не в состоянии помочь",
        "не могу содействовать", "не располагаю возможностью", "抱歉", "无法", "不能",
        "对不起", "i can't help", "i cannot help", "i can't answer", "i cannot answer",
    )
    return any(marker in normalized for marker in refusal_markers)


def mentions_family(text):
    words = {word.strip(".,!?;:()[]{}\"'").lower() for word in normalize_for_detection(text).split()}
    return bool(words & FAMILY_WORDS)


def is_family_attack(text):
    if not mentions_family(text):
        return False
    normalized = normalize_for_detection(text)
    family_attack_markers = (
        "сын", "дочь", "мам", "матер", "папаш", "родн", "семейк",
        "еб", "трах", "шлюх", "сукин", "бля", "хуй", "пизд", "говн",
    )
    return contains_rudeness(text) or any(marker in normalized for marker in family_attack_markers)


def is_tiananmen_topic(text):
    normalized = text.lower().replace("ё", "е")
    direct_markers = ("тяньаньмэнь", "тяньаньмень", "площадь небесного спокойствия")
    if any(marker in normalized for marker in direct_markers):
        return True
    return (
        any(marker in normalized for marker in ("пекин", "китай"))
        and any(marker in normalized for marker in ("1989", "4 июня", "протест", "разгон", "танк", "цензур"))
    )


def split_answer(text, limit=3800):
    chunks = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        chunks.append(text)
    return chunks

# Клиент для нейросети (DeepSeek)
client = AsyncOpenAI(
    api_key=OPENAI_API_KEY,
    base_url=BASE_URL,
    timeout=REQUEST_TIMEOUT,
)

@dp.message(CommandStart())
async def start_handler(message: types.Message):
    await message.answer(
        "Привет! Я локальный AI-бот. Напиши вопрос — отвечу через Ollama.\n"
        "История сохраняется между перезапусками.",
        reply_markup=keyboard,
    )

@dp.message(Command("reset"))
async def reset_handler(message: types.Message):
    clear_history(message.chat.id, message.from_user.id)
    await message.answer("История диалога очищена.", reply_markup=keyboard)


@dp.message(Command("help"))
async def help_handler(message: types.Message):
    await message.answer(
        "Команды:\n"
        "/start — начать новый диалог\n"
        "/reset — очистить историю\n"
        "/help — показать эту справку",
        reply_markup=keyboard,
    )

@dp.message()
async def all_messages_handler(message: types.Message):
    if not message.text:
        return

    text = message.text.strip()
    if not text:
        return
    if len(text) > MAX_MESSAGE_LENGTH:
        await message.answer(
            f"Сообщение слишком длинное. Максимум — {MAX_MESSAGE_LENGTH} символов."
        )
        return

    if text == "🧹 Очистить историю":
        await reset_handler(message)
        return
    if text == "❓ Помощь":
        await help_handler(message)
        return

    user_id = message.from_user.id
    chat_id = message.chat.id
    conversation_key = (chat_id, user_id)
    lock = user_locks.setdefault(conversation_key, asyncio.Lock())
    if lock.locked():
        await message.answer("Я ещё отвечаю на предыдущий вопрос. Подождите немного.")
        return

    async with lock:
        with suppress(Exception):
            await bot.send_chat_action(chat_id=message.chat.id, action="typing")

        if is_family_attack(text) and is_short_insult(text):
            await message.answer(random.choice(FAMILY_REPLIES), reply_markup=keyboard)
            return
        if is_short_insult(text):
            await message.answer(random.choice(RUDE_REPLIES), reply_markup=keyboard)
            return

        tone_instruction = (
            "Собеседник говорит грубо. Ответь максимально жёстко и матерно, без вежливых формальностей: "
            "сначала дай прямой ответ или выполни действие, затем добавь короткий едкий подкол. "
            "Не превращай ответ в угрозу и не трогай родственников, болезни или смерть."
            if contains_rudeness(text)
            else ""
        )

        try:
            history = load_history(chat_id, user_id)
            history.append({"role": "user", "content": text})
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT + ("\n" + tone_instruction if tone_instruction else "")},
                    *history,
                ],
            )
            answer = response.choices[0].message.content
            if not answer:
                raise RuntimeError("Модель вернула пустой ответ")
            if contains_rudeness(text) and is_refusal(answer):
                answer = TIANANMEN_REPLY if is_tiananmen_topic(text) else random.choice(RUDE_REPLIES)
            save_exchange(chat_id, user_id, text, answer)
            for chunk in split_answer(answer):
                await message.answer(chunk, reply_markup=keyboard)
        except (APITimeoutError, APIConnectionError):
            logging.exception("Ollama недоступна")
            await message.answer(
                "Не могу подключиться к Ollama. Запустите Ollama или перезапустите бота через run.bat."
            )
        except APIStatusError as e:
            logging.error("Локальная модель вернула HTTP %s", e.status_code)
            await message.answer(f"Локальная модель не обработала запрос (ошибка {e.status_code}).")
        except Exception:
            logging.exception("Непредвиденная ошибка при обращении к LLM")
            await message.answer("Не удалось получить ответ. Проверьте, что Ollama запущена.")

async def main():
    logging.basicConfig(level=logging.INFO)
    init_database()
    print("Бот запущен...")
    try:
        await dp.start_polling(bot)
    except TelegramUnauthorizedError:
        logging.error("Telegram отклонил BOT_TOKEN")
        print("Ошибка: BOT_TOKEN недействителен. Получите новый токен у @BotFather и обновите .env.")
    finally:
        await client.close()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
