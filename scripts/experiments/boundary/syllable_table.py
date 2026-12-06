"""Стык на слоговой таблице переходов (ADR-0024).

Устройство учит слоговые переходы: последний слог слова → первый слог
следующего (T_cross) и слог → следующий слог внутри слова (T_in), затем
генерирует слова. Стык (boundary) считается на буквах сгенерированного
текста и сравнивается с рукописью.

Запуск:
    ./run -m scripts.experiments.boundary.syllable_table --write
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

COUNT = 30_000
SEED = 1
P_CROSS = 0.85
P_IN = 0.85


def seg_all(freq, units):
    seg = {}
    for t in freq:
        parts = longest_first(t, units) or P.segment(t, units)
        if parts:
            seg[t] = parts
    return seg


def pick(counter, rng):
    items = list(counter.items())
    if not items:
        return None
    return rng.choices([k for k, _ in items], weights=[c for _, c in items], k=1)[0]


def build(seg, tokens):
    lens = collections.Counter()
    cross = collections.defaultdict(collections.Counter)
    inner = collections.defaultdict(collections.Counter)
    uni = collections.Counter()
    freq = collections.Counter(tokens)
    for t, parts in seg.items():
        lens[len(parts)] += freq[t]
        for u in parts:
            uni[u] += 1
        for a, b in itertools.pairwise(parts):
            inner[a][b] += 1
    # Межсловные пары — по настоящему порядку токенов
    prev = None
    for t in tokens:
        if t not in seg:
            continue
        if prev is not None:
            cross[seg[prev][-1]][seg[t][0]] += 1
        prev = t
    lens = collections.Counter({k: v for k, v in lens.items()})
    return lens, cross, inner, uni


def generate(n, seed, lens, cross, inner, uni, use_cross=True):
    rng = random.Random(seed)
    lengths = list(lens.elements())
    words, prev = [], None
    for _ in range(n):
        length = rng.choice(lengths)
        if use_cross and prev is not None and cross.get(prev) and rng.random() < P_CROSS:
            first = pick(cross[prev], rng)
        else:
            first = pick(uni, rng)
        parts = [first]
        for _ in range(length - 1):
            nxt = None
            if inner.get(parts[-1]) and rng.random() < P_IN:
                nxt = pick(inner[parts[-1]], rng)
            parts.append(nxt if nxt is not None else pick(uni, rng))
        words.append("".join(parts))
        prev = parts[-1]
    return words


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    freq = collections.Counter(corpus.manuscript())
    units = J.learn_units(freq, attested=True)
    seg = seg_all(freq, units)
    lens, cross, inner, uni = build(seg, corpus.manuscript())

    real = corpus.manuscript()
    m_real = M.metrics([T.to_glyphs(w) for w in real])
    gen = generate(COUNT, SEED, lens, cross, inner, uni, use_cross=True)
    gen_iid = generate(COUNT, SEED, lens, cross, inner, uni, use_cross=False)
    m_gen = M.metrics([T.to_glyphs(w) for w in gen])
    m_iid = M.metrics([T.to_glyphs(w) for w in gen_iid])
    delta = m_gen["boundary"] - m_real["boundary"]

    print(f"разобрано типов: {len(seg)}/{len(freq)}, "
          f"токенов: {sum(freq[t] for t in seg)}/{sum(freq.values())}")
    print(f"стык: рукопись {m_real['boundary']:.3f}, слоговая таблица {m_gen['boundary']:.3f} "
          f"(Δ {delta:+.3f}), независимо {m_iid['boundary']:.3f}")
    inside = sum(1 for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
                 if C.CORE_BAND[k][0] <= m_gen[k] <= C.CORE_BAND[k][1])
    print(f"в коридоре: {inside}/7")
    print("пример:", " ".join(gen[:12]))

    if "--write" not in args:
        return
    md = [
        "# Стык на слоговой таблице переходов (ADR-0024)",
        "",
        "Статус: опыт. Слоги — attested-набор ADR-0023; устройство учит",
        "«последний слог слова → первый слог следующего» и генерирует 30 000 слов.",
        "Меры — глифы.",
        "",
        f"Типов разобрано {len(seg)}/{len(freq)}. ",
        "",
        "| | стык |",
        "|---|---|",
        f"| рукопись | {m_real['boundary']:.3f} |",
        f"| слоговая таблица | {m_gen['boundary']:.3f} |",
        f"| контроль без межсловной таблицы | {m_iid['boundary']:.3f} |",
        "",
        f"Δ = {delta:+.3f}; в коридоре ядра {inside}/7.",
        "",
        "| мера | значение | коридор |",
        "|---|---|---|",
        *[f"| {k} | {m_gen[k]:.3f} | [{C.CORE_BAND[k][0]}, {C.CORE_BAND[k][1]}] |"
          for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")],
        "",
        "Пример: `" + " ".join(gen[:12]) + "`",
    ]
    R.write(R.MECHANISMS, "boundary/syllable_table.md", "\n".join(md))
    print("записано results/mechanisms/boundary/syllable_table.md")


if __name__ == "__main__":
    main()
