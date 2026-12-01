from functools import lru_cache

from src.llm import LLMClient, build_llm_client
from src.settings import settings


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient:
    return build_llm_client(settings)
