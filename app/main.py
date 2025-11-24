from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from app.middleware.rate_limit import RateLimitMiddleware
from app.clients.openweather import OpenWeatherClient, OpenWeatherError
from app.services.storage import LocalStorage
from app.services.cache import CacheService
from app.services.logger import EventLogger
from app.services.weather import WeatherService
from app.models import WeatherResponse, MultiCityWeatherResponse, ErrorResponse


# --- Singletons / "poor-man DI" ---
storage = LocalStorage()
logger = EventLogger()
client = OpenWeatherClient()
cache = CacheService(logger=logger)
service = WeatherService(client=client, storage=storage, cache=cache, logger=logger)


async def _purge_cache_loop() -> None:
    """
    Background maintenance loop to keep SQLite cache small.
    Local equivalent of DynamoDB TTL / Redis eviction.
    """
    while True:
        try:
            await cache.purge()
        except Exception:
            # don't crash service on maintenance failure
            pass
        await asyncio.sleep(300)  # every 5 minutes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    await logger.init()

    purge_task = asyncio.create_task(_purge_cache_loop())

    yield  # app is running

    # --- Shutdown ---
    purge_task.cancel()
    try:
        await purge_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Weather API",
    version="1.3.0",
    description=(
        "Async weather service with caching, local cloud-style storage/logging, "
        "rate limiting, multi-city support, and optional 3-day forecast."
    ),
    lifespan=lifespan,
)

app.add_middleware(RateLimitMiddleware)


@app.get(
    "/weather",
    response_model=WeatherResponse | MultiCityWeatherResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Get current weather (single or multiple cities) and optional 3-day forecast",
)
async def get_weather(
    city: Optional[str] = Query(
        None,
        min_length=1,
        description="Single city, e.g. Kyiv",
    ),
    cities: Optional[str] = Query(
        None,
        description="Comma-separated cities, e.g. Kyiv,Lviv,Odesa",
    ),
    forecast_days: int = Query(
        0,
        enum=[0, 3],
        description="0 = no forecast, 3 = include 3-day aggregated forecast.",
        example=3,
    ),
):
    # validate forecast_days
    if forecast_days not in (0, 3):
        raise HTTPException(status_code=400, detail="forecast_days must be 0 or 3")

    # validate city vs cities
    if city and cities:
        raise HTTPException(status_code=400, detail="Use either city or cities, not both")

    if not city and not cities:
        raise HTTPException(status_code=400, detail="city or cities is required")

    try:
        if cities:
            city_list: List[str] = [c.strip() for c in cities.split(",") if c.strip()]
            if not city_list:
                raise HTTPException(status_code=400, detail="cities must not be empty")

            results = await service.get_multi_weather(
                city_list, forecast_days=forecast_days
            )
            return MultiCityWeatherResponse(results=results)

        # single city
        return await service.get_weather(city, forecast_days=forecast_days)

    except OpenWeatherError as e:
        if e.status_code == 404:
            raise HTTPException(status_code=404, detail="City not found")
        raise HTTPException(status_code=502, detail="Upstream weather provider error")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


@app.exception_handler(HTTPException)
async def http_exception_handler(_, exc: HTTPException):
    model = ErrorResponse(detail=str(exc.detail), upstream_status=None)
    return JSONResponse(status_code=exc.status_code, content=model.model_dump())
