"""Сезонность и интенсивность потока броней."""

import math
from datetime import datetime

from generator.models import TZ

BASE_RATE_PER_HOUR = 60.0
TREND_PER_DAY = 0.01
MIN_TREND = 0.1
SECONDS_PER_DAY = 86_400

# Индекс кортежа равен часу суток
DAY_PROFILE = (
    *(0.15, 0.10, 0.10, 0.10, 0.10, 0.15),  # 00-05: ночь
    *(0.30, 0.50, 0.80, 1.00, 1.20, 1.30),  # 06-11: утренний рост
    *(1.10, 1.20, 1.30, 1.20, 1.10, 1.20),  # 12-17: день
    *(1.30, 1.10, 0.90, 0.60, 0.40, 0.25),  # 18-23: спад
)
# Понедельник .. воскресенье
WEEK_PROFILE = (1.0, 1.0, 1.0, 1.0, 0.9, 0.45, 0.35)


def day_factor(hour: int) -> float:
    """Возвращает коэффициент часа суток."""
    if not 0 <= hour <= 23:
        raise ValueError("hour: нужно 0..23")
    return DAY_PROFILE[hour]


def week_factor(weekday: int) -> float:
    """Возвращает коэффициент дня недели (0 = понедельник)."""
    if not 0 <= weekday <= 6:
        raise ValueError("weekday: нужно 0..6")
    return WEEK_PROFILE[weekday]


def _require_aware(value: datetime, name: str) -> None:
    """Запрещает время без часового пояса."""
    if value.utcoffset() is None:
        raise ValueError(f"{name}: нужно время с часовым поясом")


def trend_factor(ts: datetime, anchor: datetime) -> float:
    """Линейный тренд относительно anchor."""
    _require_aware(ts, "ts")
    _require_aware(anchor, "anchor")
    days = (ts - anchor).total_seconds() / SECONDS_PER_DAY
    return max(MIN_TREND, 1.0 + TREND_PER_DAY * days)


def booking_rate_per_hour(
    ts: datetime,
    *,
    intensity: float,
    anchor: datetime,
    base_rate_per_hour: float = BASE_RATE_PER_HOUR,
) -> float:
    """Возвращает среднее число новых броней в час для момента ts."""
    if not math.isfinite(intensity) or intensity <= 0:
        raise ValueError("intensity: нужно число > 0")
    if not math.isfinite(base_rate_per_hour) or base_rate_per_hour < 0:
        raise ValueError("base_rate_per_hour: нужно число >= 0")
    _require_aware(ts, "ts")
    local = ts.astimezone(TZ)
    return (
        base_rate_per_hour
        * day_factor(local.hour)
        * week_factor(local.weekday())
        * trend_factor(local, anchor)
        * intensity
    )
