"""Короткий код: фраза в 4–6 настоящих слов рукописи.

Текст укладывается в алфавит a–z и пробел (28 знаков с концевым), затем
читается как число в системе счисления из всех 8 046 слов рукописи: каждое
слово — одна «цифра». Слово даёт ~13 бит, поэтому 13 знаков — 6 слов.

Ограничение: только строчные латинские буквы и пробел; регистр и пунктуация
не сохраняются. Слова при этом настоящие — из словаря рукописи.
"""

from __future__ import annotations

import collections
import re

from scripts.lib.out import corpus

ALPHABET = "abcdefghijklmnopqrstuvwxyz "
BASE = len(ALPHABET) + 1  # 28


def vocabulary() -> list[str]:
    """Все слова рукописи в стабильном порядке: частота, слово."""
    freq = collections.Counter(corpus.manuscript())
    return [w for w, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))]


def normalize(text: str) -> str:
    return re.sub(r"[^a-z ]", "", text.lower()).strip()


def encode(text: str) -> list[str]:
    text = normalize(text)
    if not re.fullmatch(r"[a-z ]*", text):
        raise ValueError("только строчные латинские буквы и пробел")
    value = 0
    for ch in text:
        value = value * BASE + ALPHABET.index(ch)
    value = value * BASE + len(ALPHABET)
    vocab = vocabulary()
    n = len(vocab)
    digits = []
    while value:
        value, d = divmod(value, n)
        digits.append(d)
    return [vocab[d] for d in reversed(digits)]


def decode(words: list[str]) -> str:
    vocab = vocabulary()
    index = {w: i for i, w in enumerate(vocab)}
    value = 0
    for w in words:
        if w not in index:
            raise ValueError(f"{w!r} — не слово рукописи")
        value = value * len(vocab) + index[w]
    digits = []
    while value:
        value, d = divmod(value, BASE)
        digits.append(d)
    if not digits or digits[0] != len(ALPHABET):
        raise ValueError("нет концевого знака — поток не тот")
    return "".join(ALPHABET[d] for d in reversed(digits[1:]))


def roundtrip(text: str) -> bool:
    return decode(encode(text)) == normalize(text)
