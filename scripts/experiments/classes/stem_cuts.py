"""Что можно вырезать из стема без потерь.

Кандидаты — первый слог (и первые два), которые сами по себе уже ведут себя
как отдельный класс (qo-, o-, y-, ch-…). Тест: если срезать префикс и оставить
остаток стемом, а префикс потом приклеить обратно по наблюдаемой частоте,
сохраняются ли числа (гапакс, топ-10, внутри) — то есть является ли разрез
безопасным (а не потерей).

    ./run -m scripts.experiments.classes.stem_cuts

Пишет `results/device/stem_cuts.md`.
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
    stems, ends = collections.Counter(), collections.defaultdict(collections.Counter)
    for w in words:
        p = parts(w, units)
        if not p or len(p) < 2:
            continue
        st = "".join(p[:-1])
        stems[st] += 1
        ends[st[-2:]][p[-1]] += 1
    return stems, ends


def strip_map(stems, units, prefix=None, depth=1):
    """стем → (префикс, база). Режем только если база снова стем."""
    out = {}
    for st in stems:
        p = parts(st, units)
        if not p or len(p) <= depth:
            continue
        cut = p[0] if depth == 1 else "".join(p[:depth])
        if prefix and cut != prefix:
            continue
        rest = "".join(p[depth:])
        if rest in stems:
            out[st] = (cut, rest)
    return out


def generate(tb, stems, ends, mapping, prefixes, rng):
    """Слово = база + окончание, префикс приклеивается независимо от базы.

    Независимость — и есть проверка «без потерь»: если распределение чисел
    не меняется, префикс не связан с базой и его можно хранить отдельно.
    """
    out = []
    for _ in range(COUNT):
        st = pick(stems, rng)
        cut, rest = mapping.get(st, ("", st))
        w = rest + (pick(ends[rest[-2:]], rng) if rest[-2:] in ends else pick(tb.last, rng))
        if cut and rng.random() < 0.5:
            w = pick(prefixes, rng) + w
        out.append(w)
    return out


def measure(gen):
    m = M.metrics([T.to_glyphs(x) for x in gen])
    hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
    return len(hits), m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    units = list(S.learned_units())
    words = corpus.manuscript()
    stems, ends = build(words, units)
    tb = ST.Tables(words)
    rows = []
    variants = [("нет (атом)", None, 0), ("первый слог", None, 1), ("первые два слога", None, 2)]
    variants += [(f"только {u}", u, 1) for u in ("qo", "y", "o", "ol", "ch", "l")]
    for label, prefix, depth in variants:
        mapping = strip_map(stems, units, prefix, depth)
        if not mapping and depth:
            print(f"{label}: нечего резать")
            continue
        rng = random.Random(SEED)
        pref = collections.Counter(cut for cut, _ in mapping.values())
        gen = generate(tb, stems, ends, mapping, pref, rng) if mapping else generate(tb, stems, ends, {}, pref, rng)
        hits, m = measure(gen)
        rows.append((label, hits, m, len(mapping)))
        print(f"{label}: {hits}/7 | срезано стемов {len(mapping)} | гапакс {m['hapax']:.1f} "
              f"длина {m['length']:.2f} h2 {m['h2']:.2f} топ {m['top10']:.1f} "
              f"внутри {m['within']:.2f} стык {m['boundary']:.3f}")
    if args.write:
        body = ["| разрез | в коридоре | срезано стемов | гапакс | длина | h2 | топ-10 | внутри | стык |",
                "|---|---|---|---|---|---|---|---|---|"]
        for label, hits, m, n in rows:
            body.append(f"| {label} | {hits}/7 | {n} | {m['hapax']:.1f} | {m['length']:.2f} | "
                        f"{m['h2']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | {m['boundary']:.3f} |")
        record = f"""# Что можно вырезать из стема без потерь

## Вопрос

Какие префиксы (qo-, o-, y-, ch-…) вычитаются из стема так, что числа не
портятся: остаток — снова стем, окончание выбирается по классу, а префикс
приклеивается обратно по наблюдаемой частоте.

## Предсказание

Разрез без потерь — это те префиксы, для которых числа совпадают с атомом
(в коридоре столько же мер, гапакс/топ-10 в пределах шума). Если разрез
ломает числа, префикс не отделяется от корня.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/stem_cuts.py`: стем режется на префикс и остаток,
если остаток снова стем; при генерации префикс возвращается. 30 000 слов,
seed 1, глифы.

## Числа

{chr(10).join(body)}

## Итог

Сравнение — в таблице: безопасные разрезы те, где в коридоре столько же мер,
сколько у атома.
"""
        results.write(results.DEVICE, "stem_cuts.md", record)
        print("запись: results/device/stem_cuts.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
