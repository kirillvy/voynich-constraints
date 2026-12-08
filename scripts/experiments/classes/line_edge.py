"""Стык по позиции в строке: где он гаснет и чем кончается строка.

Считает boundary на каждой позиции пары внутри строки, на последней паре,
и профиль финальных букв последнего слова строки против тела.

    ./run -m scripts.experiments.classes.line_edge --write
"""
import collections
import json
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text.regexes import PUNCT


def lines() -> list[list[str]]:
    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for row in fh:
            d = json.loads(row)
            if d.get("line_type") != "paragraph":
                continue
            ws = [w.lower() for w in re.split(PUNCT, d.get("text_clean") or "") if w]
            if ws:
                out.append(ws)
    return out


def bd(pairs):
    return M.boundary_pairs([(T.to_glyphs(a), T.to_glyphs(b)) for a, b in pairs])


def main() -> int:
    lines_ = lines()
    rows = []
    for p in range(9):
        pr = [(ln[p], ln[p + 1]) for ln in lines_ if len(ln) > p + 1]
        if len(pr) < 300:
            continue
        rows.append(f"| {p + 1}–{p + 2} | {len(pr)} | {bd(pr):.3f} |")
    pr = [(ln[-2], ln[-1]) for ln in lines_ if len(ln) > 2]
    last = bd(pr)
    lf = collections.Counter(ln[-1][-1] for ln in lines_ if ln)
    body = collections.Counter(w[-1] for ln in lines_ for w in ln)
    n1, n2 = sum(lf.values()), sum(body.values())
    record = f"""# Конец строки: затухание стыка и финальные буквы

## Вопрос

Насколько затухает связь к концу строки и отличается ли последнее слово
строки от тела?

## Предсказание

Если конец строки — реальная граница, стык на последней паре ниже, а
последнее слово — другого класса (маркер/паддинг).

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/line_edge.py`: boundary на каждой позиции пары,
на последней паре, распределение финальной буквы последнего слова против тела.

## Числа

| позиция пары | пар | стык |
|---|---|---|
{chr(10).join(rows)}
| последняя пара | {len(pr)} | {last:.3f} |

Финальные буквы последнего слова строки: {", ".join(f"{c} {lf[c] / n1:.0%}" for c, _ in lf.most_common(4))}.
Финальные буквы тела: {", ".join(f"{c} {body[c] / n2:.0%}" for c, _ in body.most_common(4))}.

## Итог

Смотреть на спад от позиции 2–3 к концу и на перевес `m` в финале.
"""
    results.write(results.DEVICE, "line_edge.md", record)
    print("ok", f"last {last:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
