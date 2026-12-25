"""Детерминированный выбор аномалий."""

import random
from datetime import datetime
from enum import StrEnum

from generator.models import TZ
from generator.rng import derive_seed


class AnomalyKind(StrEnum):
    """Тип аномалии отдельной брони."""

    LEAD_NEGATIVE = "lead_negative"
    INFLATED_PRICE = "inflated_price"
    OUT_OF_ORDER = "out_of_order"


def _require_rate(rate: float) -> None:
    """Проверяет долю; nan тоже не проходит сравнение."""
    if not 0 <= rate <= 1:
        raise ValueError("rate: нужно число от 0 до 1")


def booking_anomaly(seed: int, booking_id: int, rate: float) -> AnomalyKind | None:
    """Возвращает аномалию брони или None."""
    _require_rate(rate)
    rng = random.Random(derive_seed(seed, f"booking-anomaly:{booking_id}"))
    if rng.random() >= rate:
        return None
    kinds = tuple(AnomalyKind)
    return kinds[rng.randrange(len(kinds))]


def is_cancel_spike(hour_start: datetime, seed: int, rate: float) -> bool:
    """Решает, есть ли в этом часу всплеск отмен."""
    _require_rate(rate)
    if hour_start.utcoffset() is None:
        raise ValueError("hour_start: нужно время с часовым поясом")
    bucket = hour_start.astimezone(TZ).replace(minute=0, second=0, microsecond=0)
    rng = random.Random(derive_seed(seed, f"cancel-spike:{bucket.isoformat()}"))
    return rng.random() < rate
