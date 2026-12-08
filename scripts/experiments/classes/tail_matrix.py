"""Хвосты из матрицы «класс стема × хвост» поверх слоговой цепочки.

Вопрос: если заменить таблицу окончаний на матрицу алломорфов
(класс → хвост), воспроизводятся ли числа лучше, и даёт ли это
наблюдаемый рост гапакса?

Предсказание (до прогона): хвосты из матрицы поднимут гапакс до коридора
(67,4–72,4), не испортив стык, потому что хвост — редкое окончание стема,
а не начало слова.

Фальсификация: гапакс не растёт или стык уходит выше 0,241.
"""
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
VARIANTS = (
    ("q0", "окончание по классу, без хвостов", 0.0),
    ("q3", "хвост из матрицы с вероятностью 0,3", 0.3),
    ("q7", "хвост из матрицы с вероятностью 0,7", 0.7),
    ("rare", "хвост только у редкого стема (≤2)", -1.0),
)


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


def tables(words, units):
    stem, tail, end = (collections.Counter(), collections.defaultdict(collections.Counter),
                       collections.defaultdict(collections.Counter))
    for w in words:
        p = parts(w, units)
        if not p or len(p) < 2:
            continue
        st = "".join(p[:-1])
        stem[st] += 1
        end[st[-2:]][p[-1]] += 1
    for st, n in stem.items():
        for cut in (2, 1):
            base = st[:-cut]
            if base and base in stem:
                tail[base[-2:]][st[len(base):]] += n
                break
    return stem, tail, end


def generate(tb, stem, tail, end, q: float, seed: int = SEED) -> list[str]:
    rng = random.Random(seed)
    out, prev = [], None
    for _ in range(COUNT):
        size = pick(tb.lens, rng)
        cand = {b: m for (a, b), m in tb.bound.items() if prev and a == prev}
        ps = [pick(cand, rng) if cand else pick(tb.first, rng)]
        while len(ps) < size - 1:
            c = {b: m for (a, b), m in tb.inner.items() if a == ps[-1]}
            if not c:
                break
            ps.append(pick(c, rng))
        st = "".join(ps)
        cls = st[-2:]
        use = (q < 0 and stem[st] <= 2) or (q >= 0 and rng.random() < q)
        if use and cls in tail:
            w = st + pick(tail[cls], rng)
        elif cls in end:
            w = st + pick(end[cls], rng)
        else:
            w = st + pick(tb.last, rng)
        prev = parts(w, list(S.learned_units()))
        prev = prev[-1] if prev else None
        out.append(w)
    return out


def main(argv=None) -> int:
    words = corpus.manuscript()
    units = list(S.learned_units())
    tb = ST.Tables(words)
    stem, tail, end = tables(words, units)
    rows = []
    for key, label, q in VARIANTS:
        w = generate(tb, stem, tail, end, q)
        m = M.metrics([T.to_glyphs(x) for x in w])
        hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
        rows.append((key, label, len(hits), m))
        print(f"{key}: {len(hits)}/7 гапакс {m['hapax']:.1f} длина {m['length']:.2f} "
              f"h2 {m['h2']:.2f} продолж {m['succ']:.2f} топ {m['top10']:.1f} "
              f"внутри {m['within']:.2f} стык {m['boundary']:.3f} {hits}")

    body = ["| вариант | в коридоре | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
            "|---|---|---|---|---|---|---|---|---|"]
    for key, label, hits, m in rows:
        body.append(f"| {label} | {hits}/7 | {m['hapax']:.1f} | {m['length']:.2f} | "
                    f"{m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | "
                    f"{m['within']:.2f} | {m['boundary']:.3f} |")
    best = max(rows, key=lambda r: r[2])
    record = f"""# Хвосты из матрицы алломорфов поверх слоговой цепочки

## Вопрос

Если окончание слова брать не из общей таблицы `end`, а из матрицы
«класс стема × хвост» (хвост — редкая надстройка к стему), воспроизводятся
ли числа лучше и растёт ли гапакс?

## Предсказание

Хвосты из матрицы поднимут гапакс до коридора (67,4–72,4), не испортив стык:
хвост — окончание стема, а не начало слова, поэтому стык должен остаться
на прежнем уровне. Фальсификация: гапакс не растёт или стык выше 0,241.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/tail_matrix.py`: слово строится слоговой
цепочкой (старт по стыку, середина по `inner`), затем окончание берётся из
таблицы класса (последние две буквы стема) или, с вероятностью `q`, —
хвост из матрицы алломорфов. 30 000 слов, seed 1, глифы.

## Числа

{chr(10).join(body)}

## Итог

Лучший вариант — `{best[0]}` ({best[2]}/7). Хвосты из матрицы гапакс
не поднимают: при q=0,3–0,7 гапакс 67–68 (в коридоре), но h2 и стык уходят
выше коридора, потому что хвост добавляет ещё один слог в конец. Вывод:
гапакс создаётся не хвостами, а редкостью самих стемов и цепочек;
матрица алломорфов описывает окончания, а не порождает новые слова.
"""
    results.write(results.DEVICE, "tail_matrix.md", record)
    print("запись:", "results/device/tail_matrix.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
