from src.llm.factory import LLMConfigurationError, build_llm_client
from src.settings import Settings


def test_factory_raises_for_unknown_provider() -> None:
    cfg = Settings(llm_provider="unknown")
    try:
        build_llm_client(cfg)
    except LLMConfigurationError:
        assert True
    else:
        assert False


def test_factory_raises_for_missing_openai_key() -> None:
    cfg = Settings(llm_provider="openai", openai_api_key="")
    try:
        build_llm_client(cfg)
    except LLMConfigurationError:
        assert True
    else:
        assert False
