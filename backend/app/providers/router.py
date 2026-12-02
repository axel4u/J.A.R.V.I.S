from app.config import get_settings
from app.providers.openai_provider import OpenAIProvider
from app.providers.ollama_provider import OllamaProvider

from app.providers.cloud import CloudProvider, CloudFallback

def select_provider(requested: str | None = None, local_only: bool = False):
    settings = get_settings()
    if settings.cloud_only:
        if local_only or settings.local_only:
            raise RuntimeError("Local-only request cannot use cloud inference.")
        choice = requested or settings.default_provider
        if choice == "auto":
            return CloudFallback()
        if choice in ("groq", "gemini"):
            return CloudProvider(choice)
        raise RuntimeError("Provider disabled in cloud-only mode.")
    if requested in ("groq", "gemini") and not (local_only or settings.local_only):
        return CloudProvider(requested)
    if local_only or settings.local_only:
        return OllamaProvider()
    choice = requested or settings.default_provider
    if choice == "ollama":
        return OllamaProvider()
    if choice == "openai":
        return OpenAIProvider()
    if choice == "auto":
        if settings.openai_api_key:
            return OpenAIProvider()
        return OllamaProvider()
    raise RuntimeError("Unsupported provider selection.")

async def provider_status():
    settings = get_settings()
    return {
        "cloud_only": settings.cloud_only,
        "cloud_fallback_enabled": settings.cloud_fallback_enabled,
        "groq": {"configured": bool(settings.groq_api_key.get_secret_value()), "model": settings.groq_model},
        "gemini": {"configured": bool(settings.gemini_api_key.get_secret_value()), "model": settings.gemini_model},
        "default_provider": settings.default_provider,
        "local_only_default": settings.local_only,
        "openai": {"configured": bool(settings.openai_api_key), "model": settings.openai_model},
        "ollama": {"base_url": settings.ollama_base_url, "model": settings.ollama_model, "availability": "not_checked"},
        "privacy": "local_only requests are never routed to OpenAI",
    }
