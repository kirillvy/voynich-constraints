"""Итальянский эталон STReSyl: конвертер и проверка правила деления (ADR-0026).

Источник — `data/third_party/stresyl.zip` (Sulpizio, Spinelli, Burani, 2017,
STRESYL; Written Language & Literacy 20(1), 80-103; DOI уточнить). В файле `STRESYL_DB.xls` — словоформы
с фонологическим слогоделением (`PhoneSyll`), числом слогов и ударением.

Скрипт: (1) выгружает компактную таблицу `/tmp/italian_stresyl.tsv` (в git не
идёт: третья сторона, условиях — в `data/SOURCES.md`); (2) проверяет, совпадает
ли наше правило `syllabify` (гласные = ядра) с числом слогов эталона.

Запуск:
    ./run -m scripts.experiments.syllables.italian_gold --write
"""
from __future__ import annotations

import collections
import sys
import zipfile

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import syllabify

ZIP = corpus.path("stresyl.zip")
TSV = "/tmp/italian_stresyl.tsv"
PREDICTION = """Число слогов нашего правила (ядро слога — гласная) совпадает с STReSyl
не реже чем в 80% словоформ. Если меньше — итальянское деление требует
дифтонгов/qu/gli, то есть правила по буквам недостаточно."""


def load():
    import pandas as pd
    with zipfile.ZipFile(ZIP) as z, z.open("StreSyl/STRESYL_DB.xls") as f:
        df = pd.read_excel(f, sheet_name="database")
    df = df.dropna(subset=["word", "PhoneSyll"])
    words = df["word"].str.lower().str.replace(r"[^a-z]", "", regex=True)
    out = df.assign(orth=words)
    out = out[out["orth"].str.len() > 0]
    keep = ["orth", "Phones", "PhoneSyll", "SumSylls", "StressedSyllable", "fqTot"]
    out[keep].to_csv(TSV, sep="\t", index=False, encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    df = load()
    rows = []
    agree = tot = 0
    diffs: collections.Counter[int] = collections.Counter()
    seen: dict[str, int] = {}
    for w, g in zip(df["orth"], df["SumSylls"]):
        if w in seen:
            continue
        seen[w] = len(syllabify(w))
        parts = syllabify(w)
        d = len(parts) - int(g)
        tot += 1
        agree += d == 0
        diffs[d] += 1
    share = agree / tot
    rows.append(("все словоформы", tot, share, diffs.most_common(4)))
    print(f"словоформ {tot}, совпадение числа слогов: {share:.1%}")
    print("расхождения:", diffs.most_common(6))
    print(f"таблица: {TSV}")
    if "--write" in argv:
        dist = ", ".join(f"{d:+d} — {n}" for d, n in diffs.most_common(6))
        R.write("mechanisms", "generators/italian_stresyl.md", f"""# Итальянский эталон STReSyl: проверка деления

**Статус:** наблюдение. **ADR:** 0026.
**Источник:** `data/third_party/stresyl.zip` — Sulpizio, Spinelli, Burani (2017),
STRESYL, *Written Language & Literacy* 20(1), 80–103. Условия: `data/SOURCES.md` («Справочники»).
**Команда:** `./run -m scripts.experiments.syllables.italian_gold --write`.
**Скрипт:** `scripts/experiments/syllables/italian_gold.py`.

## Вопрос

Совпадает ли наше правило деления (ядро = гласная) с фонологическим делением
итальянского эталона; годится ли STReSyl вторым языковым контролем.

## Предсказание (до прогона)

{PREDICTION}

## Числа

- словоформ в эталоне: {len(df)}, различных написаний: {tot};
- совпадение числа слогов: **{share:.1%}** ({agree} из {tot});
- расхождения (наш счёт минус эталон): {dist};
- фонологических слогов в эталоне: {df["PhoneSyll"].str.split(".").explode().nunique()}.

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/generators/italian_stresyl.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
