"""within и генератор на выученных слогах (ADR-0023, «силлабическая версия текста»).

Вопрос: переживает ли внутрисловная аномалия переход от ручных слогов
(readings()) к выученным (набор из не-гапаксов + засвидетельствованные
слоги на n/m)? Здесь же — генератор на выученных слогах: те же восемь мер.

Запуск:
    ./run -m scripts.experiments.syllables.within_units --write
"""
from __future__ import annotations

import collections
import itertools
import random
import sys

from scripts.experiments.syllables import paradigm as P
from scripts.experiments.syllables import projection as J
from scripts.experiments.syllables.paradigm_hapax import longest_first
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import decompose, learned_units

COUNT = 30_000
SEED = 1
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")


def decompose_all(freq, units):
    seg = {}
    for t in freq:
        if isinstance(units, dict):
            parts = longest_first(t, units) or P.segment(t, units)
        else:
            parts = decompose(t, units)
        if parts:
            seg[t] = parts
    return seg


def within_of(pairs):
    """MI пар минус null (функция проекта: boundary_pairs умеет это для любой пары)."""
    return M.boundary_pairs(pairs)


def pairs_for(seg, words):
    out = []
    for w in words:
        parts = seg.get(w)
        if parts:
            out.extend(itertools.pairwise(parts))
    return out


def build_tables(seg, freq):
    start, end, bigram, uni, lens = (collections.Counter(), collections.Counter(),
                                     collections.defaultdict(collections.Counter),
                                     collections.Counter(), collections.Counter())
    for t, parts in seg.items():
        c = freq[t]
        lens[len(parts)] += c
        start[parts[0]] += c
        end[parts[-1]] += c
        for u in parts:
            uni[u] += c
        for a, b in itertools.pairwise(parts):
            bigram[a][b] += c
    return start, end, bigram, uni, lens


def pick(counter, rng):
    items = list(counter.items())
    if not items:
        return None
    return rng.choices([k for k, _ in items], weights=[c for _, c in items], k=1)[0]


def generate(n, seed, start, bigram, uni, lens):
    rng = random.Random(seed)
    words = []
    lengths = list(lens.elements())
    for _ in range(n):
        length = rng.choice(lengths)
        w = pick(start, rng) or pick(uni, rng)
        if not w:
            continue
        parts = [w]
        for _ in range(length - 1):
            nxt = None
            row = bigram.get(parts[-1])
            if row and rng.random() < 0.85:
                nxt = pick(row, rng)
            if nxt is None:
                nxt = pick(uni, rng)
            if not nxt:
                break
            parts.append(nxt)
        words.append("".join(parts))
    return words


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    freq = collections.Counter(corpus.manuscript())
    words = corpus.manuscript()

    units = J.learn_units(freq, attested=True)
    seg_att = decompose_all(freq, units)
    units_manual = learned_units()
    seg_manual = decompose_all(freq, units_manual)

    rows = []
    letters = [p for w in words for p in itertools.pairwise(w)]
    rows.append(("буквы", len(letters), M._mi(collections.Counter(letters), len(letters)),
                 within_of(letters)))
    for name, seg in (("слоги ручные", seg_manual), ("слоги выученные", seg_att)):
        pr = pairs_for(seg, words)
        rows.append((name, len(pr), M._mi(collections.Counter(pr), len(pr)), within_of(pr)))

    start, _end, bigram, uni, lens = build_tables(seg_att, freq)
    gen = generate(COUNT, SEED, start, bigram, uni, lens)
    glyph = [T.to_glyphs(w) for w in gen]
    ms = M.metrics(glyph)
    inside = sum(1 for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
                 if C.CORE_BAND[k][0] <= ms[k] <= C.CORE_BAND[k][1])

    print("within (глифы/единицы):")
    for name, n, raw, null in rows:
        print(f"  {name}: пар {n}, raw {raw:.3f}, с null {null:.3f}")
    print(f"генератор: {COUNT} слов, в коридоре {inside}/7")
    for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        lo, hi = C.CORE_BAND[k]
        print(f"  {k:9s} {ms[k]:8.3f}  [{lo}, {hi}]")
    print("пример:", " ".join(gen[:12]))

    if "--write" not in args:
        return
    md = [
        "# within и генератор на выученных слогах (ADR-0023)",
        "",
        "Статус: опыт. Набор — чередование не-гапаксов + засвидетельствованные",
        "слоги на n/m (`--attested`); ручное деление — `learned_units()`.",
        "",
        "## within по парам единиц внутри слова",
        "",
        "| единица | пар | raw MI | с null |",
        "|---|---|---|---|",
        *[f"| {name} | {n} | {raw:.3f} | {null:.3f} |" for name, n, raw, null in rows],
        "",
        "## Генератор на выученных слогах",
        "",
        f"30 000 слов, seed 1, в коридоре ядра **{inside}/7**.",
        "",
        "| мера | значение | коридор | в допуске |",
        "|---|---|---|---|",
    ]
    for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        lo, hi = C.CORE_BAND[k]
        md.append(f"| {k} | {ms[k]:.3f} | [{lo}, {hi}] | "
                  f"{'да' if lo <= ms[k] <= hi else 'нет'} |")
    md += ["", "Пример: `" + " ".join(gen[:12]) + "`"]
    R.write(R.MECHANISMS, "generators/syllables/syllable_units_generator.md", "\n".join(md))
    print("записано results/mechanisms/generators/syllables/syllable_units_generator.md")


if __name__ == "__main__":
    main()
