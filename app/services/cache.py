from dataclasses import dataclass
from time import time
from typing import Any, Dict, Optional

from app.services.logger import EventLogger
from app.config import settings


@dataclass
class CacheHit:
    payload: Dict[str, Any]
    timestamp: int
    file_path: str


class CacheService:
    """
    Cloud-ready cache store (SQLite local equivalent).
    Later can be swapped to Redis/DynamoDB without touching other layers.
    """

    def __init__(self, logger: EventLogger, ttl_seconds: int = settings.cache_ttl_seconds) -> None:
        self.logger = logger
        self.ttl = ttl_seconds

    async def get_if_fresh(self, city: str) -> Optional[CacheHit]:
        now = int(time())
        min_ts = now - self.ttl

        cached = await self.logger.get_fresh_cache(city, min_ts)
        if not cached:
            return None

        return CacheHit(
            payload=cached["payload"],
            timestamp=cached["timestamp"],
            file_path=cached["file_path"],
        )

    async def set(self, city: str, timestamp: int, payload: Dict[str, Any], file_path: str) -> None:
        await self.logger.upsert_cache(city, timestamp, payload, file_path)

    async def purge(self) -> None:
        now = int(time())
        min_ts = now - self.ttl
        await self.logger.purge_expired_cache(min_ts)
