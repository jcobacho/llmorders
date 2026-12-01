from abc import ABC, abstractmethod


class LLMClient(ABC):
    @abstractmethod
    def generate_sql(self, question: str, schema_context: str) -> str:
        raise NotImplementedError
