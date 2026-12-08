"""Что идёт после зачина: зачин — часть формулы или просто метка?

Для частых зачинов считается, насколько предсказуемо второе слово: H(второе)
против H(второе | зачин), доля повторов пар «зачин + второе», и чем зачин
отличается от обычного слова.

    ./run -m scripts.experiments.classes.openers_context

Пишет `results/device/openers_context.md`.
"""
import collections
import json
import math
import re

from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff
from scripts.lib.text.regexes import PUNCT

TOP = 12


def entropy(counter: collections.Counter) -> float:
    n = sum(counter.values())
    if not n:
        return 0.0
    return -sum((v / n) * math.log2(v / n) for v in counter.values())


def main() -> int:
    lines = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for row in fh:
            d = json.loads(row)
            if d.get("line_type") != "paragraph":
                continue
            raw = " ".join(ivtff.tokens(d.get("text_raw") or "")).strip()
            words = [w for w in re.split(PUNCT, raw) if w]
            if len(words) >= 3:
                lines.append(words)

    first = collections.Counter(ln[0] for ln in lines)
    second = collections.Counter(ln[1] for ln in lines)
    h2 = entropy(second)
    print(f"строк {len(lines)} | зачинов {len(first)} | H(второе) {h2:.2f} бита")

    rows = []
    for opener, n in first.most_common(TOP):
        nxt = collections.Counter(ln[1] for ln in lines if ln[0] == opener)
        cond = entropy(nxt)
        top = nxt.most_common(1)[0]
        repeat = top[1] / n
        print(f"{opener}: {n} строк | H(второе|зачин) {cond:.2f} | "
              f"чаще всего «{top[0]}» {repeat:.0%}")
        rows.append(f"| {opener} | {n} | {cond:.2f} | {top[0]} | {repeat:.0%} |")

    record = f"""# Контекст зачина

## Вопрос

Зачин — часть формулы (дальше предсказуемо) или просто метка начала записи?

## Предсказание

Если зачин — формула, H(второе|зачин) заметно ниже H(второе); если метка —
близко к общему распределению.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/openers_context.py`: строки-абзацы, H второго
слова по всем строкам и условная по зачину, топ-пара зачина.

## Числа

| зачин | строк | H(второе\\|зачин) | чаще всего | доля |
|---|---|---|---|---|
{chr(10).join(rows)}

Без условия H(второе) = {h2:.2f} бита.

## Итог

Сравнивать H(второе) и условные: насколько зачин сужает выбор следующего слова.
"""
    results.write(results.DEVICE, "openers_context.md", record)
    print("запись: results/device/openers_context.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
