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
MERGED = HERE / "merged"


class Tables:
    """Пять счётчиков; матрицы читаются как разреженные пары."""

    def __init__(self, merged: bool = False) -> None:
        self._here = MERGED if merged else HERE
        self.merged = merged
        self.first: collections.Counter[str] = collections.Counter()
        self.last: collections.Counter[str] = collections.Counter()
        self.lens: collections.Counter[int] = collections.Counter()
        self.bound: collections.Counter[tuple[str, str]] = collections.Counter()
        self.start_end: collections.Counter[tuple[str, str]] = collections.Counter()
        self.inner: collections.Counter[tuple[str, str]] = collections.Counter()
        self.end_after: collections.Counter[tuple[str, str]] = collections.Counter()
        self.pairs: dict[str, str] = {}  # конечная форма → начальная
        self._load()

    def _load(self) -> None:
        for row in _rows("start.tsv", self._here):
            self.first[row["unit"]] = int(row["count"])
        for row in _rows("end.tsv", self._here):
            self.last[row["unit"]] = int(row["count"])
        if self.merged:
            for row in _rows("pairs.tsv", self._here):
                self.pairs[row["end"]] = row["start"]
        for row in _rows("lengths.tsv", self._here):
            self.lens[int(row["syllables"])] = int(row["words"])
        for name, target in (
            ("boundary.tsv", self.bound),
            ("start_end.tsv", self.start_end),
            ("inner.tsv", self.inner),
            ("end_after.tsv", self.end_after),
        ):
            self._matrix(name, target, self._here)

    @staticmethod
    def _matrix(name: str, target: collections.Counter, here: pathlib.Path) -> None:
        rows = list(_rows(name, here))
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


def _rows(name: str, here: pathlib.Path = HERE):
    with (here / name).open(newline="", encoding="utf-8") as fh:
        yield from csv.DictReader(fh, delimiter="\t")
