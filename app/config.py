from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True)

    openweather_api_key: str = Field(..., alias="OPENWEATHER_API_KEY")
    openweather_base_url: str = Field(
        "https://api.openweathermap.org/data/2.5/weather",
        alias="OPENWEATHER_BASE_URL",
    )
    openweather_forecast_url: str = Field(
        "https://api.openweathermap.org/data/2.5/forecast",
        alias="OPENWEATHER_FORECAST_URL",
    )

    cache_ttl_seconds: int = Field(300, alias="CACHE_TTL_SECONDS")
    data_dir: str = Field("./data", alias="DATA_DIR")
    db_path: str = Field("./events.db", alias="DB_PATH")
    http_timeout_seconds: float = Field(8.0, alias="HTTP_TIMEOUT_SECONDS")

    # rate limiting
    rate_limit_requests: int = Field(60, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(60, alias="RATE_LIMIT_WINDOW_SECONDS")


settings = Settings()
