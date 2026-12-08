"""Цепь классов соседних слов: префикс + класс корня как аналог части речи.

Слово → (префикс из {o, ch, qo, y, l} или «-», класс корня = последние две
буквы корня). Классы — маленький алфавит; проверяется, предсказывает ли класс
предыдущего слова класс следующего (CE цепи 1-го порядка против перемешанного
контроля), по всему корпусу, по разделам и по Currier A/B.

    ./run -m scripts.experiments.classes.class_chain

Пишет `results/device/class_chain.md`.
"""
import collections
import itertools
import math
import random

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import results
from scripts.lib.text import syllables as S
from scripts.mechanisms.generators import dialect_bands as DB

PREFIXES = ("o", "ch", "qo", "y", "l")
SEED = 17
TOP_CLASSES = 40


def word_class(w: str, units: list[str]) -> str | None:
    p = TM.parts(w, units)
    if not p or len(p) < 2:
        return None
    root = "".join(p[:-1])
    pre = "-"
    for u in PREFIXES:
        if root.startswith(u) and root[len(u):]:
            pre, root = u, root[len(u):]
            break
    return pre + "/" + root[-1:]


def chain_ce(train: list[str], test: list[str]) -> float:
    uni = collections.Counter(train)
    bi = collections.Counter(itertools.pairwise(train))
    v = len(uni) + 1
    total = 0.0
    for a, b in itertools.pairwise(test):
        total -= math.log2((bi[(a, b)] + 0.5) / (uni[a] + 0.5 * v))
    return total / max(1, len(test) - 1)


def shuffled(seq: list[str], rng: random.Random) -> list[str]:
    out = seq[:]
    rng.shuffle(out)
    return out


def report(label: str, classes: list[str]) -> list[str]:
    if len(classes) < 200:
        return [f"| {label} | мало | — | — |"]
    half = len(classes) // 2
    ce = chain_ce(classes[:half], classes[half:])
    rng = random.Random(SEED)
    null = chain_ce(shuffled(classes, rng)[:half], classes[half:])
    h = -sum((v / len(classes)) * math.log2(v / len(classes))
             for v in collections.Counter(classes).values())
    print(f"{label}: классов {len(set(classes))}, слов {len(classes)}, "
          f"H {h:.2f}, CE {ce:.3f}, контроль {null:.3f}, выигрыш {null - ce:+.3f}")
    return [f"| {label} | {len(classes)} | {len(set(classes))} | {h:.2f} | {ce:.3f} | {null:.3f} | {null - ce:+.3f} |"]


def top_transitions(classes: list[str], n: int = 12) -> str:
    bi = collections.Counter(itertools.pairwise(classes))
    collections.Counter(classes)
    ranked = sorted(bi.items(), key=lambda kv: -kv[1])[:n]
    return ", ".join(f"{a}→{b}" for (a, b), _ in ranked)


def main() -> int:
    units = list(S.learned_units())
    lines = DB.load_lines()
    all_classes = []
    per = collections.defaultdict(list)
    for line in lines:
        for w in line["toks"]:
            c = word_class(w, units)
            if not c:
                continue
            all_classes.append(c)
            per[line["section"]].append(c)
            per["currier " + line["currier"]].append(c)

    rows = []
    rows.extend(report("весь корпус", all_classes))
    rows.extend(report("herbal", per["herbal"]))
    rows.extend(report("pharmaceutical", per["pharmaceutical"]))
    rows.extend(report("stars", per["stars"]))
    rows.extend(report("biological", per["biological"]))
    rows.extend(report("currier A", per["currier A"]))
    rows.extend(report("currier B", per["currier B"]))
    print("частые переходы:", top_transitions(all_classes))

    head = "| разрез | слов | классов | H | CE | контроль | выигрыш |"
    record = f"""# Цепь классов соседних слов

## Вопрос

Если слово → (префикс, класс корня), предсказывает ли класс предыдущего
слова класс следующего? И одинаково ли это в разделах и диалектах?

## Предсказание

Если в рукописи есть синтаксический порядок, CE цепи 1-го порядка будет
заметно ниже перемешанного контроля; по разделам картина совпадёт.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/class_chain.py`: класс = префикс из закрытого
списка плюс последняя буква корня; CE порядка 1 на удержанной половине
против перемешанного контроля (сид {SEED}).

## Числа

{head}
|---|---|---|---|---|---|---|
{chr(10).join(rows)}

Частые переходы: {top_transitions(all_classes)}

## Итог

Смотреть на «выигрыш»: он и есть мера порядка между соседними классами.
"""
    results.write(results.DEVICE, "class_chain.md", record)
    print("запись: results/device/class_chain.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
