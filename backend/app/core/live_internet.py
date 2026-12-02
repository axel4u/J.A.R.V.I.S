"""Read-only search gateway. Retrieved text is untrusted, never executable."""
import asyncio
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
from app.config import get_settings

KINDS = {"web", "sports", "weather", "news"}
_lock = asyncio.Lock()
_day = ""
_count = 0

def classify_live(message: str) -> str | None:
    if re.search(r"live score|match score|current score|live football score|লাইভ ফুটবল|मैच का स्कोर|লাইভ স্কোর|लाइव स्कोर", message, re.I):
        return "sports"
    if re.search(r"weather|forecast|আবহাওয়া|আবহাওয়া|मौसम", message, re.I):
        return "weather"
    if re.search(r"latest news|headlines|আজকের খবর|ताज़ा खबर", message, re.I):
        return "news"
    if re.search(r"search (?:the )?(?:web|internet)|look up online|web search", message, re.I):
        return "web"
    return None

def source_url(value):
    if not isinstance(value, str) or len(value) > 2048 or any(c.isspace() or ord(c)<32 for c in value):
        return None
    try:
        u = urlsplit(value)
        if u.scheme == "https" and u.hostname and not u.username and not u.password:
            return value
    except ValueError:
        pass
    return None

async def retrieve(query: str, kind: str, *, consent: bool, local_only: bool = False):
    global _day, _count
    if not consent or local_only or get_settings().local_only or os.getenv("JARVIS_INTERNET_ENABLED") != "1":
        raise PermissionError("Internet retrieval requires explicit consent and server opt-in")
    if kind not in KINDS or not 1 <= len(query.strip()) <= 500:
        raise ValueError("Invalid search request")
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Search provider not configured")
    async with _lock:
        today = datetime.now(timezone.utc).date().isoformat()
        if today != _day:
            _day, _count = today, 0
        if _count >= 25:
            raise RuntimeError("Daily search budget exhausted")
        _count += 1
    payload = {"query": query, "search_depth": "basic", "max_results": 5,
               "topic": "news" if kind == "news" else "general",
               "include_answer": False, "include_raw_content": False,
               "auto_parameters": False}
    if kind in {"sports", "weather", "news"}:
        payload["time_range"] = "day"
    try:
        async with asyncio.timeout(20):
            async with httpx.AsyncClient(timeout=15, follow_redirects=False, trust_env=False) as client:
                async with client.stream("POST", "https://api.tavily.com/search",
                    headers={"Authorization": "Bearer " + key}, json=payload) as response:
                    response.raise_for_status()
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data.extend(chunk)
                        if len(data) > 512000:
                            raise RuntimeError("Search response too large")
        parsed = json.loads(data)
        sources = []
        for item in parsed["results"][:5]:
            url = source_url(item.get("url"))
            if url and isinstance(item.get("content"), str):
                sources.append({"id": len(sources)+1, "url": url,
                    "title": str(item.get("title", ""))[:200],
                    "excerpt": item["content"][:1200]})
        return {"kind": kind, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "sources": sources, "verified_live": False}
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, AttributeError):
        raise RuntimeError("Search provider unavailable") from None

def render_sources(result):
    lines = ["Retrieved web excerpts (not a verified live feed):", result["retrieved_at"]]
    for s in result["sources"]:
        lines.append(f'[{s["id"]}] {s["title"]}\n{s["excerpt"]}\n{s["url"]}')
    if not result["sources"]:
        lines.append("No usable sources returned. Current information cannot be confirmed.")
    return "\n\n".join(lines)
