import pytest

from src.llm.factory import LLMConfigurationError, build_llm_client
from src.settings import Settings


def test_factory_raises_for_unknown_provider() -> None:
    cfg = Settings(llm_provider="unknown")
    with pytest.raises(LLMConfigurationError):
        build_llm_client(cfg)


def test_factory_raises_for_missing_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    cfg = Settings(llm_provider="openai", openai_api_key="", gemini_api_key="")
    with pytest.raises(LLMConfigurationError):
        build_llm_client(cfg)


def test_factory_raises_for_missing_gemini_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    cfg = Settings(llm_provider="gemini", gemini_api_key="", openai_api_key="")
    with pytest.raises(LLMConfigurationError):
        build_llm_client(cfg)
