"""Слоговый аппарат: 70 слогов и матрицы переходов (64×64 по краям).

Пишет `data/device/syllables/*.tsv`. Первыми и последними слогами слова
бывают только 64 из 70 — отсюда отдельные наборы строк и колонок.

    ./run -m scripts.tools.device_syllables
"""

from __future__ import annotations

import collections
import csv

import pathlib

from scripts import REPO
from scripts.lib.out import corpus
from scripts.mechanisms.generators import syllable_table as ST

OUT = pathlib.Path(REPO) / "data" / "device" / "syllables"


def write_rows(name: str, head: tuple[str, ...], rows: list[tuple]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def write_matrix(name: str, rows: list[str], cols: list[str],
                 counts: collections.Counter) -> None:
    """Срез матрицы: строки rows, колонки cols, отсутствие — ноль."""
    body = [[a] + [counts.get((a, b), 0) for b in cols] for a in rows]
    write_rows(name, ("unit", *cols), body)


def main() -> int:
    words = corpus.manuscript()
    tb = ST.Tables(words)

    first = collections.Counter({u: 0 for u in tb.first})
    last = collections.Counter({u: 0 for u in tb.last})
    starts = sorted(tb.first)
    ends = sorted(tb.last)
    units = sorted(set(starts) | set(ends))

    joint = collections.Counter()
    inner = collections.Counter()
    end_after = collections.Counter()
    lens = collections.Counter()
    for w in words:
        parts = ST.S.decompose(w, ST.S.learned_units())
        if not parts or "".join(parts) != w:
            continue
        lens[len(parts)] += 1
        joint[(parts[0], parts[-1])] += 1
        for a, b in zip(parts, parts[1:]):
            inner[(a, b)] += 1
        if len(parts) >= 2:
            end_after[(parts[-2], parts[-1])] += 1

    first = collections.Counter({a: n for (a, _), n in joint.items()})
    for (_, b), n in joint.items():
        last[b] += n

    write_rows("start.tsv", ("unit", "count"), sorted(first.items(), key=lambda kv: (-kv[1], kv[0])))
    write_rows("end.tsv", ("unit", "count"), sorted(last.items(), key=lambda kv: (-kv[1], kv[0])))
    write_rows("lengths.tsv", ("syllables", "words"), sorted(lens.items()))
    write_matrix("boundary.tsv", ends, starts, collections.Counter(tb.bound))
    write_matrix("start_end.tsv", starts, ends, joint)
    write_matrix("inner.tsv", units, units, inner)
    write_matrix("end_after.tsv", units, ends, end_after)

    print(f"слогов {len(units)}; старт {len(starts)}, конец {len(ends)}; "
          f"пересечение {len(set(starts) & set(ends))}")
    print(f"boundary {len(ends)}×{len(starts)}, start_end {len(starts)}×{len(ends)}, "
          f"inner {len(units)}×{len(units)}, end_after {len(units)}×{len(ends)}")
    print(f"словоформ {len(tb.words)}; {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
