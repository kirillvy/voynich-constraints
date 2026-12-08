"""Инвентарь зачинов строк по разделам и Currier A/B.

Зачин — первое слово строки (в EVA, без тегов). Считается, какие зачины
повторяются, отличаются ли они по разделам и диалектам.

    ./run -m scripts.experiments.classes.openers

Пишет `results/device/openers.md`.
"""
import collections
import json
import re

from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff
from scripts.lib.text.regexes import PUNCT

TOP = 5


def main() -> int:
    by = collections.defaultdict(list)
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("line_type") != "paragraph":
                continue
            raw = " ".join(ivtff.tokens(d.get("text_raw") or "")).strip()
            words = [w for w in re.split(PUNCT, raw) if w]
            if not words:
                continue
            sec = d.get("section") or "?"
            cur = d.get("currier_language") or "?"
            by[(sec, cur)].append(words[0])

    rows = []
    for (sec, cur), firsts in sorted(by.items()):
        if len(firsts) < 40:
            continue
        c = collections.Counter(firsts)
        top = c.most_common(TOP)
        share = sum(n for _w, n in top) / len(firsts)
        print(f"{sec}/{cur}: строк {len(firsts)} | разных {len(c)} | топ-5 {share:.0%} | "
              + ", ".join(f"{w} {n}" for w, n in top))
        rows.append(f"| {sec} / {cur} | {len(firsts)} | {len(c)} | {share:.0%} | "
                    + ", ".join(f"{w} {n}" for w, n in top) + " |")

    all_firsts = [w for v in by.values() for w in v]
    overall = collections.Counter(all_firsts).most_common(10)
    print("общий топ:", ", ".join(f"{w} {n}" for w, n in overall))

    record = f"""# Зачины строк по разделам и диалектам

## Вопрос

Один ли инвентарь зачинов у разделов и у Currier A/B, или у каждого свой?

## Предсказание

Если зачины — формулы, у разделов будут частично совпадать, частично
различаться; A/B, возможно, различаются сильнее.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/openers.py`: первое слово каждой строки-абзаца,
разбивка по (раздел, Currier), топ-5 и доля топ-5.

## Числа

| раздел / Currier | строк | разных | топ-5 | зачины |
|---|---|---|---|---|
{chr(10).join(rows)}

Общий топ-10: {", ".join(f"{w} {n}" for w, n in overall)}.

## Итог

Смотреть, совпадают ли зачины между разделами: общий зачин = общая формула,
разные = раздел диктует свой набор.
"""
    results.write(results.DEVICE, "openers.md", record)
    print("запись: results/device/openers.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
