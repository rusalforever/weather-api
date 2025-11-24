import pytest
from time import time
from app.services.storage import LocalStorage
from app.services.cache import CacheService

@pytest.mark.asyncio
async def test_cache_hit(tmp_path):
    storage = LocalStorage(data_dir=str(tmp_path))
    cache = CacheService(storage=storage, ttl_seconds=300)

    city = "Kyiv"
    payload = {"main": {"temp": 1, "feels_like": 1, "humidity": 1, "pressure": 1}, "wind": {"speed": 1}}
    stored = await storage.save(city, payload)

    hit = await cache.get_if_fresh(city)
    assert hit is not None
    assert hit.stored.path == stored.path

@pytest.mark.asyncio
async def test_cache_expired(tmp_path, monkeypatch):
    storage = LocalStorage(data_dir=str(tmp_path))
    cache = CacheService(storage=storage, ttl_seconds=1)

    city = "Kyiv"
    payload = {"main": {"temp": 1, "feels_like": 1, "humidity": 1, "pressure": 1}, "wind": {"speed": 1}}
    stored = await storage.save(city, payload)

    # pretend time passed
    monkeypatch.setattr("app.services.cache.time", lambda: stored.timestamp + 10)

    hit = await cache.get_if_fresh(city)
    assert hit is None
