"""Персистентное состояние генератора."""

import json
import os
import tempfile
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from generator.models import TZ

LIVE_ID_START = 2**63
LIVE_ID_LIMIT = 2**64


class StateError(ValueError):
    """Файл состояния повреждён или содержит неверные данные."""


@dataclass(frozen=True)
class GeneratorState:
    """Состояние, которое переживает перезапуск."""

    history_anchor: datetime
    history_sent: bool
    live_id_next: int


def _parse_state(text: str) -> GeneratorState:
    """Разбирает и проверяет JSON состояния."""
    try:
        data = json.loads(text)
        anchor = datetime.fromisoformat(data["history_anchor"])
        sent = data["history_sent"]
        next_id = data["live_id_next"]
    except (ValueError, KeyError, TypeError) as error:
        raise StateError(f"не удалось разобрать состояние: {error!r}") from error

    # fromisoformat даёт смещение, а не ZoneInfo, поэтому сравниваем смещения
    if anchor.tzinfo is None or anchor.utcoffset() != anchor.astimezone(TZ).utcoffset():
        raise StateError("history_anchor: нужно время в Asia/Vladivostok")
    if type(sent) is not bool:
        raise StateError("history_sent: нужно true или false")
    if type(next_id) is not int or not LIVE_ID_START <= next_id <= LIVE_ID_LIMIT:
        raise StateError("live_id_next: нужно целое от 2**63 до 2**64")

    return GeneratorState(anchor.astimezone(TZ), sent, next_id)


def save_state(path: Path, state: GeneratorState) -> None:
    """Атомарно записывает состояние на диск."""
    data = {
        "history_anchor": state.history_anchor.isoformat(),
        "history_sent": state.history_sent,
        "live_id_next": state.live_id_next,
    }
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load_or_create_state(path: Path, *, now: datetime | None = None) -> GeneratorState:
    """Читает состояние, а при отсутствии файла создаёт новое."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        anchor = datetime.now(TZ) if now is None else now
        if anchor.tzinfo != TZ:
            raise StateError("now: нужно время в Asia/Vladivostok") from None
        state = GeneratorState(anchor, False, LIVE_ID_START)
        path.parent.mkdir(parents=True, exist_ok=True)
        save_state(path, state)
        return state
    except UnicodeDecodeError as error:
        raise StateError("файл состояния не в UTF-8") from error
    return _parse_state(text)


def reserve_live_ids(
    path: Path, state: GeneratorState, block_size: int = 10_000
) -> tuple[range, GeneratorState]:
    """Резервирует блок live-номеров и сохраняет это до выдачи."""
    if block_size <= 0:
        raise ValueError("block_size должен быть > 0")
    base = state.live_id_next
    end = base + block_size
    if base < LIVE_ID_START or end > LIVE_ID_LIMIT:
        raise StateError("блок выходит за пределы live-номеров")
    new_state = replace(state, live_id_next=end)
    save_state(path, new_state)
    return range(base, end), new_state


def mark_history_sent(path: Path, state: GeneratorState) -> GeneratorState:
    """Отмечает, что вся история подтверждена брокером."""
    new_state = replace(state, history_sent=True)
    save_state(path, new_state)
    return new_state
