from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class ForecastDay(BaseModel):
    date: str
    temp_min_c: float
    temp_max_c: float
    description: str


class WeatherResponse(BaseModel):
    city: str
    timestamp: int
    temperature_c: float = Field(..., description="Temperature in Celsius")
    feels_like_c: float
    humidity_pct: int
    pressure_hpa: int
    wind_speed_mps: float
    description: str
    raw: Dict[str, Any]
    forecast: Optional[List[ForecastDay]] = None


class MultiCityWeatherResponse(BaseModel):
    results: List[WeatherResponse]


class WeatherEvent(BaseModel):
    city: str
    timestamp: int
    file_path: str


class ErrorResponse(BaseModel):
    detail: str
    upstream_status: Optional[int] = None
