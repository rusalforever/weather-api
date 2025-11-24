import httpx
from typing import Any, Dict
from app.config import settings


class OpenWeatherError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class OpenWeatherClient:
    def __init__(self) -> None:
        self._base_url = settings.openweather_base_url
        self._forecast_url = settings.openweather_forecast_url
        self._api_key = settings.openweather_api_key
        self._timeout = settings.http_timeout_seconds

    async def fetch_current(self, city: str) -> Dict[str, Any]:
        return await self._get(self._base_url, city)

    async def fetch_forecast(self, city: str) -> Dict[str, Any]:
        return await self._get(self._forecast_url, city)

    async def _get(self, url: str, city: str) -> Dict[str, Any]:
        params = {
            "q": city,
            "appid": self._api_key,
            "units": "metric",
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                resp = await client.get(url, params=params)
            except httpx.RequestError as e:
                raise OpenWeatherError(f"Upstream request failed: {e}") from e

        if resp.status_code == 404:
            raise OpenWeatherError("City not found", status_code=404)
        if resp.status_code >= 400:
            raise OpenWeatherError(
                f"Upstream error: {resp.text}",
                status_code=resp.status_code,
            )

        return resp.json()
