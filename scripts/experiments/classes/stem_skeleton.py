"""Отделить лексику от морфологии: стемы как скелет, окончания как функция.

Слово = стем + окончание (последняя выученная единица). Если убрать окончания,
останется «скелет» текста: последовательность стемов. Вопрос — держится ли на
нём структура (переходы стемов, частоты) и насколько окончания ведут себя как
функциональные морфемы.

    ./run -m scripts.experiments.classes.stem_skeleton

Пишет `results/device/stem_skeleton.md`.
"""
import collections
import itertools
import math

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

N = 30000


def split(words, units):
    out = []
    for w in words:
        p = TM.parts(w, units)
        if p and len(p) >= 2:
            out.append(("".join(p[:-1]), p[-1]))
    return out


def main() -> int:
    units = list(S.learned_units())
    words = corpus.manuscript()[:N]
    pairs = split(words, units)
    stems = collections.Counter(st for st, _e in pairs)
    endings = collections.Counter(e for _st, e in pairs)
    per_stem = collections.defaultdict(collections.Counter)
    for st, e in pairs:
        per_stem[st][e] += 1

    invariant = sum(1 for st, c in per_stem.items() if len(c) == 1)
    multi = sorted(stems.items(), key=lambda kv: -kv[1])[:10]
    print(f"слов {len(words)} | стемов {len(stems)} | окончаний {len(endings)}")
    print(f"стемов с единственным окончанием: {invariant} ({invariant / len(stems):.1%})")
    print("окончания:", ", ".join(f"{e}:{n}" for e, n in endings.most_common(8)))
    h = -sum((n / sum(endings.values())) * math.log2(n / sum(endings.values()))
             for n in endings.values())
    print(f"энтропия окончаний: {h:.2f} бита")
    print("топ-стемы (частота, окончаний):",
          ", ".join(f"{st}:{n}/{len(per_stem[st])}" for st, n in multi))

    # скелет: стем→стем переходы по соседним словам
    seq = [st for st, _e in pairs]
    bi = collections.Counter(itertools.pairwise(seq))
    tot = sum(bi.values())
    mi = sum((n / tot) * math.log2((n / tot) / ((stems[a] / len(seq)) * (stems[b] / len(seq))))
             for (a, b), n in bi.items())
    print(f"MI(стем→стем) по соседним словам: {mi:.3f} бита")

    body = [
        f"- слов: {len(words)}",
        f"- стемов: {len(stems)}; окончаний: {len(endings)}",
        f"- стемов с одним окончанием: {invariant} ({invariant / len(stems):.1%})",
        f"- энтропия окончаний: {h:.2f} бита",
        f"- топ-8 окончаний: {', '.join(f'{e} {n}' for e, n in endings.most_common(8))}",
        f"- MI(стем → стем) между соседними словами: {mi:.3f} бита",
    ]
    record = f"""# Скелет: лексика отдельно от морфологии

## Вопрос

Если слово = стем + окончание, то, убрав окончания, получаем ли скелет, на
котором можно считать частоты и переходы — то есть заниматься частотным
анализом без ключа?

## Предсказание

Если морфология отделима, скелет сохранит структуру (переходы стемов выше
случайных), а окончания окажутся отдельным, маленьким инвентарём
функциональных морфем.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/stem_skeleton.py`: стем = слово без последней
выученной единицы; инвентарь стемов, профили окончаний, MI(стем→стем) по
соседним словам.

## Числа

{chr(10).join(body)}

## Итог

Смотреть на долю стемов с одним окончанием и на MI скелета: если оба высоки,
лексику и морфологию можно рассматривать по отдельности.
"""
    results.write(results.DEVICE, "stem_skeleton.md", record)
    print("запись: results/device/stem_skeleton.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
