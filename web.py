import re
import json
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def search_web(query: str, max_results: int = 5) -> list:
    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r["title"],
                    "url": r["href"],
                    "snippet": r["body"]
                })
    except Exception as e:
        return [{"error": f"Search failed: {e}"}]
    return results


def fetch_page(url: str, max_chars: int = 5000) -> str:
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")

        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        text = re.sub(r"\n{3,}", "\n\n", text)

        if len(text) > max_chars:
            text = text[:max_chars] + "\n\n...(truncated)"

        return text
    except Exception as e:
        return f"Error fetching page: {e}"


def search_and_summarize(query: str) -> str:
    results = search_web(query)

    if not results or "error" in results[0]:
        return f"Search failed: {results[0].get('error', 'no results')}"

    output = f"🔍 Результаты поиска по запросу: {query}\n\n"
    for i, r in enumerate(results[:5], 1):
        output += f"{i}. {r['title']}\n   {r['url']}\n   {r['snippet'][:300]}\n\n"
    return output
