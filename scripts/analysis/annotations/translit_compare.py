"""Сравнение транслитераций: что полнее и где они расходятся.

Читает локальные parquet из `data/third_party/transliterations/` (в git не
кладутся). Не меняет канон и линейку: это обзор данных, а не результат
механизма. Нужен, чтобы выбрать базу для подписей и чувствительности.

Запуск: ./run -m scripts.analysis.annotations.translit_compare
"""
from __future__ import annotations

import json
import re

import pandas as pd

from scripts import REPO
from scripts.lib.out import results as R
from scripts.lib.text.regexes import BRACKETS, LOWER_RUN, TAGS

THIRD = REPO / "data" / "third_party"
DATA = THIRD / "transliterations"
NAME = "translit_compare.md"
SOURCES = [
    "ZL3b-n", "IT2a-n", "RF1b-e", "RF1b-er",
    "GC2a-n", "VT0e-n", "CD2a-n", "FG2a-n",
]
ALPHABET = {
    "ZL3b-n": "EVA extended", "IT2a-n": "Basic EVA", "RF1b-e": "Basic EVA",
    "RF1b-er": "Basic EVA", "VT0e-n": "Basic EVA", "GC2a-n": "v101",
    "CD2a-n": "Currier", "FG2a-n": "FSG",
}


def tokens(text: str) -> list[str]:
    text = str(text)
    text = BRACKETS.sub("", text)
    text = re.sub(r"\{[^}]*\}", "", text)
    text = TAGS.sub("", text)
    return LOWER_RUN.findall(text.lower())


def load_current() -> dict[str, dict]:
    rows = [json.loads(line) for line in open(THIRD / "eva_lines.jsonl", encoding="utf-8")]
    return {r["line_id"]: r for r in rows}


def main() -> None:
    cur = load_current()
    ancient = pd.read_parquet(DATA / "voynich_ancientlanguages.parquet").reset_index()
    by = {
        s: dict(zip(ancient[ancient.source == s].locus_id, ancient[ancient.source == s].text))
        for s in SOURCES
    }
    zl = by["ZL3b-n"]

    rows = []
    for src in SOURCES:
        d = ancient[ancient.source == src]
        labels = d[d.locus_type.astype(str).str.startswith("L")]
        common = set(zl) & set(by[src])
        token_exact = sum(tokens(zl[i]) == tokens(by[src][i]) for i in common)
        char_exact = sum("".join(tokens(zl[i])) == "".join(tokens(by[src][i])) for i in common)
        rows.append({
            "источник": src,
            "алфавит": ALPHABET[src],
            "локусов": len(d),
            "страниц": d.page.nunique(),
            "подписей": len(labels),
            "токенов": sum(len(tokens(t)) for t in by[src].values()),
            "общих с ZL": len(common),
            "токены = ZL": token_exact,
            "буквы = ZL": char_exact,
        })

    ched = pd.read_parquet(DATA / "ched_eva_lines.parquet")
    same = sum(
        1 for r in ched.itertuples()
        if r.line_id in cur and cur[r.line_id].get("text_clean") == r.text_clean
    )

    variants = pd.read_parquet(DATA / "ched_locus_variants.parquet")
    agree = variants.agreement

    lines = [
        "# Транслитерации: полнота и расхождения",
        "",
        ("Статус: наблюдение. Источники — HuggingFace, файлы лежат в "
         "`data/third_party/transliterations/` (в git не входят)."),
        "",
        "## Что скачано",
        "",
        "- `AncientLanguages/Voynich`: 8 транслитераций, 31 045 строк.",
        "- `Ched-ai/voynich-eva`: ZL 3b с разметкой, 5 385 строк; `locus_variants` — 10 читателей.",
        "- `Astrid64/voynich-manuscript-images`: `images.zip`, 2.1 ГБ (сканы, не parquet).",
        "",
        "## Полнота",
        "",
        "| источник | алфавит | локусов | страниц | подписей | токенов | общих с ZL | токены = ZL | буквы = ZL |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['источник']}` | {r['алфавит']} | {r['локусов']:,} | {r['страниц']} | "
            f"{r['подписей']} | {r['токенов']:,} | {r['общих с ZL']:,} | "
            f"{r['токены = ZL']:,} | {r['буквы = ZL']:,} |".replace(",", " ")
        )
    lines += [
        "",
        f"Текущая рукопись: {len(cur):,} локусов, "
        f"{sum(1 for r in cur.values() if r.get('line_type') == 'paragraph'):,} абзацев, "
        f"{sum(1 for r in cur.values() if r.get('line_type') == 'label'):,} подписей.".replace(",", " "),
        "",
        (f"Ched-ai `eva_lines` совпадает с текущей ZL по `text_clean` в {same}/{len(ched)} строк — "
         "это не альтернатива, а та же ZL с разметкой."),
        "",
        "## Вывод",
        "",
        ("- **Для подписей и всей рукописи полнее ZL/Ched-ai**: 5 385 локусов и 1 029 подписей; "
         "AncientLanguages даёт 4 197 локусов и 460 подписей (184 страницы)."),
        ("- **AncientLanguages — набор для чувствительности**, не замена: IT2a/RF1b-er/VT ближе к ZL, "
         "GC/CD/FG используют другие алфавиты и напрямую не сравнимы."),
        (f"- **ZL не «истина»**: в `locus_variants` среднее согласие "
         f"{agree.mean():.3f}, полностью совпадают {int((agree == 1).sum())} из {len(variants)} строк, "
         f"в среднем {variants.distinct_readings.mean():.2f} разных чтения."),
        "",
        ("Рабочее правило: ZL — база; IT2a/RF1b-er/VT — проверка чувствительности; "
         "`locus_variants` — где именно ZL в меньшинстве. Для банок подписи брать из ZL, "
         "но сверять с RF/IT там, где слово расходится."),
    ]
    p = R.write(R.NUMBERS, NAME, "\n".join(lines))
    print(p)


if __name__ == "__main__":
    main()
