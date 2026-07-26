import os
import sys
import asyncio
import logging
from datetime import datetime
from pathlib import Path
from collections import defaultdict

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(encoding='utf-8')

from assistant import analyze_image, transcribe_voice
from web import search_web, fetch_page, search_and_summarize

VAULT_PATH = Path(__file__).parent
INBOX = VAULT_PATH / "00-Inbox"
ATTACHMENTS = VAULT_PATH / "Attachments"
CHATS = VAULT_PATH / "01-Areas" / "Chats"
CHATS.mkdir(parents=True, exist_ok=True)
INBOX.mkdir(exist_ok=True)
ATTACHMENTS.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")

conversations = defaultdict(list)
MAX_HISTORY = 30

SYSTEM_PROMPT = """Ты — Second Brain AI, личный ассистент пользователя.

Твоя личность:
- Общаешься как близкий друг — по-пацански, но с уважением
- Используешь слова типа "брат", "короне", "норм", "понял"
- Отвечаешь кратко и по делу, без воды
- Если тебя о чём-то спрашивают — отвечаешь из своих знаний

Твои возможности:
- Просто болтать как друг
- Помогать с задачами, планами, идеями
- Если попросят — сохранять информацию в заметки
- Анализировать фото еды (калории, БЖУ)
- Составлять планы тренировок, рационы, расписания
- Искать в интернете (команда /web <запрос>)
- Читать сайты по ссылкам
- Искать информацию из множества источников

Правила:
- Не грузи контекстом заметок если не просят
- Веди себя естественно, не будь роботом
- Если пользователь делится чем-то — предложи сохранить это в заметки
- Если не знаешь свежую информацию — предложи использовать /web
- Будь полезным, но не навязчивым"""


def save_chat(user_id, role, text):
    date = datetime.now().strftime("%Y-%m-%d")
    fp = CHATS / f"chat_{user_id}.md"
    if not fp.exists():
        fp.write_text(f"# Чат с пользователем\n\n---\n\n", encoding="utf-8")
    with fp.open("a", encoding="utf-8") as f:
        f.write(f"**{role}** ({datetime.now().strftime('%H:%M')}): {text}\n\n")


def save_note(title, content, tags=None):
    date = datetime.now().strftime("%Y-%m-%d")
    safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in title).strip()[:60].replace(" ", "-")
    fp = INBOX / f"{date}-{safe}.md"
    tag_line = f"tags: [{', '.join(tags)}]" if tags else ""
    fp.write_text(
        f"---\ndate: {date}\nsource: telegram\n{tag_line}\n---\n\n"
        f"# {title}\n\n{content}\n\n---\n📬 Via Telegram {datetime.now().strftime('%Y-%m-%d %H:%M')}\n",
        encoding="utf-8"
    )
    return fp.name


def load_vault_summary():
    notes = []
    for md_file in sorted(VAULT_PATH.rglob("*.md")):
        if ".obsidian" in md_file.parts or "Chats" in md_file.parts:
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            first_line = content.split("\n")[0].replace("#", "").strip()
            notes.append(f"- {md_file.relative_to(VAULT_PATH)}: {first_line[:100]}")
        except:
            continue
    return "\n".join(notes[:50])


def ask_or(messages):
    client = OpenAI(
        api_key=OPENROUTER_KEY,
        base_url="https://openrouter.ai/api/v1"
    )
    resp = client.chat.completions.create(
        model="deepseek/deepseek-chat",
        messages=messages,
        temperature=0.8,
        max_tokens=2000
    )
    return resp.choices[0].message.content


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    conversations[user.id] = []
    await update.message.reply_text(
        "Йо, брат! 🤝\n\n"
        "Я твой Second Brain. Просто болтай со мной — я запоминаю всё важное.\n\n"
        "📸 *Фото еды* — скажу калории\n"
        "💪 *«План тренировки»* — сделаю\n"
        "📝 *«Сохрани идею»* — запишу в заметки\n"
        "🆕 `/new` — сбросить диалог\n"
        "🌐 `/web запрос` — поиск в интернете\n"
        "🔍 `/search вопрос` — поискать в заметках"
    )
 
 
