import os

from src.llm.base import LLMClient
from src.llm.providers.gemini_client import GeminiClient
from src.llm.providers.openai_client import OpenAIClient
from src.settings import Settings


class LLMConfigurationError(ValueError):
    pass


def build_llm_client(settings: Settings) -> LLMClient:
    provider = settings.llm_provider.strip().lower()

    builders = {
        "gemini": _build_gemini_client,
        "openai": _build_openai_client,
    }

    if provider not in builders:
        raise LLMConfigurationError(f"Unsupported LLM_PROVIDER '{settings.llm_provider}'")

    return builders[provider](settings)


def _build_gemini_client(settings: Settings) -> LLMClient:
    has_key = bool(settings.gemini_api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    if not has_key:
        raise LLMConfigurationError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is required when LLM_PROVIDER=gemini"
        )
    return GeminiClient(
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        api_key=settings.gemini_api_key,
        api_version=settings.gemini_api_version,
    )


def _build_openai_client(settings: Settings) -> LLMClient:
    has_key = bool(settings.openai_api_key or os.getenv("OPENAI_API_KEY"))
    if not has_key:
        raise LLMConfigurationError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
    return OpenAIClient(
        api_key=settings.openai_api_key,
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        base_url=settings.openai_base_url,
        timeout=settings.llm_timeout_seconds,
    )
