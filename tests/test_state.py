"""Тесты состояния генератора."""

from datetime import datetime
from pathlib import Path

import pytest

from generator.models import TZ
from generator.state import (
    StateError,
    load_or_create_state,
    mark_history_sent,
    reserve_live_ids,
)

NOW = datetime(2026, 12, 25, 12, tzinfo=TZ)


def test_creates_new_state(tmp_path: Path) -> None:
    path = tmp_path / "state" / "generator.json"
    state = load_or_create_state(path, now=NOW)
    assert state.history_sent is False
    assert state.live_id_next == 2**63
    assert load_or_create_state(path) == state


def test_anchor_is_not_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "generator.json"
    load_or_create_state(path, now=NOW)
    later = datetime(2027, 1, 1, tzinfo=TZ)
    assert load_or_create_state(path, now=later).history_anchor == NOW


def test_reserved_blocks_do_not_overlap(tmp_path: Path) -> None:
    path = tmp_path / "generator.json"
    state = load_or_create_state(path, now=NOW)
    first, _ = reserve_live_ids(path, state, 10)
    # Имитируем падение: состояние заново читается с диска
    restored = load_or_create_state(path)
    assert restored.live_id_next == first.stop
    second, _ = reserve_live_ids(path, restored, 10)
    assert second.start == first.stop


def test_history_flag_is_saved(tmp_path: Path) -> None:
    path = tmp_path / "generator.json"
    mark_history_sent(path, load_or_create_state(path, now=NOW))
    assert load_or_create_state(path).history_sent is True


@pytest.mark.parametrize(
    "content",
    [
        "{broken",
        '{"history_anchor": "2026-12-25T12:00:00+10:00", "history_sent": false}',
        (
            '{"history_anchor": "2026-12-25T12:00:00+10:00",'
            ' "history_sent": false, "live_id_next": 1}'
        ),
    ],
)
def test_invalid_file_raises(tmp_path: Path, content: str) -> None:
    path = tmp_path / "generator.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(StateError):
        load_or_create_state(path)
    assert path.read_text(encoding="utf-8") == content
