"""Настройки генератора из переменных окружения."""

import math
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class ConfigError(ValueError):
    """Ошибка настроек генератора."""


@dataclass(frozen=True)
class Config:
    """Проверенные настройки генератора."""

    rabbitmq_host: str
    rabbitmq_port: int
    rabbitmq_user: str
    rabbitmq_password: str = field(repr=False)
    rabbitmq_queue: str
    interval_sec: float
    intensity: float
    seed: int
    history_days: int
    anomaly_rate: float
    log_level: str


def _non_empty(raw: str) -> str:
    if not raw.strip():
        raise ValueError
    return raw


def _port(raw: str) -> int:
    value = int(raw)
    if not 1 <= value <= 65535:
        raise ValueError
    return value


def _positive_float(raw: str) -> float:
    value = float(raw)
    if not math.isfinite(value) or value <= 0:
        raise ValueError
    return value


def _positive_int(raw: str) -> int:
    value = int(raw)
    if value <= 0:
        raise ValueError
    return value


def _rate(raw: str) -> float:
    value = float(raw)
    # Для nan и inf сравнение даёт False, отдельная проверка не нужна
    if not 0 <= value <= 1:
        raise ValueError
    return value


def _log_level(raw: str) -> str:
    value = raw.strip().upper()
    if value not in LOG_LEVELS:
        raise ValueError
    return value


def load_config(environ: Mapping[str, str] | None = None) -> Config:
    """Читает настройки и сообщает обо всех ошибках сразу."""
    env = os.environ if environ is None else environ
    errors: list[str] = []

    def read[T](name: str, parse: Callable[[str], T], stub: T, hint: str) -> T:
        if name not in env:
            errors.append(f"{name}: не задана")
            return stub
        try:
            return parse(env[name])
        except ValueError:
            # Значение в сообщение не включаем, чтобы не раскрыть секреты
            errors.append(f"{name}: {hint}")
            return stub

    config = Config(
        rabbitmq_host=read("RABBITMQ_HOST", _non_empty, "", "пустая строка"),
        rabbitmq_port=read("RABBITMQ_PORT", _port, 0, "нужно целое 1..65535"),
        rabbitmq_user=read("RABBITMQ_USER", _non_empty, "", "пустая строка"),
        rabbitmq_password=read("RABBITMQ_PASSWORD", _non_empty, "", "пустая строка"),
        rabbitmq_queue=read("RABBITMQ_QUEUE", _non_empty, "", "пустая строка"),
        interval_sec=read(
            "GENERATOR_INTERVAL_SEC", _positive_float, 0.0, "нужно число > 0"
        ),
        intensity=read("GENERATOR_INTENSITY", _positive_float, 0.0, "нужно число > 0"),
        seed=read("GENERATOR_SEED", int, 0, "нужно целое число"),
        history_days=read(
            "GENERATOR_HISTORY_DAYS", _positive_int, 0, "нужно целое > 0"
        ),
        anomaly_rate=read(
            "GENERATOR_ANOMALY_RATE", _rate, 0.0, "нужно число от 0 до 1"
        ),
        log_level=read(
            "LOG_LEVEL", _log_level, "", "нужно DEBUG, INFO, WARNING или ERROR"
        ),
    )
    if errors:
        raise ConfigError("; ".join(errors))
    return config