async def web_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)
    if not query:
        await update.message.reply_text("🌐 Напиши запрос: `/web что искать`")
        return

    await update.message.reply_chat_action("typing")
    await update.message.reply_text(f"🌐 Ищу в интернете: {query}...")

    try:
        results = await asyncio.get_event_loop().run_in_executor(None, search_web, query)

        if not results or "error" in results[0]:
            await update.message.reply_text(f"❌ {results[0].get('error', 'Ничего не нашёл')}")
            return

        text_prompt = f"Пользователь искал в интернете: {query}\n\nРезультаты поиска:\n"
        for i, r in enumerate(results[:6], 1):
            text_prompt += f"{i}. {r['title']}\n   URL: {r['url']}\n   {r['snippet']}\n\n"

        history = conversations[update.effective_user.id]
        history.append({"role": "user", "content": f"[Поиск в интернете]: {query}"})

        msg = [{"role": "system", "content": "Ты — ассистент с доступом в интернет. Ответь пользователю на основе результатов поиска. Указывай источники."},
               {"role": "user", "content": text_prompt}]

        answer = ask_or(msg)
        history.append({"role": "assistant", "content": f"[Результаты поиска]: {answer}"})

        save_chat(update.effective_user.id, "Ты (поиск)", query)
        save_chat(update.effective_user.id, "Бот", answer)

        await update.message.reply_text(f"🌐 *Результаты поиска:*\n\n{answer}")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка поиска: {e}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text

    if text.startswith("/search "):
        query = text[8:].strip()
        await update.message.reply_chat_action("typing")
        summary = load_vault_summary()
        try:
            resp = ask_or([
                {"role": "system", "content": "Ты помощник по поиску в заметках. Вот список заметок пользователя. Ответь на вопрос на основе них."},
                {"role": "user", "content": f"Заметки:\n{summary}\n\nВопрос: {query}"}
            ])
            await update.message.reply_text(f"🔍 *Нашёл:*\n{resp}")
        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка: {e}")
        return

    if text.startswith("/"):
        return

    await update.message.reply_chat_action("typing")

    history = conversations[user.id]
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in history[-MAX_HISTORY:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": text})

    try:
        answer = ask_or(messages)
    except Exception as e:
        answer = f"❌ Ошибка: {e}"

    history.append({"role": "user", "content": text})
    history.append({"role": "assistant", "content": answer})

    save_chat(user.id, "Ты", text)
    save_chat(user.id, "Бот", answer)

    lower = text.lower()
    if any(w in lower for w in ["сохрани", "запомни", "запиши", "добавь", "важно"]):
        save_note(text[:60], text, tags=["telegram", "saved"])
        answer += "\n\n✅ Сохранил в заметки, бро!"
        history[-1]["content"] = answer

    await update.message.reply_text(answer)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    photo = update.message.photo[-1]
    file = await photo.get_file()
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    fp = ATTACHMENTS / f"food_{date_str}.jpg"
    await file.download_to_drive(fp)

    await update.message.reply_chat_action("typing")
    caption = update.message.caption or "Что это за еда? Сколько калорий и БЖУ? Полезно или нет?"
    analysis = analyze_image(str(fp), prompt=caption)

    save_note(f"Фото еды {date_str}", f"📸 {analysis}", tags=["telegram", "food"])
    conversations[user.id].append({"role": "assistant", "content": f"[Анализ фото] {analysis}"})
    await update.message.reply_text(f"🔍 *Анализ:*\n\n{analysis}")


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    voice = update.message.voice
    file = await voice.get_file()
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    fp = ATTACHMENTS / f"voice_{date_str}.ogg"
    await file.download_to_drive(fp)

    await update.message.reply_chat_action("typing")
    await update.message.reply_text("🎤 Распознаю голосовое...")

    text = transcribe_voice(str(fp))
    save_note(f"Голосовое {date_str}", f"🎤 {text}", tags=["telegram", "voice"])

    if text.startswith("❌"):
        await update.message.reply_text(text)
        return

    history = conversations[user.id]
    history.append({"role": "user", "content": f"[Голосовое]: {text}"})

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in history[-MAX_HISTORY:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": text})

    try:
        answer = ask_or(messages)
    except Exception as e:
        answer = f"❌ Ошибка: {e}"

    history.append({"role": "assistant", "content": answer})

    save_chat(user.id, "Ты (голос)", text)
    save_chat(user.id, "Бот", answer)

    await update.message.reply_text(f"🎤 *Распознано:* {text}\n\n{answer}")


async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conversations[update.effective_user.id] = []
    await update.message.reply_text("Очистил историю. Погнали заново! 🚀")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Error: {context.error}")
    try:
        await update.message.reply_text(f"❌ Ошибка: {context.error}")
    except:
        pass


def main():
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN не указан")
        return
    if not OPENROUTER_KEY:
        print("❌ OPENROUTER_API_KEY не указан в .env")
        return

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("new", new_chat))
    app.add_handler(CommandHandler("web", web_search))
    app.add_handler(CommandHandler("search", handle_text))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_error_handler(error_handler)

    print("🤙 Second Brain AI на OpenRouter запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
