"""Латынь → рукопись: 64 единицы 1–3 букв по рангу на 64 слога, слова по 3 слога.

Проверка: если это и есть механизм рукописи, выход должен попадать в коридор
ядра по семи мерам (на глифах). Слова собираются по 3 слога, как в рукописи.

    ./run -m scripts.experiments.ciphers.latin_64
    ./run -m scripts.experiments.ciphers.latin_64 --write

Запись — results/mechanisms/ciphers/latin_64.md.
"""
from __future__ import annotations

import argparse
import collections
import csv
import pathlib

from scripts.experiments.generators import latin_units as LU
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, device

UNITS = 64
PER_WORD = 3


def syllables_by_frequency() -> list[str]:
    totals: collections.Counter[str] = collections.Counter()
    for name in ("start.tsv", "end.tsv"):
        with pathlib.Path(device.path(f"device/syllables/{name}")).open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                totals[row["unit"]] += int(row["count"])
    return [u for u, _ in totals.most_common()]


def encode(keys: tuple[str, ...] = ("medlat",)) -> list[str]:
    units = LU.build_units(UNITS)
    table = {unit: syl for unit, syl in zip(units, syllables_by_frequency())}
    words: list[str] = []
    for key in keys:
        for word in corpora.load(key, n=30000):
            pieces = [p for p in LU._segment_or_singles(word, units) if p in table]
            for i in range(0, len(pieces), PER_WORD):
                chunk = pieces[i : i + PER_WORD]
                if len(chunk) == PER_WORD:
                    words.append("".join(table[p] for p in chunk))
    return words


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--keys", nargs="+", default=["medlat"])
    args = ap.parse_args(argv)

    words = encode(tuple(args.keys))
    m = M.metrics([T.to_glyphs(w) for w in words])
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
    print(f"слов {len(words)}, попаданий {len(hits)}/7: {hits}")
    print(f"длина {m['length']:.2f}, h2 {m['h2']:.3f}, продолжения {m['succ']:.2f}, "
          f"топ-10 {m['top10']:.1f}%, внутри {m['within']:.3f}, стык {m['boundary']:.3f}, "
          f"гапакс {m['hapax']:.1f}%, типы {m['types']:.0f}")
    print("образец:", " ".join(words[:25]))
    if args.write:
        rows = "\n".join(
            f"| {k} | {m[k]:.3f} | {C.CORE_BAND[k][0]}–{C.CORE_BAND[k][1]} | "
            f"{'✓' if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1] else '✗'} |"
            for k in C.CORE_BAND)
        from scripts.lib.out import results
        results.write("mechanisms", "ciphers/latin_64.md",
                      "# Латынь → 64 слога, слово по 3 слога\n\n"
                      f"Слов: {len(words)}; попаданий {len(hits)}/7.\n\n"
                      "| мера | глифы | коридор | |\n|---|---|---|---|\n" + rows + "\n")


if __name__ == "__main__":
    main()
