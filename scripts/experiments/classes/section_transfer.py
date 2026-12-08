"""Перенос морфологии между разделами: травник → фармацевтика (и обратно).

Таблицы «стем → окончание» строятся на одном разделе, генерируются слова
длиной с другой раздел, и сравниваются семь чисел с самим целевым разделом
(равный объём), а не только с общим коридором. Отдельно — с учётом диалекта
(A и B): если провал есть, он может быть диалектным, а не морфологическим.

    ./run -m scripts.experiments.classes.section_transfer

Пишет `results/device/section_transfer.md`.
"""

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import results
from scripts.mechanisms.generators import dialect_bands as DB
from scripts.mechanisms.generators import syllable_table as ST

MEASURES = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
SEED = 1


def words_of(lines: list[dict]) -> list[str]:
    return [w for line in lines for w in line["toks"]]


def by_section(lines: list[dict], section: str, hand: str | None = None) -> list[dict]:
    return [x for x in lines if x["section"] == section and (hand is None or x["currier"] == hand)]


def table(words: list[str]):
    units = list(ST.S.learned_units())
    tb = ST.Tables(words)
    stem, tail, end = TM.tables(words, units)
    return tb, stem, tail, end, units


def gen(tabs, count: int) -> list[str]:
    tb, stem, tail, end, _units = tabs
    return TM.generate(tb, stem, tail, end, 0.0, seed=SEED)[:count]


def compare(train: list[str], target: list[str], label: str) -> list[str]:
    n = min(len(train), len(target))
    train, target = train[:n], target[:n]
    tabs = table(train)
    g = gen(tabs, len(target))
    mt = M.metrics(target)
    mg = M.metrics(g)
    hits = [k for k in MEASURES if C.CORE_BAND[k][0] <= mg[k] <= C.CORE_BAND[k][1]]
    print(f"{label}: n={n} шт. {len(train)} / {len(target)} | в коридоре {len(hits)}/7 {hits}")
    for k in MEASURES:
        d = mg[k] - mt[k]
        print(f"  {k:10s} генератор {mg[k]:7.3f} цель {mt[k]:7.3f} Δ {d:+.3f}")
    return f"| {label} | {len(hits)}/7 | " + " | ".join(f"{mg[k]:.3f} / {mt[k]:.3f}" for k in MEASURES) + " |"


def main() -> int:
    lines = DB.load_lines()
    herbal = words_of(by_section(lines, "herbal"))
    pharma = words_of(by_section(lines, "pharmaceutical"))
    rows = [compare(herbal, pharma, "травник → фармацевтика"),
            compare(pharma, herbal, "фармацевтика → травник")]
    for hand in ("A", "B"):
        h = words_of(by_section(lines, "herbal", hand))
        p = words_of(by_section(lines, "pharmaceutical", hand))
        if len(h) >= 800 and len(p) >= 800:
            rows.append(compare(h, p, f"травник {hand} → фарма {hand} ({len(h)}/{len(p)} слов)"))
        else:
            rows.append(f"| травник {hand} → фарма {hand} | пропуск | A/B: {len(h)}/{len(p)} слов — мало данных |")
            print(f"травник {hand} → фарма {hand}: пропуск ({len(h)}/{len(p)} слов)")
    head = "| перенос | в коридоре | " + " | ".join(f"{k} ген/цель" for k in MEASURES) + " |"
    sep = "|---|---|" + "---|" * len(MEASURES)
    record = f"""# Перенос морфологии между разделами

## Вопрос

Таблицы «стем → окончание», построенные на одном разделе, предсказывают
формы другого? Или морфология у каждого раздела своя?

## Предсказание

Если морфология общая, генератор с травника попадёт в числа фармацевтики
(равный объём) по большинству мер; провал по отдельным мерам — предмет
диалекта A/B, а не морфологии.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/section_transfer.py`: таблицы на одном разделе,
слова длиной целевого, сравнение с самим целевым разделом и с коридором;
отдельные прогоны внутри диалектов A и B.

## Числа

{head}
{sep}
{chr(10).join(rows)}

## Итог

Смотреть на Δ в каждой мере: если генератор систематически ниже/выше цели —
это правило раздела, а не шум; диалектные прогоны показывают, объясняет ли
A/B разброс.
"""
    results.write(results.DEVICE, "section_transfer.md", record)
    print("запись: results/device/section_transfer.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
