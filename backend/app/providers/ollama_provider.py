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
        except httpx.TimeoutException as exc:
            raise RuntimeError("Ollama request timed out.") from exc
        except httpx.ConnectError as exc:
            raise RuntimeError("Cannot reach Ollama. Install/start Ollama and pull the configured model.") from exc
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(f"Ollama returned HTTP {exc.response.status_code}.") from exc
        except (httpx.RequestError, ValueError) as exc:
            raise RuntimeError("Ollama request failed or returned invalid JSON.") from exc
        if not isinstance(data, dict) or not isinstance(data.get("message"), dict):
            raise RuntimeError("Ollama returned an invalid response.")
        content = data["message"].get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama returned an empty response.")
        return content.strip()
