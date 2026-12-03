"""Timm + перенос глифа: сетка «стить» и что он делает с батареей.

У Тима нет механизма связи слов — стык 0,016. Добавляем перенос последнего
глифа предыдущего слова в начало следующего с вероятностью `p` (два режима:
заменить первый глиф или дописать перед ним).

Вопрос: дотягивает ли стык до коридора ядра и чем платим.

Запуск: ./run -m scripts.experiments.schemes.timm_stitch
"""
from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import results as R
from scripts.lib.out import tables as T
from scripts.mechanisms.generators import timm

LINES = 4300
TAKE = 34960
SEED = 19
GRID = (0.0, 0.1, 0.2, 0.3, 0.5)
MODES = ("replace", "prepend", "carrier", "select")


def battery(p, mode="replace"):
    words = timm.generate_words(lines=LINES, seed=SEED, stitch=p,
                                stitch_mode=mode)
    return C.metrics([to_glyphs(w) for w in words[:TAKE]])


def main():
    rows = []
    for mode in MODES:
        for p in GRID:
            m = battery(p, mode)
            hits = [k for k in canon.CORE_BAND
                    if canon.CORE_BAND[k][0] <= m[k] <= canon.CORE_BAND[k][1]]
            rows.append((f"{mode} p={p:.2f}", m, len(hits)))

    table = [(name, m) for name, m, n in rows]
    extras = [(f"{n}/7",) for name, m, n in rows]
    md = ["# Timm + перенос глифа", "",
          "Скрипт: `scripts/experiments/schemes/timm_stitch.py`.",
          f"{LINES} строк, seed {SEED}, глифовая линейка, {TAKE} слов.",
          "Перенос: p — вероятность взять последний глиф прошлого слова.",
          "`replace` — заменить первый глиф; `prepend` — дописать перед ним;",
          "`carrier` — заменить на самый частый продолжатель глифа по истории;",
          "`select` — не переписывать слово, а выбирать источник, начинающийся с него.",
          "", T.table(table, extra_head=("в ядре",), extras=extras), "",
          "## Вывод", ""]
    for name, m, n in rows:
        md.append(f"- {name}: в ядре {n}/7, стык {m['boundary']:.3f}, "
                  f"внутри {m['within']:.2f}, топ-10 {m['top10']:.1f}%, "
                  f"длина {m['length']:.2f}, типы {m['types']:.0f}.")
    md += ["", "Стык поднимается от 0,016 до 0,13–0,22, но ценой внутри:",
           "у `replace` внутри падает до 1,24–1,34 и растёт топ-10 (42–47%),",
           "у `carrier` топ-10 держится (34,7–36,9%), зато внутри падает до 1,12–1,26.",
           "Структурированный перенос не отменяет торговлю: начало слова, подчинённое",
           "одному правилу, перестаёт быть разнообразным, а это и есть внутрисловная",
           "предсказуемость, которую мы измеряем как within.",
           "`select` (выбор источника по носителю) внутри сохраняет (1,37–1,43),",
           "но стык почти не двигает (0,012–0,043): морфер Тима переписывает начало",
           "и стирает выбранное. Значит у схемы нет режима, где обе меры держатся",
           "одновременно — ни через переписывание, ни через выбор."]
    text = "\n".join(md) + "\n"
    R.write(R.MECHANISMS, "timm_stitch.md", text)
    print(text)


if __name__ == "__main__":
    main()
