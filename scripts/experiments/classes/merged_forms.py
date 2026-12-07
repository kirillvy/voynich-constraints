"""64 слога с позиционной формой: правило вместо монетки.

Шесть краевых пар (`te/in`, `cph/edy`, `q/ir`, `fch/ed`, `cfh/eky`, `fsh/eb`)
могут быть позиционными формами одних слогов; тогда таблица — 64×64, а форма
выбирается позицией. Генератор по умолчанию кидает монетку в середине;
проверяем, что даёт правило (середина = начальная форма, = конечная, = монетка).

Запуск: ./run -m scripts.experiments.classes.merged_forms --write
"""

import sys

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from voynich_syllables import Tables, generate

COUNT = 30_000
SEED = 1


def measure(words) -> dict[str, float]:
    return M.metrics([T.to_glyphs(w) for w in words])


def hits(m: dict[str, float]) -> list[str]:
    return [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]


def line(name: str, m: dict[str, float]) -> str:
    h = hits(m)
    return (
        f"{name}: {len(h)}/7 {h} | длина {m['length']:.2f} гапакс {m['hapax']:.1f} "
        f"h2 {m['h2']:.2f} продолж {m['succ']:.2f} топ {m['top10']:.1f} "
        f"внутри {m['within']:.2f} стык {m['boundary']:.3f}"
    )


def main(argv: list[str] | None = None) -> None:
    rows = []
    words70 = generate(Tables(), count=COUNT, seed=SEED)
    m70 = measure(words70)
    rows.append(("70 слогов (все формы)", m70))
    print(line(rows[-1][0], m70))

    for p_mid in (0.0, 0.5, 1.0, 0.25):
        words = generate(Tables(merged=True), count=COUNT, seed=SEED, p_mid=p_mid)
        m = measure(words)
        rows.append(
            (
                f"64 слога, середина: {'начальная' if p_mid == 0 else 'конечная' if p_mid == 1 else f'монетка {p_mid:.0%}'}",
                m,
            )
        )
        print(line(rows[-1][0], m))

    best = max(rows, key=lambda r: len(hits(r[1])))
    print(f"лучший: {best[0]} — {len(hits(best[1]))}/7")

    if "--write" in sys.argv[1:]:
        text = "\n".join(
            "| "
            + name
            + " | "
            + f"{len(hits(m))}/7 | "
            + " | ".join(
                f"{m[k]:.3f}" if k == "boundary" else f"{m[k]:.2f}"
                for k in (
                    "length",
                    "hapax",
                    "h2",
                    "succ",
                    "top10",
                    "within",
                    "boundary",
                )
            )
            + " |"
            for name, m in rows
        )
        from scripts.lib.out import results

        doc = f"""# 64 слога: позиционная форма вместо монетки

## Вопрос

Если шесть краевых пар — позиционные формы одних слогов, даёт ли правило
выбора формы (начальная/конечная/монетка) не хуже 5/7 у набора из 70?

## Предсказание

Позиционное правило (начальная в середине или конечная) должно быть не хуже
монетки; лучший вариант — не хуже 5/7.

## Числа

| вариант | коридор | длина | гапакс | h2 | продолж | топ-10 | внутри | стык |
|---|---|---|---|---|---|---|---|---|
{text}

## Итог

Смотреть по числу попаданий: если ни один вариант 64 не дотягивает до 70,
гипотеза позиционных форм не подтверждается на числах.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.merged_forms --write
```
"""
        results.write("device", "merged_forms.md", doc)


if __name__ == "__main__":
    main()
