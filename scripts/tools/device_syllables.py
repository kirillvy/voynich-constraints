"""Слоговый аппарат: 64 абстрактных слога и матрицы переходов 64×64.

58 слогов стоят в любой позиции; шесть — парами (начальная/конечная форма):
`te/in`, `cph/edy`, `q/ir`, `fch/ed`, `cfh/eky`, `fsh/eb`. В середине
допустима любая форма пары (по умолчанию — начальная).

    ./run -m scripts.tools.device_syllables
"""

from __future__ import annotations

import collections
import csv
import itertools
import pathlib

from scripts import REPO
from scripts.lib.out import corpus
from scripts.mechanisms.generators import syllable_table as ST

OUT = pathlib.Path(REPO) / "data" / "device" / "syllables"

#: Конечная форма → начальная. Гипотеза, не факт.
PAIRS = {"in": "te", "edy": "cph", "ir": "q", "ed": "fch", "eky": "cfh", "eb": "fsh"}


def write_rows(name: str, head: tuple[str, ...], rows: list[tuple]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def write_matrix(name: str, rows: list[str], cols: list[str],
                 counts: collections.Counter) -> None:
    body = [[a] + [counts.get((a, b), 0) for b in cols] for a in rows]
    write_rows(name, ("unit", *cols), body)


def write_set(words, pairs: dict[str, str], out: pathlib.Path) -> int:
    """Пишет один набор таблиц; возвращает число единиц."""
    global OUT
    OUT = out
    abstract = lambda u: pairs.get(u, u)
    tb = ST.Tables(words)
    units = sorted({abstract(u) for u in set(tb.first) | set(tb.last)})

    first = collections.Counter()
    lens = collections.Counter()
    joint = collections.Counter()
    inner = collections.Counter()
    end_after = collections.Counter()
    for w in words:
        parts = ST.S.decompose(w, ST.S.learned_units())
        if not parts or "".join(parts) != w:
            continue
        parts = [abstract(u) for u in parts]
        lens[len(parts)] += 1
        first[parts[0]] += 1
        joint[(parts[0], parts[-1])] += 1
        for a, b in itertools.pairwise(parts):
            inner[(a, b)] += 1
        if len(parts) >= 2:
            end_after[(parts[-2], parts[-1])] += 1

    if pairs:
        write_rows("pairs.tsv", ("start", "end"), sorted((v, k) for k, v in pairs.items()))
    write_rows("start.tsv", ("unit", "count"), sorted(first.items(), key=lambda kv: (-kv[1], kv[0])))
    write_rows("lengths.tsv", ("syllables", "words"), sorted(lens.items()))
    starts = sorted({abstract(u) for u in {p[0] for p in joint}})
    ends = sorted({abstract(u) for u in {p[1] for p in joint}})
    write_matrix("boundary.tsv", ends, starts, collections.Counter(tb.bound))
    write_matrix("start_end.tsv", starts, ends, joint)
    write_matrix("inner.tsv", units, units, inner)
    write_matrix("end_after.tsv", units, ends, end_after)
    print(f"  {len(units)} единиц; boundary {len(ends)}×{len(starts)}, "
          f"start_end {len(starts)}×{len(ends)}, inner {len(units)}×{len(units)}, "
          f"end_after {len(units)}×{len(ends)}; пар {len(pairs)}")
    return len(units)


def main() -> int:
    words = corpus.manuscript()
    print("набор 70 слогов (по умолчанию):")
    n70 = write_set(words, {}, OUT)
    print("набор 64 слога (склейка краевых пар):")
    n64 = write_set(words, PAIRS, OUT / "merged")
    print(f"словоформ {len(ST.Tables(words).words)}; {OUT} (70: {n70}, 64: {n64})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
