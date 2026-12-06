"""Ручки генератора на слогах: допустимые значения и `Config`."""
from __future__ import annotations

from dataclasses import dataclass

MODELS = ("decompositions", "vocabulary", "wheel", "learned")
CONTROLS = ("none", "shuffle", "uniform")
WEIGHTS = ("tokens", "types")
BUFFERS = ("(k)", "(t)")
START = "<н>"
END = "<к>"
VOWELS = "aeioy"


@dataclass(frozen=True)
class Config:
    """Все ручки генератора в одном месте."""
    model: str = "decompositions"
    order: int = 1
    length: tuple[int, int] = (2, 4)
    buffer: float = 0.75
    kt: float = 0.65
    control: str = "none"
    weights: str = "tokens"
    count: int = 30_000
    seed: int = 1

    def __post_init__(self):
        if self.model not in MODELS:
            raise ValueError(f"model: {self.model!r}, допустимо {MODELS}")
        if self.order not in (0, 1):
            raise ValueError(f"order: {self.order}, допустимо 0 или 1")
        lo, hi = self.length
        if not (1 <= lo <= hi):
            raise ValueError(f"length: {self.length}, нужно 1 <= lo <= hi")
        if not 0.0 <= self.buffer <= 1.0:
            raise ValueError(f"buffer: {self.buffer}, нужно 0..1")
        if not 0.0 <= self.kt <= 1.0:
            raise ValueError(f"kt: {self.kt}, нужно 0..1")
        if self.control not in CONTROLS:
            raise ValueError(f"control: {self.control!r}, допустимо {CONTROLS}")
        if self.weights not in WEIGHTS:
            raise ValueError(f"weights: {self.weights!r}, допустимо {WEIGHTS}")
        if self.count < 1:
            raise ValueError(f"count: {self.count}, нужно >= 1")
