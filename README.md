# Weather API (FastAPI)

Async weather API that fetches data from OpenWeatherMap, caches results with a 5‑minute TTL, stores raw responses in local S3‑style storage, logs events in SQLite, supports multi‑city queries, optional 3‑day forecast, and includes rate limiting.

---

## 🚀 Features

- **GET /weather** supports:
  - `city=Kyiv` — single city
  - `cities=Kyiv,Lviv,Odesa` — multiple cities
  - `forecast_days=3` — optional 3‑day aggregated forecast  
- **Async upstream calls** via `httpx.AsyncClient`
- **Local S3‑equivalent storage**  
  Saves raw JSON to:  
  ```
  data/{city}_{timestamp}.json
  ```
- **Local DynamoDB‑equivalent logging**  
  SQLite table `weather_events`
- **Cloud‑ready TTL cache**  
  SQLite table `weather_cache` with atomic upsert + timestamp index
- **Rate limiting**  
  Sliding window per client IP
- **Dockerized** (Dockerfile + docker-compose)
- **Test suite** with `pytest` + `respx` mocking OpenWeather

---

## 📦 Quickstart

### 1. Create environment file
```
cp .env.example .env
```

Set your `OPENWEATHER_API_KEY` in `.env`.

### 2. Run the service
```
docker compose up --build
```

### 3. Open API documentation
- Swagger UI: http://localhost:8000/docs  
- ReDoc: http://localhost:8000/redoc

---

## 🌤 API Usage Examples

### Single city
```
GET /weather?city=Kyiv
```

### Single city + 3‑day forecast
```
GET /weather?city=Kyiv&forecast_days=3
```

### Multiple cities
```
GET /weather?cities=Kyiv,Lviv,Odesa
```

### Multiple cities + 3‑day forecast
```
GET /weather?cities=Kyiv,Lviv&forecast_days=3
```

---

## ⏳ Rate Limiting

Configured via environment variables:

- `RATE_LIMIT_REQUESTS` (default: 60)
- `RATE_LIMIT_WINDOW_SECONDS` (default: 60)

If exceeded, the API returns:

```
HTTP 429 Too Many Requests
Retry-After: <seconds>
```

---

## 🗄 Data & Storage

### Raw responses
Stored in:
```
./data/
```

### SQLite database
File:
```
./events.db
```

Contains tables:

- `weather_events` — event logs  
- `weather_cache` — TTL cache with timestamp index  

Both paths are mounted as volumes in Docker.

---

## 🧪 Tests

Run all tests:

```
pytest -q
```

Includes:

- endpoint tests  
- multi‑city and forecast tests  
- caching logic  
- rate limiting  
- upstream mocks using `respx`

---

## ☁️ Cloud Migration Notes

The architecture is layered so infrastructure can be swapped without touching business logic:

- `LocalStorage` → S3 Bucket API client  
- `EventLogger` → DynamoDB tables (events + cache)  
- `CacheService` → Redis or DynamoDB TTL  
- Rate limiting → API Gateway usage plans or Redis‑based limiter  

This makes the service cloud‑ready with minimal changes.

---

## 📁 Project Structure (for reference)

```
app/
  clients/
  middleware/
  services/
  models.py
  main.py
data/
events.db
Dockerfile
docker-compose.yml
```

---

Enjoy! 🚀
