"""Пересчёт восьми чисел на IVTFF-словах против text_clean.

    ./run -m scripts.experiments.classes.recount_ivtff --write

Пишет `results/device/recount_ivtff.md`.
"""
import json

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff


def main() -> int:
    clean, strict = [], []
    clean = corpus.manuscript()
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for row in fh:
            d = json.loads(row)
            if d.get("line_type") != "paragraph":
                continue
            strict += ivtff.tokens(d.get("text_raw") or "")
    a = M.metrics([T.to_glyphs(w) for w in clean])
    b = M.metrics([T.to_glyphs(w) for w in strict])
    rows = []
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        canon = C.GLYPH.get(k) if k in C.GLYPH else None
        rows.append(f"| {k} | {a[k]:.3f} | {b[k]:.3f} | {canon if canon else '-'} |")
        print(f"{k}: clean {a[k]:.3f} | ivtff {b[k]:.3f} | канон {canon}")
    results.write(results.DEVICE, "recount_ivtff.md", f"""# Пересчёт на IVTFF-словах

## Вопрос

Насколько канонические числа зависят от токенизации (text_clean против text_raw).

## Статус

наблюдение

## Что сделано

`scripts/lib/text/ivtff.py` + `scripts/experiments/classes/recount_ivtff.py`:
восемь чисел на глифах для двух токенизаций, рядом — канон `canon.GLYPH`.

## Числа

| мера | text_clean | ivtff | канон |
|---|---|---|---|
{chr(10).join(rows)}

## Итог

Сдвиг стыка и типов показывает, где токенизация влияет на выводы.
""")
    print("запись: results/device/recount_ivtff.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
