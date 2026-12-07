"""Слоговый аппарат устройства: инвентарь и четыре таблицы из корпуса.

Пишет `data/device/syllables/*.tsv` — то, что можно переиспользовать
без запуска генератора: единицы слогов и счётчики переходов.

    ./run -m scripts.tools.device_syllables
"""

from __future__ import annotations

import csv
import hashlib
import pathlib

from scripts import REPO
from scripts.lib.out import corpus
from scripts.mechanisms.generators import syllable_table as ST

OUT = pathlib.Path(REPO) / "data" / "device" / "syllables"


KEEP = 200  # пары чаще — как есть; остальные — шум


def weight(pair: tuple[str, str], count: int) -> int:
    """Частота пары: >KEEP — как есть, редкие — детерминированный шум 0…100."""
    if count > KEEP:
        return count
    digest = hashlib.md5(f"{pair[0]}|{pair[1]}".encode()).hexdigest()
    return int(digest[:8], 16) % 101


def write(name: str, head: tuple[str, ...], rows: list[tuple]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def main() -> int:
    words = corpus.manuscript()
    tb = ST.Tables(words)
    units = sorted(tb.first | tb.last)
    inner_from = {}
    for (a, _b), n in tb.inner.items():
        inner_from[a] = inner_from.get(a, 0) + n
    write(
        "inventory.tsv",
        ("unit", "first", "last", "inner", "syllables"),
        [
            (u, tb.first.get(u, 0), tb.last.get(u, 0), inner_from.get(u, 0), len(u))
            for u in units
        ],
    )
    write("start.tsv", ("unit", "count"), sorted(tb.first.items(), key=lambda kv: (-kv[1], kv[0])))
    write("end.tsv", ("unit", "count"), sorted(tb.last.items(), key=lambda kv: (-kv[1], kv[0])))
    write(
        "inner.tsv",
        ("prev", "next", "count"),
        [
            (a, b, weight((a, b), n))
            for (a, b), n in sorted(tb.inner.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))
        ],
    )
    write(
        "boundary.tsv",
        ("prev_unit", "next_unit", "count"),
        [(a, b, n) for (a, b), n in sorted(tb.bound.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))],
    )
    write("lengths.tsv", ("syllables", "words"), sorted(tb.lens.items()))
    write(
        "by_start.tsv",
        ("unit", "word", "count"),
        [
            (unit, word, count if count > 10 else 1)
            for unit, bag in sorted(tb.by_start.items())
            for word, count in sorted(bag.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
    )

    print(f"единиц {len(units)}, внутренних пар {len(tb.inner)}, стыковых пар {len(tb.bound)}")
    print(f"словоформ {len(tb.words)}; записано в {OUT}")
    print("генератор: ./run -m scripts.mechanisms.generators.syllables --model learned")
    print("цепочки:   ./run -m scripts.mechanisms.generators.syllable_table --help")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
