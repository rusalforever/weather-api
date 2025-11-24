import pytest
from httpx import AsyncClient
import respx
from fastapi import status

from app.main import app
from app.config import settings


@pytest.mark.asyncio
@respx.mock
async def test_weather_ok(tmp_path, monkeypatch):
    # isolate storage
    monkeypatch.setattr(settings, "data_dir", str(tmp_path))
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "events.db"))

    route = respx.get(settings.openweather_base_url).mock(
        return_value=respx.Response(
            200,
            json={
                "main": {"temp": 10, "feels_like": 8, "humidity": 70, "pressure": 1000},
                "wind": {"speed": 3.1},
                "weather": [{"description": "cloudy"}],
            },
        )
    )

    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.get("/weather", params={"city": "Kyiv"})
    assert r.status_code == 200
    data = r.json()
    assert data["city"] == "Kyiv"
    assert data["temperature_c"] == 10.0
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_weather_city_not_found(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", str(tmp_path))
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "events.db"))

    respx.get(settings.openweather_base_url).mock(
        return_value=respx.Response(404, json={"message": "city not found"})
    )

    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.get("/weather", params={"city": "NoSuchCity"})
    assert r.status_code == status.HTTP_404_NOT_FOUND
