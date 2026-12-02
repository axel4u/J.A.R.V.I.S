import httpx
from app.config import get_settings

class OllamaProvider:
    name = "ollama"

    def __init__(self):
        settings = get_settings()
        self.url = settings.ollama_base_url.rstrip("/") + "/api/chat"
        self.model = settings.ollama_model
        self.timeout = settings.request_timeout_seconds

    async def generate(self, system_prompt: str, messages: list[dict]) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(self.url, json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.ConnectError as exc:
            raise RuntimeError("Cannot reach Ollama. Install/start Ollama and pull the configured model.") from exc
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(f"Ollama returned HTTP {exc.response.status_code}: {exc.response.text[:300]}") from exc
        return data.get("message", {}).get("content", "").strip()
