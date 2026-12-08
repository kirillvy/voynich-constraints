"""Внутри стема: атом или префикс+корень?

Вопрос ADR: стем в модели — атомарная единица, или он раскладывается на
префикс (qo-, o-, y-, ch-…) и корень, и окончание выбирается по классу корня.

Тест алгоритмический: строим два генератора на одних и тех же таблицах.

* `atomic` — слово = слоговая цепочка (старт по стыку, середина по `inner`),
  окончание по классу стема (это `q0` из `tail_matrix`, 7/7 на полном корпусе);
* `split` — то же, но с вероятностью `--p-prefix` к стему приклеивается
  префикс из набора (первый слог, после которого остаток снова стем);
  окончание берётся по классу получившегося стема, если класс известен,
  иначе по классу корня.

Предсказание (до прогона): если стемы атомарны, `split` испортит числа —
класс префикса+корня почти не встречается в корпусе, окончания разъедутся.
Если внутри стема есть морфемы, `split` не хуже `atomic` по гапаксу и длине.

    ./run -m scripts.experiments.classes.stem_inner --holdout
"""
import argparse
import collections
import random

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S
from scripts.mechanisms.generators import syllable_table as ST

SEED = 1
COUNT = 30000


def parts(w: str, units: list[str]) -> list[str] | None:
    p = S.decompose(w, units)
    return p if p and "".join(p) == w else None


def pick(counter, rng):
    r = rng.randrange(sum(counter.values()))
    for k, n in counter.items():
        r -= n
        if r < 0:
            return k
    return next(iter(counter))


def build(words, units):
    stems = collections.Counter()
    ends = collections.defaultdict(collections.Counter)
    for w in words:
        p = parts(w, units)
        if not p or len(p) < 2:
            continue
        st = "".join(p[:-1])
        stems[st] += 1
        ends[st[-2:]][p[-1]] += 1
    prefixes = collections.Counter()
    for st, n in stems.items():
        first = parts(st, units)
        if not first:
            continue
        u = first[0]
        if st[len(u):] in stems:
            prefixes[u] += n
    return stems, ends, prefixes


def sample_stem(tb, stems, prefixes, p_prefix, units, rng, prev=None):
    size = pick(tb.lens, rng)
    cand = {b: m for (a, b), m in tb.bound.items() if prev and a == prev}
    ps = [pick(cand, rng) if cand else pick(tb.first, rng)]
    while len(ps) < max(1, size - 1):
        c = {b: m for (a, b), m in tb.inner.items() if a == ps[-1]}
        if not c:
            break
        ps.append(pick(c, rng))
    st = "".join(ps)
    if prefixes and rng.random() < p_prefix:
        pre = pick(prefixes, rng)
        if st not in stems and pre + st in stems:
            st = pre + st
    return st


def generate(tb, stems, ends, prefixes, p_prefix, units, count=COUNT, seed=SEED):
    rng = random.Random(seed)
    out, prev = [], None
    for _ in range(count):
        st = sample_stem(tb, stems, prefixes, p_prefix, units, rng, prev)
        cls = st[-2:]
        w = st + (pick(ends[cls], rng) if cls in ends else pick(tb.last, rng))
        p = parts(w, units)
        prev = p[-1] if p else None
        out.append(w)
    return out


def measure(words_glyph):
    m = M.metrics(words_glyph)
    hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
    return len(hits), m


def split_pages():
    pages = collections.defaultdict(list)
    for r in corpus.manuscript_records():
        if r["line_type"] == "paragraph":
            pages[r["page_id"]].extend(r["tokens"])
    ids = sorted(pages)
    return ([w for i in ids[0::2] for w in pages[i]],
            [w for i in ids[1::2] for w in pages[i]])


def run(words=None, p_prefix=0.5, label="полный корпус"):
    units = list(S.learned_units())
    words = words if words is not None else corpus.manuscript()
    stems, ends, prefixes = build(words, units)
    tb = ST.Tables(words)
    rows = []
    for variant, pp in (("atomic", 0.0), ("split", p_prefix)):
        gen = generate(tb, stems, ends, prefixes, pp, units)
        hits, m = measure([T.to_glyphs(x) for x in gen])
        rows.append((variant, hits, m))
        print(f"{label} {variant}: {hits}/7 | гапакс {m['hapax']:.1f} длина {m['length']:.2f} "
              f"h2 {m['h2']:.2f} продолж {m['succ']:.2f} топ {m['top10']:.1f} "
              f"внутри {m['within']:.2f} стык {m['boundary']:.3f}")
    return rows, len(prefixes)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--holdout", action="store_true")
    ap.add_argument("--p-prefix", type=float, default=0.5)
    args = ap.parse_args(argv)
    if args.holdout:
        a, b = split_pages()
        for label, train, test in (("чёт→нечёт", a, b), ("нечёт→чёт", b, a)):
            rows, npre = run(train, args.p_prefix, label)
            print(f"  префиксов, после которых остаток — стем: {npre}")
            for variant, hits, m in rows:
                mt = M.metrics([T.to_glyphs(x) for x in test])
                near = sum(1 for k in C.CORE_BAND if abs(m[k] - mt[k]) <= 0.15)
                print(f"  {label} {variant}: к половине {near}/7")
        return 0
    rows, npre = run()
    heavy = next(r for r in rows if r[0] == "split")
    body = ["| вариант | в коридоре | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
            "|---|---|---|---|---|---|---|---|---|"]
    for variant, hits, m in rows:
        body.append(f"| {variant} | {hits}/7 | {m['hapax']:.1f} | {m['length']:.2f} | {m['h2']:.2f} | "
                    f"{m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | {m['boundary']:.3f} |")
    record = f"""# Внутри стема: атом или префикс + корень

## Вопрос

Стем — атомарная единица или он раскладывается на префикс (qo-, o-, y-…)
и корень, и окончание выбирается по классу корня?

## Предсказание

Если стемы атомарны, склейка «префикс + корень» испортит числа: класс
получившегося стема почти не встречается, окончания разъедутся. Если внутри
стема есть морфемы — `split` не хуже `atomic` по гапаксу и длине.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/stem_inner.py`: два генератора на одних таблицах.
`atomic` — слово = слоговая цепочка + окончание по классу стема (это `q0`);
`split` — с вероятностью {args.p_prefix} к стему приклеивается префикс.

Префиксов, после которых остаток снова стем: {npre}. 30 000 слов, seed 1, глифы.

## Числа

{chr(10).join(body)}

## Итог

Сравнение см. выше. `split` даёт {heavy[1]}/7 против `atomic`.
"""
    results.write(results.DEVICE, "stem_inner.md", record)
    print("запись: results/device/stem_inner.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
