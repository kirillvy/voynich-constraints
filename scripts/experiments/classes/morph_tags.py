"""Трёхслойный разбор (префикс, корень, окончание) + тег-анализ.

Закрытый список префиксов {qo, o, y, ch, l}: слово = префикс (0–1) + корень +
окончание (последняя выученная единица). Дальше окончания — теги, и меряется
их последовательность: энтропия, марковская цепь порядка 1 на удержанной
половине, и повторяемость окончаний у одного корня (парадигма) против
перемешанного контроля.

    ./run -m scripts.experiments.classes.morph_tags

Пишет `results/device/morph_tags.md`.
"""
import collections
import itertools
import math
import random

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

PREFIXES = ("qo", "o", "y", "ch", "l")
N = 30000
SEED = 17


def parse(words, units):
    out = []
    for w in words:
        p = TM.parts(w, units)
        if not p or len(p) < 2:
            continue
        root, end = "".join(p[:-1]), p[-1]
        pre = ""
        for u in PREFIXES:
            if root.startswith(u) and root[len(u):]:
                pre, root = u, root[len(u):]
                break
        out.append((pre, root, end))
    return out


def entropy(seq) -> float:
    c = collections.Counter(seq)
    n = sum(c.values())
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def chain_ce(train, test) -> float:
    """CE порядка 1 на тесте, с откатом к нулевому порядку."""
    uni = collections.Counter(train)
    bi = collections.Counter(itertools.pairwise(train))
    v = len(uni) + 1
    total = 0.0
    for a, b in itertools.pairwise(test):
        num = bi[(a, b)] + 0.5
        den = uni[a] + 0.5 * v
        total -= math.log2(num / den)
    return total / max(1, len(test) - 1)


def main() -> int:
    units = list(S.learned_units())
    words = corpus.manuscript()[:N]
    triples = parse(words, units)
    tags = [t for _p, _r, t in triples]
    roots = collections.Counter(r for _p, r, _e in triples)
    pre = collections.Counter(p for p, _r, _e in triples if p)
    pre_share = sum(pre.values()) / len(triples)
    print(f"слов {len(words)} | разборов {len(triples)} | корней {len(roots)} | "
          f"окончаний {len(set(tags))} | с префиксом {pre_share:.1%}")
    print("префиксы:", ", ".join(f"{u}:{n}" for u, n in pre.most_common()))

    half = len(tags) // 2
    print(f"H(тег) = {entropy(tags):.2f} бита")
    print(f"CE цепи 1-го порядка на второй половине: {chain_ce(tags[:half], tags[half:]):.3f} бита")
    rng = random.Random(SEED)
    shuffled = tags[:]
    rng.shuffle(shuffled)
    print(f"CE на перемешанных: {chain_ce(shuffled[:half], shuffled[half:]):.3f} бита")

    # парадигма: у корня, встретившегося k раз, сколько разных окончаний
    multi = [(r, n) for r, n in roots.items() if n >= 5]
    multi.sort(key=lambda kv: -kv[1])
    rng2 = random.Random(SEED)
    same = 0
    for r, n in multi:
        ents = [e for _p, rr, e in triples if rr == r]
        same += len(set(ents)) == 1
    null_same = 0
    for r, n in multi:
        ents = [rng2.choice(tags) for _ in range(n)]
        null_same += len(set(ents)) == 1
    print(f"корней с 5+ вхождениями: {len(multi)}; одно окончание: {same} "
          f"({same / max(1, len(multi)):.1%}); контроль {null_same / max(1, len(multi)):.1%}")

    body = [
        f"- слов: {len(words)}; разборов: {len(triples)}",
        f"- корней: {len(roots)}; окончаний-тегов: {len(set(tags))}",
        f"- слов с префиксом из закрытого списка: {pre_share:.1%}",
        f"- H(тег): {entropy(tags):.2f} бита",
        f"- CE цепи 1-го порядка (вторая половина): {chain_ce(tags[:half], tags[half:]):.3f} бита",
        f"- CE перемешанного контроля: {chain_ce(shuffled[:half], shuffled[half:]):.3f} бита",
        (f"- корней 5+ вхождений: {len(multi)}; с единственным окончанием {same} "
        f"({same / max(1, len(multi)):.1%}) против контроля {null_same / max(1, len(multi)):.1%}"),
    ]
    record = f"""# Трёхслойный разбор и тег-анализ

## Вопрос

Если слово = префикс (закрытый список) + корень + окончание, то окончания
образуют тег-последовательность. Есть ли в ней порядок (Марков) и парадигмы
(повтор корня с тем же окончанием), сравнимые с нулём?

## Предсказание

Если теги — функциональная морфология, цепь 1-го порядка предсказывает тест
лучше перемешанного контроля, а у частых корней окончание устойчивее, чем
при случайном назначении.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/morph_tags.py`: префиксы {", ".join(PREFIXES)},
корень — остальное без последней единицы, окончание — последняя единица;
энтропия тегов, CE цепи 1-го порядка на удержанной половине, контроли.

## Числа

{chr(10).join(body)}

## Итог

Смотреть на разрыв CE с контролем и на долю корней с устойчивым окончанием.
"""
    results.write(results.DEVICE, "morph_tags.md", record)
    print("запись: results/device/morph_tags.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
