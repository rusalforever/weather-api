import pytest
import respx
from httpx import AsyncClient

from app.main import app
from app.config import settings


@pytest.mark.asyncio
@respx.mock
async def test_multi_city_with_forecast(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", str(tmp_path))
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "events.db"))

    # current weather mock
    respx.get(settings.openweather_base_url).mock(
        return_value=respx.Response(
            200,
            json={
                "main": {"temp": 10, "feels_like": 8, "humidity": 70, "pressure": 1000},
                "wind": {"speed": 3.1},
                "weather": [{"description": "cloudy"}],
            },
        )
    )
    # forecast mock
    respx.get(settings.openweather_forecast_url).mock(
        return_value=respx.Response(
            200,
            json={"list": [
                {"dt": 1700000000, "main": {"temp": 5}, "weather": [{"description": "rain"}]},
                {"dt": 1700010800, "main": {"temp": 7}, "weather": [{"description": "rain"}]},
                {"dt": 1700086400, "main": {"temp": 3}, "weather": [{"description": "clear"}]},
            ]},
        )
    )

    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.get("/weather", params={"cities": "Kyiv,Lviv", "forecast_days": 3})

    assert r.status_code == 200
    data = r.json()
    assert len(data["results"]) == 2
    assert data["results"][0]["forecast"] is not None
