"""Цепь конкретных стемов соседних слов (без префиксов и классов).

Слово → стем (слово без последней выученной единицы). Проверяется, предсказывает
ли стем предыдущего слова стем следующего: CE порядка 1 на удержанной половине
против перемешанного контроля, на всём словаре и на топ-40 стемах.

    ./run -m scripts.experiments.classes.stem_chain

Пишет `results/device/stem_chain.md`.
"""
import collections
import itertools
import math
import random

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

SEED = 17
TOP = 40


def chain_ce(train: list[str], test: list[str], alpha: float = 0.5) -> float:
    uni = collections.Counter(train)
    bi = collections.Counter(itertools.pairwise(train))
    v = len(uni) + 1
    total = 0.0
    for a, b in itertools.pairwise(test):
        total -= math.log2((bi[(a, b)] + alpha) / (uni[a] + alpha * v))
    return total / max(1, len(test) - 1)


def run(label: str, seq: list[str]) -> list[str]:
    half = len(seq) // 2
    ce = chain_ce(seq[:half], seq[half:])
    rng = random.Random(SEED)
    null_seq = seq[:]
    rng.shuffle(null_seq)
    null = chain_ce(null_seq[:half], seq[half:])
    h = -sum((v / len(seq)) * math.log2(v / len(seq))
             for v in collections.Counter(seq).values())
    print(f"{label}: стемов {len(set(seq))}, слов {len(seq)}, H {h:.2f}, "
          f"CE {ce:.3f}, контроль {null:.3f}, выигрыш {null - ce:+.3f}")
    return [f"| {label} | {len(seq)} | {len(set(seq))} | {h:.2f} | {ce:.3f} | {null:.3f} | {null - ce:+.3f} |"]


def main() -> int:
    units = list(S.learned_units())
    words = corpus.manuscript()
    seq = []
    for w in words:
        p = TM.parts(w, units)
        if p and len(p) >= 2:
            seq.append("".join(p[:-1]))
    top = [st for st, _n in collections.Counter(seq).most_common(TOP)]
    seq_top = [st if st in set(top) else "<др>" for st in seq]
    rows = run("все стемы", seq) + run(f"топ-{TOP}", seq_top)
    bi = collections.Counter(itertools.pairwise(seq))
    print("частые переходы:", ", ".join(f"{a}→{b}" for (a, b), _ in bi.most_common(10)))

    record = f"""# Цепь стемов соседних слов

## Вопрос

Без префиксов и классов: предсказывает ли конкретный стем предыдущего слова
стем следующего?

## Предсказание

Если в рукописи есть повторяющиеся пары стемов (формулы, шаблоны), CE цепи
будет ниже перемешанного контроля; если нет — выигрыш около нуля.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/stem_chain.py`: стем = слово без последней
единицы; CE порядка 1 на удержанной половине против перемешанного контроля
(сид {SEED}), для всех стемов и для топ-{TOP} (остальные — «<др>»).

## Числа

| словарь | слов | стемов | H | CE | контроль | выигрыш |
|---|---|---|---|---|---|---|
{chr(10).join(rows)}

## Итог

Смотреть на «выигрыш»: положительный — соседний стем несёт информацию,
около нуля — порядок слов не выражается в повторах стемов.
"""
    results.write(results.DEVICE, "stem_chain.md", record)
    print("запись: results/device/stem_chain.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
