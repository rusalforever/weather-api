import asyncio
from typing import List

from app.clients.openweather import OpenWeatherClient
from app.services.cache import CacheService
from app.services.storage import LocalStorage
from app.services.logger import EventLogger
from app.services.forecast import aggregate_3day_forecast
from app.models import WeatherResponse, WeatherEvent


class WeatherService:
    def __init__(
        self,
        client: OpenWeatherClient,
        storage: LocalStorage,
        cache: CacheService,
        logger: EventLogger,
    ) -> None:
        self.client = client
        self.storage = storage
        self.cache = cache
        self.logger = logger

    async def get_weather(self, city: str, forecast_days: int = 0) -> WeatherResponse:
        cached = await self.cache.get_if_fresh(city)
        if cached:
            resp = self._normalize(city, cached.payload, cached.timestamp)
            if forecast_days == 3:
                fc_payload = await self.client.fetch_forecast(city)
                resp.forecast = aggregate_3day_forecast(fc_payload)
            return resp

        payload = await self.client.fetch_current(city)
        stored = await self.storage.save(city, payload)

        await self.logger.log_event(
            WeatherEvent(city=city, timestamp=stored.timestamp, file_path=stored.path)
        )
        await self.cache.set(city, stored.timestamp, payload, stored.path)

        resp = self._normalize(city, payload, stored.timestamp)
        if forecast_days == 3:
            fc_payload = await self.client.fetch_forecast(city)
            resp.forecast = aggregate_3day_forecast(fc_payload)

        return resp

    async def get_multi_weather(
        self, cities: List[str], forecast_days: int = 0
    ) -> List[WeatherResponse]:
        tasks = [
            self.get_weather(city=c.strip(), forecast_days=forecast_days)
            for c in cities
            if c.strip()
        ]
        return await asyncio.gather(*tasks)

    def _normalize(self, city: str, payload: dict, ts: int) -> WeatherResponse:
        main = payload.get("main", {}) or {}
        wind = payload.get("wind", {}) or {}
        weather0 = (payload.get("weather") or [{}])[0] or {}

        return WeatherResponse(
            city=city,
            timestamp=ts,
            temperature_c=float(main.get("temp")),
            feels_like_c=float(main.get("feels_like")),
            humidity_pct=int(main.get("humidity")),
            pressure_hpa=int(main.get("pressure")),
            wind_speed_mps=float(wind.get("speed", 0.0)),
            description=str(weather0.get("description", "")),
            raw=payload,
            forecast=None,
        )
