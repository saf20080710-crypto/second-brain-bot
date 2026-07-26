import os
import base64
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


def analyze_image(image_path: str, prompt: str = "Что это за еда? Определи калории, БЖУ, полезно или нет.") -> str:
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        return "❌ OPENROUTER_API_KEY не указан"

    try:
        import PIL.Image
        img = PIL.Image.open(image_path)

        import io
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64 = base64.b64encode(buf.getvalue()).decode()

        client = OpenAI(api_key=key, base_url="https://openrouter.ai/api/v1")
        resp = client.chat.completions.create(
            model="qwen/qwen2.5-vl-72b-instruct:free",
            messages=[
                {"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]}
            ],
            max_tokens=2000
        )
        return resp.choices[0].message.content
    except ImportError:
        return "❌ PIL не установлен (pip install pillow)"
    except Exception as e:
        return f"❌ Ошибка: {e}"


def transcribe_voice(audio_path: str) -> str:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return "❌ GROQ_API_KEY не указан (https://console.groq.com/keys)"

    try:
        from groq import Groq
        client = Groq(api_key=key)

        with open(audio_path, "rb") as f:
            resp = client.audio.transcriptions.create(
                file=(os.path.basename(audio_path), f.read()),
                model="whisper-large-v3-turbo",
                language="ru",
                response_format="text"
            )
        return resp
    except Exception as e:
        return f"❌ Ошибка распознавания: {e}"
