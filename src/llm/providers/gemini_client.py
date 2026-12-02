from google import genai

from src.llm.base import LLMClient


class GeminiClient(LLMClient):
    def __init__(self, model: str, temperature: float = 0.0, api_key: str = ""):
        self._model = model
        self._temperature = temperature
        if api_key:
            self._client = genai.Client(api_key=api_key)
        else:
            self._client = genai.Client()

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
