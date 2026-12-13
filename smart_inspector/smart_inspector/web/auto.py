"""The daily check the app starts by itself."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

HOURS = tuple(range(24))
DEFAULT_HOUR = 3
WINDOW = timedelta(hours=3)  # a check not started within this time waits for the next day


def normalize(raw: Any) -> dict[str, Any]:
    """The setting as stored. Never set: on."""
    raw = raw if isinstance(raw, dict) else {}
    hour = raw.get("hour")
    return {"on": raw.get("on", True) is True, "hour": hour if type(hour) is int and hour in HOURS else DEFAULT_HOUR}


def slot(auto: dict[str, Any], now: datetime) -> datetime:
    """Start of the latest daily slot."""
    start = now.replace(hour=auto["hour"], minute=0, second=0, microsecond=0)
    return start if start <= now else start - timedelta(days=1)


def due(auto: dict[str, Any], now: datetime, newest: str | None, tried: datetime | None) -> datetime | None:
    """The slot a check is due for, or None. newest: id of the newest report. tried: slot of the last start."""
    if not auto["on"]:
        return None
    start = slot(auto, now)
    if now - start >= WINDOW or tried == start:
        return None
    if newest and newest >= start.strftime("%Y%m%d-%H%M%S"):
        return None
    return start


def ahead(auto: dict[str, Any], now: datetime, hours: tuple[int, int]) -> bool:
    """The check of this night starts later within the given hours."""
    return auto["on"] and hours[0] <= now.hour < auto["hour"] < hours[1]
