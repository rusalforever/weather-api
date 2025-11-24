import os
import json
import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict
from app.config import settings


@dataclass
class StoredFile:
    path: str
    timestamp: int


class LocalStorage:
    """
    Local equivalent of S3.
    Each raw upstream response is saved to data/{city}_{timestamp}.json
    """

    def __init__(self, data_dir: str = settings.data_dir) -> None:
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    async def save(self, city: str, payload: Dict[str, Any]) -> StoredFile:
        ts = int(datetime.now(tz=timezone.utc).timestamp())
        safe_city = city.strip().replace(" ", "_")
        filename = f"{safe_city}_{ts}.json"
        path = os.path.join(self.data_dir, filename)

        await asyncio.to_thread(self._write_json, path, payload)
        return StoredFile(path=path, timestamp=ts)

    def _write_json(self, path: str, payload: Dict[str, Any]) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
