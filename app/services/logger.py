import json
import aiosqlite
from typing import Optional, Dict, Any
from app.config import settings
from app.models import WeatherEvent


CREATE_EVENTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS weather_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    timestamp INTEGER NOT NULL,
    file_path TEXT NOT NULL
);
"""

CREATE_CACHE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS weather_cache (
    city TEXT PRIMARY KEY,
    timestamp INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    file_path TEXT NOT NULL
);
"""

CREATE_CACHE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_weather_cache_timestamp
ON weather_cache(timestamp);
"""

INSERT_EVENT_SQL = """
INSERT INTO weather_events(city, timestamp, file_path)
VALUES(?, ?, ?);
"""

UPSERT_CACHE_SQL = """
INSERT INTO weather_cache(city, timestamp, payload_json, file_path)
VALUES(?, ?, ?, ?)
ON CONFLICT(city) DO UPDATE SET
    timestamp=excluded.timestamp,
    payload_json=excluded.payload_json,
    file_path=excluded.file_path;
"""

SELECT_FRESH_CACHE_SQL = """
SELECT city, timestamp, payload_json, file_path
FROM weather_cache
WHERE city=? AND timestamp >= ?;
"""

DELETE_EXPIRED_CACHE_SQL = """
DELETE FROM weather_cache
WHERE timestamp < ?;
"""


class EventLogger:
    """
    Local equivalent of DynamoDB for events + cache.
    """

    def __init__(self, db_path: str = settings.db_path) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(CREATE_EVENTS_TABLE_SQL)
            await db.execute(CREATE_CACHE_TABLE_SQL)
            await db.execute(CREATE_CACHE_INDEX_SQL)
            await db.commit()

    async def log_event(self, event: WeatherEvent) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(INSERT_EVENT_SQL, (event.city, event.timestamp, event.file_path))
            await db.commit()

    async def upsert_cache(self, city: str, timestamp: int, payload: Dict[str, Any], file_path: str) -> None:
        payload_json = json.dumps(payload, ensure_ascii=False)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(UPSERT_CACHE_SQL, (city, timestamp, payload_json, file_path))
            await db.commit()

    async def get_fresh_cache(self, city: str, min_timestamp: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(SELECT_FRESH_CACHE_SQL, (city, min_timestamp)) as cur:
                row = await cur.fetchone()

        if not row:
            return None

        _, ts, payload_json, file_path = row
        return {
            "city": city,
            "timestamp": ts,
            "payload": json.loads(payload_json),
            "file_path": file_path,
        }

    async def purge_expired_cache(self, min_timestamp: int) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(DELETE_EXPIRED_CACHE_SQL, (min_timestamp,))
            await db.commit()
