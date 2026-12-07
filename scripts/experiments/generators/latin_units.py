"""Латынь на 64 единицы 1–3 букв: сколько букв несёт одно слово рукописи.

Зачем: прошлая попытка (Naibbe-подобная) несла 1–2 буквы на слово; тогда
страница рукописи (170 слов) — это ~50 латинских слов, 1–2 предложения.
Спрашиваем: если побить латынь на 64 единицы, как рукопись на слоги, сколько
букв окажется в одном слове и хватит ли этого на страницу текста.

Запуск:
    ./run -m scripts.experiments.generators.latin_units
    ./run -m scripts.experiments.generators.latin_units --text "hello voynich"

Запись — results/mechanisms/generators/latin_units.md.
"""
from __future__ import annotations

import argparse
import collections
import csv
import itertools
import pathlib

from scripts.lib.out import corpora, device

UNITS = 64
FALLBACK = {"y": "i", "v": "u", "w": "uu", "k": "c", "j": "i", "z": "s"}


def latin_words() -> list[str]:
    words = ["".join(c for c in w if c.isalpha()) for w in corpora.load("medlat", n=30000)]
    return [w for w in words if w]


def build_units(k: int = UNITS) -> list[str]:
    """BPE-подобное слияние: 64 единицы из 1–3 букв, самые частые первыми."""
    words = latin_words()
    seg = [list(w) for w in words]
    counts = collections.Counter(ch for w in words for ch in w)
    while len(counts) < k:
        pairs = collections.Counter()
        for ss in seg:
            for a, b in itertools.pairwise(ss):
                pairs[(a, b)] += 1
        if not pairs:
            break
        (a, b), _ = pairs.most_common(1)[0]
        new = a + b
        for ss in seg:
            i = 0
            while i < len(ss) - 1:
                if ss[i] == a and ss[i + 1] == b:
                    ss[i : i + 2] = [new]
                else:
                    i += 1
        counts[new] = sum(1 for ss in seg for u in ss if u == new)
    return [u for u, _ in counts.most_common()]


def syllables() -> list[str]:
    """Слоги рукописи по частоте (из таблицы начал/концов)."""
    totals: collections.Counter[str] = collections.Counter()
    with pathlib.Path(device.path("device/syllables/start.tsv")).open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            totals[row["unit"]] += int(row["count"])
    with pathlib.Path(device.path("device/syllables/end.tsv")).open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            totals[row["unit"]] += int(row["count"])
    return [u for u, _ in totals.most_common()]


def segment(text: str, units: list[str]) -> list[str]:
    """Жадный разбор: самый длинный подходящий юнит."""
    text = "".join(FALLBACK.get(c, c) for c in text.lower())
    table = {u for u in units}
    out, i = [], 0
    while i < len(text):
        for size in (3, 2, 1):
            if text[i : i + size] in table:
                out.append(text[i : i + size])
                i += size
                break
        else:
            raise SystemExit(f"буква вне словаря латыни: {text[i]!r}")
    return out


def _segment_or_singles(word: str, units: list[str]) -> list[str]:
    """Как segment, но незнакомая буква остаётся отдельной единицей."""
    table = set(units)
    try:
        return segment(word, units)
    except SystemExit:
        out, i = [], 0
        while i < len(word):
            for size in (3, 2, 1):
                if word[i : i + size] in table:
                    out.append(word[i : i + size]); i += size; break
            else:
                out.append(word[i]); i += 1
        return out


def words(sylls: list[str]) -> list[str]:
    """Слова по 2–3 слога, как в рукописи (в среднем 2,58)."""
    out, word, target = [], [], 2
    for i, s in enumerate(sylls):
        word.append(s)
        if len(word) >= target:
            out.append("".join(word))
            word = []
            target = 3 if (i // 2) % 2 == 0 else 2
    if word:
        out.append("".join(word))
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--text", default="hello voynich")
    ap.add_argument("--units", type=int, default=UNITS)
    args = ap.parse_args(argv)

    units = build_units(args.units)
    seg = [u for w in args.text.split() for u in segment(w, units)]
    ws = words([syllables()[i % 64] for i, _ in enumerate(seg)])

    # глобальные числа на всём корпусе, а не на демо-фразе
    corp = latin_words()
    seg_c = [u for w in corp for u in _segment_or_singles(w, units)]
    n_units = len(seg_c)
    n_letters = sum(map(len, seg_c))
    print(f"единиц: {len(units)}; на корпусе: букв/единицу {n_letters / n_units:.2f}, "
          f"единиц/слово {n_units / len(corp):.2f}")
    print(f"{args.text!r}: {len(seg)} единиц → {len(ws)} слов: {' '.join(ws)}")
    letters_word = 2.58 * n_letters / n_units
    print(f"одно слово рукописи несёт ≈ {letters_word:.1f} латинских букв")

    per_page = 168.9  # слов рукописи на страницу (параграфы)
    print(f"\nстраница рукописи = {per_page:.0f} слов; латинских букв на странице:")
    for name, per_word in (("Naibbe 1,5", 1.5), ("64 единицы", letters_word),
                           ("256 единиц", 2.58 * 1.92), ("label 2 слов.", 6.5)):
        print(f"  {name:12s}: {per_page * per_word:5.0f} букв ≈ "
              f"{per_page * per_word / 4.8:4.0f} латинских слов")


if __name__ == "__main__":
    main()
