"""Детерминированные seed'ы для независимых потоков."""

import hashlib


def derive_seed(base_seed: int, stream: str) -> int:
    """Возвращает стабильный seed потока."""
    digest = hashlib.sha256(f"{base_seed}:{stream}".encode()).digest()
    return int.from_bytes(digest[:8], "big")
