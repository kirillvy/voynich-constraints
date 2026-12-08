"""Стабильность трёх схем по сидам: ручные слоги, алломорфные стемы, префикс+стем+окончание.

Каждая схема генерирует 30 000 слов на сидах 1–8, числа считаются на глифах,
и считается, сколько сидов попадает в коридор по каждой мере.

    ./run -m scripts.experiments.classes.seed_stability

Пишет `results/device/seed_stability.md`.
"""
import statistics

from scripts.experiments.classes import stem_inner as SI
from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S
from scripts.mechanisms.generators import syllable_table as ST

COUNT = 30000
SEEDS = range(1, 9)
MEASURES = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")


def hits(words: list[str]) -> set[str]:
    m = M.metrics([T.to_glyphs(w) for w in words])
    return {k for k in MEASURES if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]}


def main() -> int:
    words = corpus.manuscript()
    units = list(S.learned_units())
    st = ST.Tables(words)

    tm_units = list(S.learned_units())
    tb = ST.Tables(words)
    tm_stem, tm_tail, tm_end = TM.tables(words, tm_units)
    si_stems, si_ends, si_prefixes = SI.build(words, tm_units)

    rows = []
    for name, make in (
        ("слоги (ручные 70)", lambda s: ST.sample(st, COUNT, seed=s)),
        ("алломорфы (стем+класс)", lambda s: TM.generate(tb, tm_stem, tm_tail, tm_end, 0.0, seed=s)),
        ("префикс+стем+окончание", lambda s: SI.generate(tb, si_stems, si_ends, si_prefixes, 0.5, tm_units, COUNT, s)),
    ):
        per = [hits(make(s)) for s in SEEDS]
        rows.append((name, per))
        allhits = [len(h) for h in per]
        print(f"{name}: сиды 1–8: {allhits} — среднее {statistics.mean(allhits):.2f}, "
              f"медиана {statistics.median(allhits):.0f}")

    body = ["| схема | сиды 1–8 (попаданий из 7) | среднее | всегда в коридоре |", "|---|---|---|---|"]
    for name, per in rows:
        counts = [len(h) for h in per]
        always = [k for k in MEASURES if all(k in h for h in per)]
        body.append(f"| {name} | {', '.join(map(str, counts))} | {statistics.mean(counts):.2f} | "
                    f"{', '.join(always) if always else '—'} |")

    record = f"""# Стабильность схем по сидам

## Вопрос

Три схемы дают 7/7 (или близко) на одном сиде. Насколько результат держится
при смене сида?

## Предсказание

Чем глубже разложение (больше скрытых выборов), тем больше разброс:
слоги и алломорфы стабильнее, префикс+стем+окончание — нет.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/seed_stability.py`: 30 000 слов, сиды 1–8,
семь чисел на глифах у каждой схемы.

## Числа

{chr(10).join(body)}

## Итог

Смотреть на «всегда в коридоре»: меры, которые держатся на всех сидах, —
устойчивая часть описания; меры, которые прыгают, — подгонка.
"""
    results.write(results.DEVICE, "seed_stability.md", record)
    print("запись: results/device/seed_stability.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
