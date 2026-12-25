"""Тесты аномалий."""

from datetime import UTC, datetime, timedelta

import pytest

from generator.anomalies import AnomalyKind, booking_anomaly, is_cancel_spike
from generator.models import TZ

HOUR = datetime(2026, 1, 1, 13, tzinfo=TZ)


def test_same_input_gives_same_result() -> None:
    first = [booking_anomaly(42, i, 0.5) for i in range(100)]
    # Обратный порядок вызовов не должен влиять на решения
    second = [booking_anomaly(42, i, 0.5) for i in reversed(range(100))]
    assert first == list(reversed(second))


def test_half_rate_gives_mixed_results() -> None:
    results = {booking_anomaly(42, i, 0.5) for i in range(100)}
    assert None in results
    assert results - {None}


def test_zero_rate_gives_no_anomalies() -> None:
    assert all(booking_anomaly(42, i, 0) is None for i in range(100))
    assert not any(
        is_cancel_spike(HOUR + timedelta(hours=i), 42, 0) for i in range(100)
    )


def test_full_rate_always_gives_anomaly() -> None:
    results = [booking_anomaly(42, i, 1) for i in range(100)]
    assert all(isinstance(result, AnomalyKind) for result in results)
    assert all(is_cancel_spike(HOUR + timedelta(hours=i), 42, 1) for i in range(100))


def test_cancel_spike_is_stable_within_hour_and_zone() -> None:
    for i in range(100):
        hour = HOUR + timedelta(hours=i)
        expected = is_cancel_spike(hour, 42, 0.5)
        later = hour + timedelta(minutes=59, seconds=59)
        assert is_cancel_spike(later, 42, 0.5) == expected
        assert is_cancel_spike(hour.astimezone(UTC), 42, 0.5) == expected


@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan")])
def test_wrong_rate_raises(rate: float) -> None:
    with pytest.raises(ValueError):
        booking_anomaly(42, 1, rate)
    with pytest.raises(ValueError):
        is_cancel_spike(HOUR, 42, rate)


def test_naive_time_raises() -> None:
    with pytest.raises(ValueError):
        is_cancel_spike(datetime(2026, 1, 1, 13), 42, 0.5)
