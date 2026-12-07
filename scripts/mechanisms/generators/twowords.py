"""Сверхкороткий код: фраза в два-три слова рукописи.

Обычный кодировщик тратит 10 бит на слово, поэтому «hello voynich» — 16 слов.
Здесь текст сначала укладывается в компактный алфавит (a–z и пробел, 28 знаков
вместе с концевым), а потом 6 бит на слог кладутся в слова из шести слогов:
2 слова = 72 бита = до 13 знаков, 3 слова = до 21 знака.

Ограничения: только строчные латинские буквы и пробел; регистр и пунктуация
не сохраняются. Это не модель рукописи — это предел «сколько текста влезает
в два слова».
"""

from __future__ import annotations

import re

from scripts.lib.out import corpus
import collections

ALPHABET = "abcdefghijklmnopqrstuvwxyz "
BASE = len(ALPHABET) + 1            # 28: буквы, пробел и конец строки
SYLLABLES = 6                       # слогов в слове
BITS_PER_SYMBOL = SYLLABLES * 6     # 36 бит на слово


def syllables() -> list[str]:
    """64 двухбуквенных слога рукописи, по частоте (тот же ключ, что в ноутбуке)."""
    words = corpus.manuscript()
    pairs = collections.Counter(a + b for w in words for a, b in zip(w, w[1:]))
    return [s for s, _ in pairs.most_common(64)]


def normalize(text: str) -> str:
    """Нижний регистр, без знаков: 2 слова вмещают только a–z и пробел."""
    return re.sub(r"[^a-z ]", "", text.lower()).strip()


def _to_int(text: str) -> int:
    if not re.fullmatch(r"[a-z ]+", text):
        raise ValueError("только строчные латинские буквы и пробел")
    value = 0
    for ch in text:
        value = value * BASE + ALPHABET.index(ch)
    return value * BASE + len(ALPHABET)  # концевой знак


def encode(text: str, words: int | None = None) -> list[str]:
    """Текст → список слов (2–3 при короткой фразе)."""
    text = normalize(text)
    value = _to_int(text)
    need = max(1, (value.bit_length() + BITS_PER_SYMBOL - 1) // BITS_PER_SYMBOL)
    count = words or max(1, need)
    bits = f"{value:0{count * BITS_PER_SYMBOL}b}"
    syl = syllables()
    out = []
    for i in range(count):
        chunk = bits[i * BITS_PER_SYMBOL:(i + 1) * BITS_PER_SYMBOL]
        out.append("".join(syl[int(chunk[j:j + 6], 2)] for j in range(0, 36, 6)))
    return out


def decode(words: list[str]) -> str:
    """Слова → текст (до концевого знака)."""
    syl = syllables()
    index = {s: i for i, s in enumerate(syl)}
    bits = "".join(f"{index[w[j:j + 2]]:06b}" for w in words for j in range(0, len(w), 2))
    value = int(bits, 2) if bits else 0
    digits = []
    while value:
        value, d = divmod(value, BASE)
        digits.append(d)
    if not digits or digits[0] != len(ALPHABET):
        raise ValueError("нет концевого знака — поток не тот")
    return "".join(ALPHABET[d] for d in reversed(digits[1:]))


def roundtrip(text: str) -> bool:
    return decode(encode(text)) == normalize(text)
