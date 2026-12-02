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
        response = await self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=input_items,
        )
        output = getattr(response, "output_text", None)
        if not output:
            raise RuntimeError("OpenAI returned no text output.")
        return output
