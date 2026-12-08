"""Позиционные классы: что стоит в начале, середине и конце строки.

Для каждой строки берутся первое, второе, последнее и предпоследнее слова
(и все остальные как «середина»). У слова считаются префикс (из закрытого
списка), окончание-тег и стем; сравнивается доля префиксов/тегов в позициях
с общим распределением.

    ./run -m scripts.experiments.classes.position_classes

Пишет `results/device/position_classes.md`.
"""

import collections

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

PREFIXES = ("o", "ch", "qo", "y", "l")


def split(word: str, units: list[str]):
    p = TM.parts(word, units)
    if not p or len(p) < 2:
        return None
    root, end = "".join(p[:-1]), p[-1]
    pre = "-"
    for u in PREFIXES:
        if root.startswith(u) and root[len(u) :]:
            pre, root = u, root[len(u) :]
            break
    return pre, root, end


def main() -> int:
    units = list(S.learned_units())
    lines = [[w for w in ln if w] for ln in corpus.manuscript_lines()]
    slots = collections.defaultdict(list)
    total = []
    for ln in lines:
        if len(ln) < 3:
            continue
        arr = [split(w, units) for w in ln]
        if any(a is None for a in arr):
            continue
        total.extend(arr)
        slots["первое"].append(arr[0])
        slots["второе"].append(arr[1])
        slots["предпоследнее"].append(arr[-2])
        slots["последнее"].append(arr[-1])
        for a in arr[2:-2]:
            slots["середина"].append(a)

    print(f"строк {len(lines)} | слов {len(total)}")
    rows = []
    for name in ("первое", "второе", "середина", "предпоследнее", "последнее"):
        arr = slots[name]
        if not arr:
            continue
        pre = collections.Counter(p for p, _r, _e in arr)
        end = collections.Counter(e for _p, _r, e in arr)
        qo = pre["qo"] / len(arr)
        o = pre["o"] / len(arr)
        top_end = end.most_common(1)[0]
        print(
            f"{name}: n={len(arr)} qo {qo:.1%} o {o:.1%} | топ-тег {top_end[0]} {top_end[1] / len(arr):.1%}"
        )
        rows.append(
            f"| {name} | {len(arr)} | {qo:.1%} | {o:.1%} | {top_end[0]} | {top_end[1] / len(arr):.1%} |"
        )

    firsts = [a[1] for a in slots["первое"]]
    collections.Counter(p for p, _r, _e in slots["первое"])
    tops = collections.Counter(firsts)
    print("топ первых стемов:", ", ".join(f"{s}:{n}" for s, n in tops.most_common(8)))
    print(f"уникальных первых стемов: {len(tops)} из {len(firsts)}")

    record = f"""# Позиционные классы

## Вопрос

Отличаются ли начало, середина и конец строки по префиксам и окончаниям?
Если да — это шаблоны, которые можно обстукивать без ключа.

## Предсказание

Начало строки должно отличаться (зачины/формулы), конец — возможно, тоже;
середина ближе к общему распределению.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/position_classes.py`: по каждой строке берутся
первое, второе, предпоследнее и последнее слова, остальные — «середина»;
считаются доли префиксов и топ-тег.

## Числа

| позиция | слов | qo | o | топ-тег | доля |
|---|---|---|---|---|---|
{chr(10).join(rows)}

Топ первых стемов: {", ".join(f"{s} {n}" for s, n in tops.most_common(8))};
уникальных первых стемов {len(tops)} из {len(firsts)}.

## Итог

Смотреть на контраст позиций: доля qo/o и теги в начале против середины.
"""
    results.write(results.DEVICE, "position_classes.md", record)
    print("запись: results/device/position_classes.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
