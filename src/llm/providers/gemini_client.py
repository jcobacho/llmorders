from google import genai
from google.genai import types

from src.llm.base import LLMClient


class GeminiClient(LLMClient):
    def __init__(self, model: str, temperature: float = 0.0, api_key: str = "", api_version: str = "v1beta"):
        self._model = model
        self._temperature = temperature
        http_options = types.HttpOptions(api_version=api_version)
        if api_key:
            self._client = genai.Client(api_key=api_key, http_options=http_options)
        else:
            self._client = genai.Client(http_options=http_options)

    def generate_sql(self, question: str, schema_context: str) -> str:
        prompt = (
            "You are a SQL assistant. Return only SQL with no markdown. "
            "Generate one read-only query that answers the question.\n\n"
            f"Schema context:\n{schema_context}\n\n"
            f"Question:\n{question}"
        )
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config={"temperature": self._temperature},
        )
        return (response.text or "").strip()
