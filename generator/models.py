"""Модели данных генератора."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Vladivostok")


class EventType(StrEnum):
    """Тип события жизненного цикла брони."""

    CREATED = "created"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


def _require_tz(value: datetime, field: str) -> None:
    """Проверяет, что время задано в поясе Владивостока."""
    if value.tzinfo != TZ:
        raise ValueError(f"{field}: ожидается часовой пояс {TZ.key}")


@dataclass(frozen=True)
class User:
    """Строка справочника пользователей."""

    user_id: int
    name: str
    city: str
    segment: str
    registered_at: datetime

    def __post_init__(self) -> None:
        _require_tz(self.registered_at, "registered_at")

    def to_dict(self) -> dict[str, int | str]:
        """Возвращает словарь, готовый для JSON."""
        return {
            "user_id": self.user_id,
            "name": self.name,
            "city": self.city,
            "segment": self.segment,
            "registered_at": self.registered_at.isoformat(),
        }


@dataclass(frozen=True)
class Resource:
    """Строка справочника ресурсов."""

    resource_id: int
    name: str
    resource_type: str
    city: str
    price_per_hour: Decimal

    def to_dict(self) -> dict[str, int | str]:
        """Возвращает словарь, готовый для JSON."""
        return {
            "resource_id": self.resource_id,
            "name": self.name,
            "resource_type": self.resource_type,
            "city": self.city,
            "price_per_hour": f"{self.price_per_hour:.2f}",
        }


@dataclass(frozen=True)
class BookingEvent:
    """Событие жизненного цикла брони."""

    booking_id: int
    event_type: EventType
    event_time: datetime
    start_time: datetime
    user_id: int
    resource_id: int
    duration_h: int
    price: Decimal

    def __post_init__(self) -> None:
        _require_tz(self.event_time, "event_time")
        _require_tz(self.start_time, "start_time")

    def to_dict(self) -> dict[str, int | str]:
        """Возвращает словарь, готовый для JSON."""
        return {
            "booking_id": self.booking_id,
            "event_type": self.event_type.value,
            "event_time": self.event_time.isoformat(),
            "start_time": self.start_time.isoformat(),
            "user_id": self.user_id,
            "resource_id": self.resource_id,
            "duration_h": self.duration_h,
            "price": f"{self.price:.2f}",
        }
