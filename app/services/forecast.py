from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, Any, List
from app.models import ForecastDay


def aggregate_3day_forecast(payload: Dict[str, Any]) -> List[ForecastDay]:
    """
    OpenWeather /forecast returns 3-hour steps for ~5 days.
    We aggregate into daily min/max and most common description, first 3 days.
    """
    items = payload.get("list") or []
    by_date = defaultdict(list)

    for it in items:
        dt = it.get("dt")
        if not dt:
            continue
        date_str = datetime.fromtimestamp(dt, tz=timezone.utc).strftime("%Y-%m-%d")
        by_date[date_str].append(it)

    days: List[ForecastDay] = []
    for date_str in sorted(by_date.keys())[:3]:
        chunk = by_date[date_str]
        temps = [c.get("main", {}).get("temp") for c in chunk if c.get("main")]
        temps = [t for t in temps if t is not None]
        if not temps:
            continue

        descs = [
            (c.get("weather") or [{}])[0].get("description", "")
            for c in chunk
        ]
        desc = max(set(descs), key=descs.count) if descs else ""

        days.append(
            ForecastDay(
                date=date_str,
                temp_min_c=float(min(temps)),
                temp_max_c=float(max(temps)),
                description=str(desc),
            )
        )

    return days
