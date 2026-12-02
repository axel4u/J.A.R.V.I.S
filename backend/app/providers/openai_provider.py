from app.config import get_settings

class OpenAIProvider:
    name = "openai"

    def __init__(self):
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured. Add it to backend/.env.")
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:
            raise RuntimeError('Install project dependencies with: pip install -e ".[dev]"') from exc
        self.client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.request_timeout_seconds)
        self.model = settings.openai_model

    async def generate(self, system_prompt: str, messages: list[dict]) -> str:
        # Responses API is the recommended interface for new OpenAI integrations.
        input_items = [{"role": m["role"], "content": m["content"]} for m in messages]
        from openai import APIError
        try:
            response = await self.client.responses.create(
                model=self.model,
                instructions=system_prompt,
                input=input_items,
            )
        except APIError as exc:
            raise RuntimeError("OpenAI request failed. Check model access, credentials and connectivity.") from exc
        finally:
            await self.client.close()
        output = getattr(response, "output_text", None)
        if not isinstance(output, str) or not output.strip():
            raise RuntimeError("OpenAI returned no text output.")
        return output
