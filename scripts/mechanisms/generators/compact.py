"""Компактный кодировщик: по одному биту-фрагменту на слово.

Битовый кодировщик (`encoder.py`) показывает устройство: каждое слово — один
выбор «из двух», поэтому на фразу уходят сотни слов. Здесь — честный предел:
алфавит из 2^k самых частых слов рукописи, k бит на слово.

Это не модель языка: сжимает текст не лучше, чем base-1024 по словарю
(≈10 бит на слово при k=10), зато обратимо и показывает, сколько слов нужно,
чтобы перенести N байт.
"""

from __future__ import annotations

from scripts.mechanisms.generators import encoder as E

BITS = 10
"""10 бит на слово: 1 024 самых частых слова рукописи."""


def alphabet(model: E.Model, bits: int = BITS) -> list[str]:
    """`bits` самых частых слов рукописи (стабильный порядок: частота, слово)."""
    freq = [
        (model.words.cum[i + 1] - model.words.cum[i], w)
        for i, w in enumerate(model.words.symbols)
    ]
    freq.sort(key=lambda x: (-x[0], x[1]))
    return [w for _, w in freq[: 1 << bits]]


def encode(text: str, model: E.Model, bits: int = BITS) -> str:
    """Текст → слова; каждое слово — `bits` бит."""
    raw = text.encode("utf-8")
    data = len(raw).to_bytes(4, "big") + raw
    stream = "".join(f"{b:08b}" for b in data)
    words = alphabet(model, bits)
    pad = (-len(stream)) % bits
    stream += "0" * pad
    return " ".join(
        words[int(stream[i : i + bits], 2)] for i in range(0, len(stream), bits)
    )


def decode(stream: str, model: E.Model, bits: int = BITS) -> bytes:
    """Слова → текст (длина в первых 4 байтах)."""
    index = {w: i for i, w in enumerate(alphabet(model, bits))}
    bits_text = "".join(f"{index[w]:0{bits}b}" for w in stream.split())
    size = int(bits_text[:32], 2)
    body = bits_text[32 : 32 + 8 * size]
    raw = bytes(int(body[i : i + 8], 2) for i in range(0, len(body), 8))
    return raw


def roundtrip(text: str, model: E.Model | None = None, bits: int = BITS) -> bool:
    """Проверка «кодировать → раскодировать» без потерь."""
    m = model or E.load()
    return decode(encode(text, m, bits), m, bits).decode("utf-8") == text


def ratio(
    text: str, model: E.Model | None = None, bits: int = BITS
) -> dict[str, float]:
    """Сколько слов на символ и бит на слово."""
    m = model or E.load()
    words = len(encode(text, m, bits).split())
    return {
        "chars": len(text),
        "words": words,
        "bits_per_word": float(bits),
        "bits_per_char": bits * words / max(1, len(text)),
    }
