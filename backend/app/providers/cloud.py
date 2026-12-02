import asyncio
import json
import time
from collections import deque

_attempts = deque()

def reserve_request():
    now = time.monotonic()
    while _attempts and _attempts[0] <= now - 60:
        _attempts.popleft()
    if len(_attempts) >= 10:
        raise RuntimeError('Local cloud request limit reached; wait one minute.')
    _attempts.append(now)

import httpx
from app.config import get_settings


class CloudError(RuntimeError):
    def __init__(self, provider: str, status: int = 0):
        self.retryable = status in (0, 429, 500, 502, 503, 504)
        super().__init__(f"{provider} request failed (HTTP {status})." if status else f"{provider} request unavailable.")


class CloudProvider:
    def __init__(self, name: str):
        if name not in ("groq", "gemini"):
            raise ValueError("Unsupported cloud provider")
        self.name = name
        settings = get_settings()
        self.key = getattr(settings, name + "_api_key").get_secret_value()
        self.model = getattr(settings, name + "_model")

    async def stream(self, system_prompt, messages):
        if self.name != "groq" or not self.key:
            raise RuntimeError("Groq streaming unavailable")
        reserve_request()
        payload = {"model": self.model, "messages": [{"role": "system", "content": system_prompt}, *messages], "max_completion_tokens": 2048, "stream": True}
        complete = False
        size = 0
        try:
            async with asyncio.timeout(60):
                async with httpx.AsyncClient(timeout=30, follow_redirects=False, trust_env=False) as client:
                    async with client.stream("POST", "https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": "Bearer " + self.key}, json=payload) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            raw = line[5:].strip()
                            if raw == "[DONE]":
                                complete = True
                                break
                            choices = json.loads(raw).get("choices", [])
                            if not choices:
                                continue
                            delta = choices[0].get("delta", {}).get("content")
                            if isinstance(delta, str) and delta:
                                size += len(delta)
                                if size > 32000:
                                    raise RuntimeError("Stream output limit exceeded")
                                yield delta
            if not complete or not size:
                raise RuntimeError("Incomplete cloud response")
        except (httpx.HTTPError, TimeoutError, ValueError, TypeError, KeyError, AttributeError):
            raise RuntimeError("Cloud stream interrupted") from None

    async def generate(self, system_prompt: str, messages: list[dict]) -> str:
        if not self.key:
            raise RuntimeError(f"{self.name} API key not configured.")
        reserve_request()
        if self.name == "groq":
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": "Bearer " + self.key}
            payload = {"model": self.model, "messages": [{"role": "system", "content": system_prompt}, *messages], "max_completion_tokens": 2048}
        else:
            if not self.model.replace("-", "").replace(".", "").isalnum():
                raise RuntimeError("Invalid Gemini model identifier.")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            headers = {"x-goog-api-key": self.key}
            payload = {"systemInstruction": {"parts": [{"text": system_prompt}]}, "contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in messages], "generationConfig": {"maxOutputTokens": 2048}}
        try:
            async with asyncio.timeout(35):
                async with httpx.AsyncClient(timeout=30, follow_redirects=False, trust_env=False) as client:
                    response = await client.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    data = response.json()
            if self.name == "groq":
                content = data["choices"][0]["message"]["content"]
            else:
                content = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty response")
            return content.strip()
        except httpx.HTTPStatusError as exc:
            raise CloudError(self.name, exc.response.status_code) from None
        except (httpx.RequestError, TimeoutError):
            raise CloudError(self.name) from None
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise RuntimeError(f"{self.name} returned no usable response.") from None


class CloudFallback:
    name = "groq"

    async def generate(self, system_prompt: str, messages: list[dict]) -> str:
        settings = get_settings()
        primary = CloudProvider("groq" if settings.groq_api_key.get_secret_value() else "gemini")
        self.name = primary.name
        try:
            return await primary.generate(system_prompt, messages)
        except CloudError as exc:
            if not exc.retryable or primary.name != "groq" or not settings.gemini_api_key.get_secret_value() or not settings.cloud_fallback_enabled:
                raise
        self.name = "gemini"
        return await CloudProvider("gemini").generate(system_prompt, messages)
