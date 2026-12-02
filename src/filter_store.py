from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from uuid import uuid4


@dataclass
class FilterEntry:
    filter_id: str
    question: str
    sql: str
    created_at: datetime
    expires_at: datetime


class FilterStore:
    def __init__(self, ttl_seconds: int = 1800):
        self._ttl_seconds = ttl_seconds
        self._entries: dict[str, FilterEntry] = {}
        self._lock = Lock()

    def create(self, question: str, sql: str) -> FilterEntry:
        now = datetime.now(timezone.utc)
        entry = FilterEntry(
            filter_id=uuid4().hex,
            question=question,
            sql=sql,
            created_at=now,
            expires_at=now + timedelta(seconds=self._ttl_seconds),
        )
        with self._lock:
            self._cleanup_locked(now)
            self._entries[entry.filter_id] = entry
        return entry

    def get(self, filter_id: str) -> FilterEntry | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._cleanup_locked(now)
            return self._entries.get(filter_id)

    def _cleanup_locked(self, now: datetime) -> None:
        expired_ids = [filter_id for filter_id, entry in self._entries.items() if entry.expires_at <= now]
        for filter_id in expired_ids:
            del self._entries[filter_id]

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


filter_store = FilterStore()
