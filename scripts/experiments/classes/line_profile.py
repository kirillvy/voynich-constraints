"""Профиль строки: где слова связаны сильнее — в начале, середине или конце.

Для длинных строк (>= 8 слов) считается MI между соседними словами на
позициях 1–2, 2–3, 3–4, середина, −4–−3, −3–−2, −2–−1 и на стыке строк.
Нуль-модель — перемешивание второго слова внутри той же позиции (6 раз, seed 17),
т.е. сравнение с текстом с тем же составом слов, но без порядка.

Контроль — те же прогоны на чужих корпусах, нарезанных по width=9 слов.

    ./run -m scripts.experiments.classes.line_profile

Пишет `results/mechanisms/boundary/line_profile.md`.
"""
import collections
import itertools
import math
import random

from scripts.lib.out import corpora, results

CASE = "mechanisms"
NAME = "boundary/line_profile.md"
MIN_LEN = 8
SHUFFLES = 6
SEED = 17
KEYS = ("manuscript", "cucina", "pliny", "dante", "medlat")
POSITIONS = ("1–2", "2–3", "3–4", "середина", "−4–−3", "−3–−2", "−2–−1")


def mi(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    if not n:
        return 0.0
    left = collections.Counter(a for a, _ in pairs)
    right = collections.Counter(b for _, b in pairs)
    both = collections.Counter(pairs)
    return sum(c / n * math.log2(c * n / (left[a] * right[b])) for (a, b), c in both.items())


def corrected(pairs: list[tuple[str, str]]) -> float:
    """MI минус среднее по перемешанным парам (порядок не важен)."""
    if not pairs:
        return 0.0
    rng = random.Random(SEED)
    xs = [a for a, _ in pairs]
    ys = [b for _, b in pairs]
    nulls = []
    for _ in range(SHUFFLES):
        rng.shuffle(ys)
        nulls.append(mi(list(zip(xs, ys))))
    return mi(pairs) - sum(nulls) / len(nulls)


def profile(lines: list[list[str]]) -> dict[str, float]:
    long_ = [ln for ln in lines if len(ln) >= MIN_LEN]
    pos: dict[str, list[tuple[str, str]]] = {k: [] for k in POSITIONS}
    cross: list[tuple[str, str]] = []
    for ln in long_:
        pos["1–2"].append((ln[0], ln[1]))
        pos["2–3"].append((ln[1], ln[2]))
        pos["3–4"].append((ln[2], ln[3]))
        pos["−4–−3"].append((ln[-4], ln[-3]))
        pos["−3–−2"].append((ln[-3], ln[-2]))
        pos["−2–−1"].append((ln[-2], ln[-1]))
        for i in range(3, len(ln) - 3):
            pos["середина"].append((ln[i], ln[i + 1]))
    for a, b in itertools.pairwise(long_):
        cross.append((a[-1], b[0]))
    out = {k: corrected(v) for k, v in pos.items()}
    out["стык строк"] = corrected(cross)
    out["_n"] = len(long_)
    out["_n_cross"] = len(cross)
    return out


def concentration(lines: list[list[str]]) -> list[tuple[str, float]]:
    """Доля топ-10 типов на позициях первое / второе / третье / −3 / −2 / последнее."""
    long_ = [ln for ln in lines if len(ln) >= MIN_LEN]
    slots = {
        "первое": [ln[0] for ln in long_],
        "второе": [ln[1] for ln in long_],
        "третье": [ln[2] for ln in long_],
        "−3": [ln[-3] for ln in long_],
        "−2": [ln[-2] for ln in long_],
        "последнее": [ln[-1] for ln in long_],
    }
    out = []
    for name, words in slots.items():
        c = collections.Counter(words)
        n = len(words)
        top = sum(v for _, v in c.most_common(10)) / n
        out.append((name, top))
    return out


def main() -> int:
    rows = []
    conc = []
    for key in KEYS:
        lines = corpora.load_lines(key, width=9 if key != "manuscript" else None)
        p = profile(lines)
        label = "рукопись" if key == "manuscript" else key
        print(f"{label}: строк {p['_n']}, стыков {p['_n_cross']}")
        for k in POSITIONS + ("стык строк",):
            print(f"  {k:10s} {p[k]:+.3f}")
            rows.append((label, k, p[k]))
        for name, share in concentration(lines):
            conc.append((label, name, share))
        print()

    body = ["| корпус | позиция | MI − нуль |", "|---|---|---|"]
    for label, k, v in rows:
        body.append(f"| {label} | {k} | {v:+.3f} |")
    body.append("")
    body.append("| корпус | позиция | доля топ-10 |")
    body.append("|---|---|---|")
    for label, name, share in conc:
        body.append(f"| {label} | {name} | {100 * share:.0f}% |")
    record = f"""# Профиль строки: где слова связаны сильнее

## Вопрос

Связь между соседними словами — краевой эффект или каркас: пики в начале и в
конце строки, провал в середине?

## Предсказание

Если каркас, у рукописи будут внутренние пики (2–3 и −3–−2) выше середины,
а у прозы профиль плоский или растёт к краям. Если краевой эффект — пики на 1–2
и −2–−1, а не внутри.

## Статус

опыт

## Что сделано

`scripts/experiments/classes/line_profile.py`: строки длиной ≥ {MIN_LEN} слов,
MI между соседними словами на позициях, нуль — перемешивание второго слова
внутри позиции ({SHUFFLES} раз, seed {SEED}). Контроль — четыре чужих корпуса,
нарезанных по {9} слов.

Минус: MI считается по словам, а не по буквам, поэтому с `metrics.boundary`
напрямую не сравним; сравнимы только профили между корпусами.

## Числа

{chr(10).join(body)}

## Итог

Смотреть, где пики и совпадают ли они у прозы.
"""
    results.write(CASE, NAME, record)
    print("запись:", results.path(CASE, NAME))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
