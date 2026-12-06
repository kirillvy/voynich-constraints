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
import re
import sys

from scripts.experiments.syllables import projection as J
from scripts.experiments.syllables.paradigm_hapax import longest_first
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import inventory as I
from scripts.lib.text.syllables import decompose, learned_units

COUNT = 30_000
SEED = 1
ZERO_JUNCTION = re.compile(r"^[kt](?=[aeioy]|ch|sh)") if False else None
P_CROSS = 0.85
P_IN = 0.85


def seg_all(freq, units):
    seg = {}
    for t in freq:
        parts = decompose(t, units) or longest_first(t, units)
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


def strip_reading(tokens):
    """Чтение без заполненных нулей: стыковые k/t после слога на -o снимаются."""
    out = []
    for i, w in enumerate(tokens):
        prev = tokens[i - 1] if i else ""
        if prev in ("qo", "cho", "o") and re.match(r"^[kt](?=[aeioy]|ch|sh)", w):
            out.append(w[1:])
        else:
            out.append(w)
    return out


def reweighted(seg, freq, cross, uni, n, seed=1):
    """Слова — настоящие типы корпуса, но первые слоги перевешены по cross/uni.

    Так сохраняется распределение слов корпуса (и потому его последние слоги),
    а связь «последний слог → первый слог следующего» задаётся таблицей.
    """
    rng = random.Random(seed)
    types = list(freq)
    base = [freq[t] for t in types]
    first = {t: seg[t][0] for t in types}
    last = {t: seg[t][-1] for t in types}
    out, prev = [], None
    for _ in range(n):
        if prev is not None and cross.get(prev):
            c = cross[prev]
            weights = [base[i] * c.get(first[t], 0) / uni.get(first[t], 1) for i, t in enumerate(types)]
            t = rng.choices(types, weights)[0] if sum(weights) > 0 else rng.choices(types, base)[0]
        else:
            t = rng.choices(types, base)[0]
        out.append(t)
        prev = last[t]
    return out


def foreign(keys, write=False):
    from scripts.lib.out import corpora
    man = learned_units()
    att = set(J.learn_units(collections.Counter(corpus.manuscript()), attested=True))
    letters = set(I.LETTERS)
    rows = []
    for key in keys:
        toks = corpora.load(key)
        real = M.metrics([T.to_glyphs(w) for w in toks])["boundary"]
        for base_name, base_units in (("ручные", man), ("attested", att)):
            for full, units in ((False, base_units), (True, base_units | letters)):
                seg = seg_all(collections.Counter(toks), units)
                covered = [t for t in toks if t in seg]
                if not covered:
                    continue
                freq = collections.Counter(covered)
                cross = collections.defaultdict(collections.Counter)
                prev = None
                for t in covered:
                    if prev is not None:
                        cross[seg[prev][-1]][seg[t][0]] += 1
                    prev = t
                uni = collections.Counter()
                for t, parts in seg.items():
                    for u in parts:
                        uni[u] += freq[t]
                out = reweighted(seg, freq, cross, uni, min(len(covered), COUNT))
                gm = M.metrics([T.to_glyphs(w) for w in out])["boundary"]
                name = base_name + ("+буквы" if full else "")
                rows.append((key, name, len(covered) / len(toks), real, gm, gm - real))
                print(f"{key:8s} {name:14s} покрытие {len(covered)/len(toks):5.1%} "
                      f"real {real:.3f} gen {gm:.3f} Δ {gm-real:+.3f}")
    if write:
        md = ["# Стык на слоговой таблице: чужие корпуса (ADR-0024)", "",
              "Слова — настоящие типы корпуса, первые слоги перевешены таблицей переходов;",
              "меры — глифы. «+буквы» — к инвентарю добавлены все латинские буквы,",
              "иначе слова с отсутствующими в инвентаре буквами не разбираются.", "",
              "| корпус | инвентарь | покрытие | стык корпуса | генерация | Δ |",
              "|---|---|---:|---:|---:|---:|"]
        for key, name, cov, real, gm, d in rows:
            md.append(f"| {key} | {name} | {cov:.0%} | {real:.3f} | {gm:.3f} | {d:+.3f} |")
        R.write(R.MECHANISMS, "boundary/syllable_table_foreign.md", "\n".join(md))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--keys" in args:
        keys = args[args.index("--keys") + 1].split(",")
        foreign(keys, write="--write" in args)
        return
    tokens = corpus.manuscript()
    reading = "--reading" in args
    if reading:
        tokens = strip_reading(tokens)
    freq = collections.Counter(tokens)
    units = learned_units() if "--units" in args and args[args.index("--units") + 1] == "manual" else J.learn_units(freq, attested=True)
    seg = seg_all(freq, units)
    lens, cross, inner, uni = build(seg, tokens)

    real = tokens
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
    suffix = ("_reading" if reading else "") + (
        "_manual" if "--units" in args and args[args.index("--units") + 1] == "manual" else "")
    R.write(R.MECHANISMS, f"boundary/syllable_table{suffix}.md", "\n".join(md))
    print("записано results/mechanisms/boundary/syllable_table.md")


if __name__ == "__main__":
    main()
