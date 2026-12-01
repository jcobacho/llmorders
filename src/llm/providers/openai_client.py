from openai import OpenAI

from src.llm.base import LLMClient


class OpenAIClient(LLMClient):
    def __init__(self, api_key: str, model: str, temperature: float = 0.0, base_url: str = "", timeout: int = 30):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for openai provider")
        self._model = model
        self._temperature = temperature
        kwargs = {"api_key": api_key, "timeout": timeout}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = OpenAI(**kwargs)

    def generate_sql(self, question: str, schema_context: str) -> str:
        prompt = (
            "You are a SQL assistant. Return only SQL with no markdown. "
            "Generate one read-only query that answers the question.\n\n"
            f"Schema context:\n{schema_context}\n\n"
            f"Question:\n{question}"
        )
        response = self._client.responses.create(
            model=self._model,
            temperature=self._temperature,
            input=prompt,
        )
        return (response.output_text or "").strip()
