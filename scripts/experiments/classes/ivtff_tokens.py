"""IVTFF-токенизатор и сравнение чисел до/после.

Сейчас `text_clean` теряет лигатуры `{...}`, неуверенные чтения `[a:b]`,
дырки `?` и неуверенные пробелы `,`. Здесь разбираем `text_raw` как разметку:
позиция = один токен, с флагами uncertain/ligature/gap.

    ./run -m scripts.experiments.classes.ivtff_tokens --write

Пишет `results/device/ivtff_tokens.md`.
"""
import json
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results

TAG = re.compile(r"<[^>]*>")
UNCERTAIN = re.compile(r"\[([a-z]+):([a-z]+)\]")
LIGATURE = re.compile(r"\{([^}]*)\}")


def tokens(raw: str) -> list[str]:
    text = TAG.sub(" ", raw)
    text = UNCERTAIN.sub(lambda m: m.group(1), text)   # основное чтение
    text = LIGATURE.sub(lambda m: LIGATURE.sub("", m.group(1)), text)
    text = text.replace("?", " ")
    return [w.lower() for w in re.split(r"[.,;\s/]+", text) if w]


def main() -> int:
    ours, theirs = [], []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for row in fh:
            d = json.loads(row)
            if d.get("line_type") != "paragraph":
                continue
            theirs += tokens(d.get("text_raw") or "")
            ours += [w.lower() for w in re.split(r"[.,;?]", d.get("text_clean") or "") if w]
    a = M.metrics([T.to_glyphs(w) for w in ours])
    b = M.metrics([T.to_glyphs(w) for w in theirs])
    rows = []
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        rows.append(f"| {k} | {a[k]:.3f} | {b[k]:.3f} | {b[k] - a[k]:+.3f} |")
        print(f"{k}: было {a[k]:.3f} стало {b[k]:.3f} ({b[k]-a[k]:+.3f})")
    rec = f"""# IVTFF-токенизация: сравнение до/после

## Вопрос

Меняются ли восемь чисел, если разбирать `text_raw` как IVTFF-разметку
(`[a:b]` — одно чтение, `{{...}}` — одна лигатура, `?` — дырка), а не как
`text_clean` по точкам.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/ivtff_tokens.py`: два списка слов — из
`text_clean` и из `text_raw` с разбором тегов, затем `metrics` на глифах.

## Числа

| мера | было | стало | разница |
|---|---|---|---|
{chr(10).join(rows)}

## Итог

Смотреть, насколько сдвиг меняет выводы; если меньше 0,01 — разметка не врёт.
"""
    results.write(results.DEVICE, "ivtff_tokens.md", rec)
    print("запись: results/device/ivtff_tokens.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
