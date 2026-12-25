"""Тесты сезонности."""

from datetime import UTC, datetime, timedelta
from statistics import mean

import pytest

from generator.models import TZ
from generator.patterns import (
    BASE_RATE_PER_HOUR,
    MIN_TREND,
    booking_rate_per_hour,
    day_factor,
    trend_factor,
    week_factor,
)

ANCHOR = datetime(2026, 1, 1, 13, tzinfo=TZ)


def test_day_is_busier_than_night() -> None:
    assert all(day_factor(hour) > 0 for hour in range(24))
    day = mean(day_factor(hour) for hour in range(9, 21))
    night = mean(day_factor(hour) for hour in range(6))
    assert day > 3 * night


def test_weekdays_are_busier_than_weekend() -> None:
    weekdays = mean(week_factor(day) for day in range(5))
    weekend = mean(week_factor(day) for day in (5, 6))
    assert weekdays > weekend


@pytest.mark.parametrize("value", [-1, 24])
def test_wrong_hour_raises(value: int) -> None:
    with pytest.raises(ValueError):
        day_factor(value)


@pytest.mark.parametrize("value", [-1, 7])
def test_wrong_weekday_raises(value: int) -> None:
    with pytest.raises(ValueError):
        week_factor(value)


def test_trend_grows_and_has_floor() -> None:
    later = ANCHOR + timedelta(days=10)
    assert trend_factor(later, ANCHOR) > trend_factor(ANCHOR, ANCHOR)
    assert trend_factor(ANCHOR - timedelta(days=1000), ANCHOR) == MIN_TREND


def test_rate_is_linear() -> None:
    one = booking_rate_per_hour(ANCHOR, intensity=1, anchor=ANCHOR)
    double = booking_rate_per_hour(ANCHOR, intensity=2, anchor=ANCHOR)
    half = booking_rate_per_hour(
        ANCHOR,
        intensity=1,
        anchor=ANCHOR,
        base_rate_per_hour=BASE_RATE_PER_HOUR / 2,
    )
    assert double == pytest.approx(2 * one)
    assert half == pytest.approx(one / 2)


def test_utc_time_is_converted() -> None:
    utc = datetime(2026, 1, 1, 3, tzinfo=UTC)
    rate = booking_rate_per_hour(utc, intensity=1, anchor=ANCHOR)
    # 03:00 UTC = 13:00 во Владивостоке, четверг, anchor совпадает с ts
    expected = BASE_RATE_PER_HOUR * day_factor(13) * week_factor(3)
    assert rate == pytest.approx(expected)


@pytest.mark.parametrize(
    ("intensity", "base"),
    [(0, 60), (-1, 60), (float("nan"), 60), (1, -1)],
)
def test_wrong_rate_arguments_raise(intensity: float, base: float) -> None:
    with pytest.raises(ValueError):
        booking_rate_per_hour(
            ANCHOR, intensity=intensity, anchor=ANCHOR, base_rate_per_hour=base
        )
