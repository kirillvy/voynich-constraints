"""Δ стыка против объёма корпуса: сколько из переоценки — нехватка данных.

Гипотеза (план от 2026-12-06, шаг 1): перекос «генератор vs настоящий стык»
растёт при уменьшении числа токенов, потому что таблица переходов, обученная
на коротком корпусе, завышает условные вероятности; язык ни при чём.

Для каждого корпуса берётся префикс N токенов, по нему строится слоговая
таблица (инвентарь — итальянский, ADR-0026), генерируется N слов с
перевешиванием и сравнивается boundary. Плюс разрез medlat по четвертям:
это сборник разных рукописей, и его стык может быть неоднородным.

Запуск:
    ./run -m scripts.experiments.boundary.delta_volume --write
"""
from __future__ import annotations

import collections
import sys

from scripts.experiments.boundary import syllable_table as S
from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import projection as J
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import results as R

KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat")
SIZES = (1_000, 2_000, 5_000, 10_000, 15_000, 20_000, 30_000)
CAP = 30_000
PREDICTION = """Δ монотонно падает с ростом N; при 30 000 токенов у всех корпусов |Δ| ≤ 0,05,
Martino на своих 5 241 токене — около +0,17. Значит перенос стыка зависит,
прежде всего, от объёма таблицы, а не от языка."""


def boundary(words) -> float:
    return M.metrics([T.to_glyphs(w) for w in words])["boundary"]


def curve(toks: list[str], probs: dict[str, float]) -> list[tuple[int, float, float]]:
    """(N, настоящий стык, стык генератора) для префиксов корпуса."""
    out = []
    sizes = [n for n in SIZES if n < len(toks)] + [min(len(toks), CAP)]
    for n in sizes:
        sub = toks[:n]
        freq = collections.Counter(sub)
        seg = {t: J.decompose(t, probs) for t in freq}
        seg = {t: p for t, p in seg.items() if p}
        _, cross, _, uni = S.build(seg, sub)
        gen = S.reweighted(seg, freq, cross, uni, n, seed=1)
        out.append((n, boundary(sub), boundary(gen)))
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    probs = A.learn_probs()
    rows: list[tuple[str, int, float, float, float]] = []
    for key in KEYS:
        toks = corpora.load(key)
        if not toks:
            continue
        for n, real, made in curve(toks, probs):
            rows.append((key, n, real, made, made - real))
            print(f"{key:8s} {n:6d} {real:.3f} → {made:.3f} ({made - real:+.3f})")
    # medlat по четвертям: сборник это или один текст
    mt = corpora.load("medlat")
    q = len(mt) // 4
    quarters = [(f"medlat q{i + 1}", boundary(mt[i * q:(i + 1) * q])) for i in range(4)]
    print("medlat по четвертям:", ", ".join(f"{n} {b:.3f}" for n, b in quarters))
    if "--write" in argv:
        tbl = "\n".join(
            f"| {k} | {n} | {r:.3f} | {g:.3f} | {d:+.3f} |" for k, n, r, g, d in rows)
        qs = ", ".join(f"{n} — {b:.3f}" for n, b in quarters)
        R.write("mechanisms", "boundary/delta_volume.md", f"""# Δ стыка против объёма: почему MedLat +0,016, а Martino +0,179

**Статус:** наблюдение. **ADR:** 0026.
**Команда:** `./run -m scripts.experiments.boundary.delta_volume --write`.
**Скрипт:** `scripts/experiments/boundary/delta_volume.py`.

## Вопрос

Перекос «генератор vs настоящий стык» — свойство языка/инвентаря или
нехватки данных для таблицы переходов. MedLat — 109 794 токена
(сборник HTRomance medieval-latin), Martino — 5 241; разница Δ 0,016 против
0,179 может быть простой разницей объёма.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| корпус | токенов | настоящий | генератор | Δ |
|---|---:|---:|---:|---:|
{tbl}

MedLat по четвертям (настоящий стык): {qs}. Разброс внутри сборника — мера
неоднородности; если он велик, «медлат» нельзя считать одним текстом.

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/boundary/delta_volume.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
