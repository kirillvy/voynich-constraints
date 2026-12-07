"""Подпись на 1–2 слова: короткий текст в легальные слоговые слова рукописи.

Это не «текст»: здесь мы сознательно платим редкой длинной формой, как это и
бывает в подписях. Алфавит — 51 слог, ни один из которых не является началом
другого (тогда разбор обратно однозначен). 51 символ = 5,67 бита; буква a–z+
пробел (27 знаков) = 4,75 бита, т.е. 13 знаков укладываются в 11 слогов —
два слова. Обратимо.

    ./run -m scripts.mechanisms.generators.syllable_label "hello voynich"

Запись — results/mechanisms/generators/syllable_label.md.
"""
from __future__ import annotations

import csv
import math
import pathlib
import sys

from scripts.lib.out import device


def middle_units() -> set[str]:
    """Слоги из матрицы середины слова (`inner.tsv`)."""
    seen: set[str] = set()
    with pathlib.Path(device.path("device/syllables/inner.tsv")).open(encoding="utf-8") as fh:
        rows = csv.reader(fh, delimiter="\t")
        header = next(rows)[1:]
        for row in rows:
            counts = [int(x) for x in row[1:]]
            if any(counts):
                seen.add(row[0])
                seen.update(h for h, n in zip(header, counts) if n)
    return seen


def prefix_free(units: set[str]) -> list[str]:
    """Максимальный набор слогов без отношения «начало другого».

    Тогда разбор слова обратно однозначен: идём слева направо и берём самый
    длинный слог.
    """

    def build(prefix: str) -> dict:
        kids = [build(prefix + chr(97 + i)) for i in range(26)
                if any(u.startswith(prefix + chr(97 + i)) for u in units)]
        take_here = 1 if prefix in units else 0
        skip = sum(k["best"] for k in kids)
        return {"best": max(take_here, skip), "kids": kids,
                "here": take_here >= skip, "word": prefix}

    def collect(node: dict, out: list[str]) -> None:
        if node["word"] and node["here"]:
            out.append(node["word"])
            return
        for kid in node["kids"]:
            collect(kid, out)

    chosen: list[str] = []
    collect(build(""), chosen)
    return sorted(chosen)


def syllabary() -> list[str]:
    return prefix_free(middle_units())


def _digits(number: int, base: int) -> list[int]:
    out = []
    while True:
        out.append(number % base)
        number //= base
        if not number:
            return out


def _number(digits: list[int], base: int) -> int:
    number = 0
    for d in reversed(digits):
        number = number * base + d
    return number


def to_digits(text: str) -> list[int]:
    """Длина (одна цифра) + номер текста по основанию 27 в слоговой системе."""
    alphabet = "abcdefghijklmnopqrstuvwxyz" + " "
    units = syllabary()
    base = len(units)
    text = text.lower()
    bad = set(text) - set(alphabet)
    if bad:
        raise ValueError(f"только a-z и пробел; не подходит: {sorted(bad)}")
    payload = 0
    for ch in text:
        payload = payload * len(alphabet) + alphabet.index(ch)
    need = math.ceil(len(text) * math.log(len(alphabet), base)) if text else 0
    digits = _digits(payload, base)
    digits = [0] * max(0, need - len(digits)) + digits
    if len(text) >= base:
        raise ValueError("текст длиннее алфавита — длину в одну цифру не записать")
    return [len(text)] + digits


def from_digits(digits: list[int]) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz" + " "
    units = syllabary()
    base = len(units)
    length = digits[0]
    payload = _number(digits[1: 1 + math.ceil(length * math.log(len(alphabet), base))], base)
    chars = []
    for _ in range(length):
        payload, r = divmod(payload, len(alphabet))
        chars.append(alphabet[r])
    return "".join(reversed(chars))


def encode(text: str, max_letters: int = 14) -> list[str]:
    """Делит слоги на слова, не длиннее max_letters знаков (в рукописи до 14)."""
    units = syllabary()
    words: list[str] = []
    for digit in to_digits(text):
        unit = units[digit]
        if words and len(words[-1]) + len(unit) <= max_letters:
            words[-1] += unit
        else:
            words.append(unit)
    return words


def _parse(word: str, units: list[str]) -> list[int]:
    index = {u: i for i, u in enumerate(units)}
    digits = []
    i = 0
    while i < len(word):
        for size in (3, 2, 1):
            piece = word[i: i + size]
            if piece in index:
                digits.append(index[piece])
                i += size
                break
        else:
            raise ValueError(f"не слог: {word[i:]!r}")
    return digits


def decode(words: list[str]) -> str:
    units = syllabary()
    digits: list[int] = []
    for word in words:
        digits.extend(_parse(word, units))
    return from_digits(digits)


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    text = " ".join(argv) if argv else "hello voynich"
    words = encode(text)
    print(f"{text!r} → {len(words)} слов(а): {' '.join(words)}")
    print(f"обратно: {decode(words)!r}")


if __name__ == "__main__":
    main()
