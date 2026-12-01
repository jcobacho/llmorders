import httpx

from src.llm.base import LLMClient


class OllamaClient(LLMClient):
    def __init__(self, base_url: str, model: str, temperature: float = 0.0, timeout: int = 30):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._temperature = temperature
        self._timeout = timeout

    def generate_sql(self, question: str, schema_context: str) -> str:
        prompt = (
            "You are a SQL assistant. Return only SQL with no markdown. "
            "Generate one read-only query that answers the question.\n\n"
            f"Schema context:\n{schema_context}\n\n"
            f"Question:\n{question}"
        )
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self._temperature},
        }
        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(f"{self._base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
        return (data.get("response") or "").strip()
