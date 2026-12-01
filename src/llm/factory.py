from src.llm.base import LLMClient
from src.llm.providers.ollama_client import OllamaClient
from src.llm.providers.openai_client import OpenAIClient
from src.settings import Settings


class LLMConfigurationError(ValueError):
    pass


def build_llm_client(settings: Settings) -> LLMClient:
    provider = settings.llm_provider.strip().lower()

    builders = {
        "openai": _build_openai_client,
        "ollama": _build_ollama_client,
    }

    if provider not in builders:
        raise LLMConfigurationError(f"Unsupported LLM_PROVIDER '{settings.llm_provider}'")

    return builders[provider](settings)


def _build_openai_client(settings: Settings) -> LLMClient:
    if not settings.openai_api_key:
        raise LLMConfigurationError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
    return OpenAIClient(
        api_key=settings.openai_api_key,
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        base_url=settings.openai_base_url,
        timeout=settings.llm_timeout_seconds,
    )


def _build_ollama_client(settings: Settings) -> LLMClient:
    return OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        timeout=settings.llm_timeout_seconds,
    )
