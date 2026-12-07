"""Таблицы слогового генератора: инвентарь и счётчики переходов.

Данные лежат рядом, в `data/*.tsv` — это снимок устройства, собранного из
рукописи. Ни корпуса, ни остального пакета здесь нет: только стандартная
библиотека и эти файлы.
"""

from __future__ import annotations

import collections
import csv
import pathlib

HERE = pathlib.Path(__file__).parent / "data"


def _rows(name: str):
    with (HERE / name).open(newline="", encoding="utf-8") as fh:
        yield from csv.DictReader(fh, delimiter="\t")


class Tables:
    """Пять счётчиков, по которым сэмплируется поток слов."""

    def __init__(self) -> None:
        self.first: collections.Counter[str] = collections.Counter()
        self.last: collections.Counter[str] = collections.Counter()
        self.inner: collections.Counter[tuple[str, str]] = collections.Counter()
        self.bound: collections.Counter[tuple[str, str]] = collections.Counter()
        self.lens: collections.Counter[int] = collections.Counter()
        self.by_start: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
        self.words: collections.Counter[str] = collections.Counter()

        for row in _rows("start.tsv"):
            self.first[row["unit"]] = int(row["count"])
        for row in _rows("end.tsv"):
            self.last[row["unit"]] = int(row["count"])
        for row in _rows("inner.tsv"):
            self.inner[(row["prev"], row["next"])] = int(row["count"])
        for row in _rows("boundary.tsv"):
            self.bound[(row["prev_unit"], row["next_unit"])] = int(row["count"])
        for row in _rows("lengths.tsv"):
            self.lens[int(row["syllables"])] = int(row["words"])
        for row in _rows("by_start.tsv"):
            self.by_start[row["unit"]][row["word"]] = int(row["count"])
            self.words[row["word"]] += int(row["count"])

    def units(self) -> list[str]:
        """Слоги в порядке разбора: длинные раньше коротких."""
        return sorted(set(self.first) | set(self.last), key=lambda u: (-len(u), u))

    def row(self, counter, key):
        """Что может идти после `key` в счётчике пар."""
        return {b: n for (a, b), n in counter.items() if a == key}
