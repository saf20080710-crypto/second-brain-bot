# 🧠 Second Brain

Obsidian vault + Telegram bot + AI search

## 📱 Telegram Bot

Бот сохраняет в Obsidian vault всё, что ты ему шлёшь.

### Возможности
- 📝 **Текст** → заметка в `00-Inbox`
- 📸 **Фото** → `Attachments/` + заметка
- 🎤 **Голосовые** → `Attachments/` + заметка
- 🔍 `/search <запрос>` — AI-поиск по всем заметкам
- 📋 `/today` — показать daily note
- 🏷️ `/tags` — список тегов

### Установка

1. Получи токен у [@BotFather](https://t.me/BotFather) в Telegram
2. Получи OpenAI API ключ на https://platform.openai.com/api-keys
3. Открой `.env` и вставь:
```
TELEGRAM_BOT_TOKEN=твой_токен_бота
OPENAI_API_KEY=твой_openai_ключ
```

### Запуск

```powershell
python bot.py
```

## 📁 Структура vault

| Папка | Назначение |
|-------|-----------|
| `00-Inbox` | Всё новое и необработанное |
| `01-Areas/Health` | Здоровье |
| `01-Areas/Work` | Работа |
| `01-Areas/Learning` | Учёба |
| `01-Areas/Finance` | Финансы |
| `02-Projects` | Проекты |
| `03-Archive` | Архив |
| `04-Daily` | Ежедневные заметки |
| `Templates` | Шаблоны |
| `Attachments` | Файлы, фото, голосовые |

## 🔌 Obsidian плагины (рекомендуемые)

- **Smart Connections** — AI-поиск по vault
- **Copilot** — AI-ассистент
- **Tasks** — задачи
- **Dataview** — запросы к заметкам
- **Calendar** — календарь
- **Excalidraw** — схемы
