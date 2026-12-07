"""Слоговый аппарат: инвентарь и матрицы переходов (64×64).

Пишет `data/device/syllables/*.tsv`: маленькие матрицы, по которым можно
сэмплировать текст «как в рукописи» без словаря-репертуара.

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


def units_of(tb: ST.Tables) -> list[str]:
    return sorted(set(tb.first) | set(tb.last))


def write_rows(name: str, head: tuple[str, ...], rows: list[tuple]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def write_matrix(name: str, units: list[str], counts: collections.Counter) -> None:
    """Матрица 64×64: пустые пары — нули."""
    rows = []
    for a in units:
        rows.append([a] + [counts.get((a, b), 0) for b in units])
    write_rows(name, ("unit", *units), rows)


def main() -> int:
    words = corpus.manuscript()
    tb = ST.Tables(words)
    units = units_of(tb)

    first = collections.Counter({u: tb.first.get(u, 0) for u in units if tb.first.get(u)})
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

    write_rows("start.tsv", ("unit", "count"), sorted(first.items(), key=lambda kv: (-kv[1], kv[0])))
    write_rows("lengths.tsv", ("syllables", "words"), sorted(lens.items()))
    write_matrix("boundary.tsv", units, collections.Counter(tb.bound))
    write_matrix("start_end.tsv", units, joint)
    write_matrix("inner.tsv", units, inner)
    write_matrix("end_after.tsv", units, end_after)

    print(f"единиц {len(units)}; матрицы start_end/inner/end_after/boundary {len(units)}×{len(units)}")
    print(f"словоформ {len(tb.words)}; {OUT}")
    print("генератор: ./run -m scripts.mechanisms.generators.syllables --model learned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
