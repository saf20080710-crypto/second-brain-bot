import os
import json
from pathlib import Path
from openai import OpenAI

from dotenv import load_dotenv
load_dotenv()


def get_config():
    return {
        "provider": os.getenv("AI_PROVIDER", "deepseek").lower(),
        "deepseek_key": os.getenv("DEEPSEEK_API_KEY"),
        "openai_key": os.getenv("OPENAI_API_KEY"),
        "ollama_url": os.getenv("OLLAMA_URL", "http://localhost:11434/v1"),
        "deepseek_model": os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        "openai_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "ollama_model": os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
    }


def ai_search(query: str, vault_path: Path = None) -> str:
    cfg = get_config()

    if vault_path is None:
        vault_path = Path(__file__).parent

    notes_text = ""
    for md_file in sorted(vault_path.rglob("*.md")):
        if ".obsidian" in md_file.parts:
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            rel = md_file.relative_to(vault_path)
            notes_text += f"=== {rel} ===\n{content}\n\n"
        except Exception:
            continue

    if not notes_text.strip():
        return "📭 В vault нет заметок для поиска"

    system_prompt = (
        "Ты — AI-ассистент второго мозга. "
        "Ниже — заметки пользователя из Obsidian vault. "
        "Ответь на вопрос на основе этих заметок. "
        "Упоминай названия файлов. Будь кратким."
    )

    try:
        if cfg["provider"] == "deepseek":
            if not cfg["deepseek_key"]:
                return "❌ DEEPSEEK_API_KEY не указан в .env"
            client = OpenAI(api_key=cfg["deepseek_key"], base_url="https://api.deepseek.com")
            model = cfg["deepseek_model"]

        elif cfg["provider"] == "openai":
            if not cfg["openai_key"]:
                return "❌ OPENAI_API_KEY не указан в .env"
            client = OpenAI(api_key=cfg["openai_key"])
            model = cfg["openai_model"]

        elif cfg["provider"] == "ollama":
            client = OpenAI(api_key="ollama", base_url=cfg["ollama_url"])
            model = cfg["ollama_model"]

        else:
            return f"❌ Неизвестный AI_PROVIDER: {cfg['provider']} (доступны: deepseek, openai, ollama)"

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Заметки:\n{notes_text[:50000]}\n\nВопрос: {query}"}
            ],
            temperature=0.3,
            max_tokens=1500
        )
        return response.choices[0].message.content

    except Exception as e:
        return f"❌ Ошибка AI: {e}"
