"""Матрицы слогового генератора 70×70: только stdlib и TSV в `data/`.

Модель без словаря: слово = цепочка слогов, где начало берётся из матрицы
стыка, конец — из матрицы «первый слог → последний», промежуточные слоги —
из матрицы внутренних переходов.
"""

from __future__ import annotations

import collections
import csv
import pathlib

HERE = pathlib.Path(__file__).parent / "data"


class Tables:
    """Пять счётчиков; матрицы читаются как разреженные пары."""

    def __init__(self) -> None:
        self.first: collections.Counter[str] = collections.Counter()
        self.last: collections.Counter[str] = collections.Counter()
        self.lens: collections.Counter[int] = collections.Counter()
        self.bound: collections.Counter[tuple[str, str]] = collections.Counter()
        self.start_end: collections.Counter[tuple[str, str]] = collections.Counter()
        self.inner: collections.Counter[tuple[str, str]] = collections.Counter()
        self.end_after: collections.Counter[tuple[str, str]] = collections.Counter()
        self._load()

    def _load(self) -> None:
        for row in _rows("start.tsv"):
            self.first[row["unit"]] = int(row["count"])
        for row in _rows("end.tsv"):
            self.last[row["unit"]] = int(row["count"])
        for row in _rows("lengths.tsv"):
            self.lens[int(row["syllables"])] = int(row["words"])
        for name, target in (
            ("boundary.tsv", self.bound),
            ("start_end.tsv", self.start_end),
            ("inner.tsv", self.inner),
            ("end_after.tsv", self.end_after),
        ):
            self._matrix(name, target)

    @staticmethod
    def _matrix(name: str, target: collections.Counter) -> None:
        rows = list(_rows(name))
        if not rows:
            return
        cols = [c for c in rows[0].keys() if c != "unit"]
        for row in rows:
            a = row["unit"]
            for b in cols:
                n = int(row[b])
                if n:
                    target[(a, b)] = n

    def row(self, counter: collections.Counter, key: str) -> dict[str, int]:
        return {b: n for (a, b), n in counter.items() if a == key}


def _rows(name: str):
    with (HERE / name).open(newline="", encoding="utf-8") as fh:
        yield from csv.DictReader(fh, delimiter="\t")
