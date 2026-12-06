"""Сравнение транслитераций: что полнее и где они расходятся.

Читает локальные parquet из `data/third_party/transliterations/` (в git не
кладутся). Не меняет канон и линейку: это обзор данных, а не результат
механизма. Нужен, чтобы выбрать базу для подписей и чувствительности.

CD2a-n (Currier) и FG2a-n (FSG) исключены: неполные и другие алфавиты.
Остальные шесть сравниваются с ZL по всем локусов, абзацам и подписям.

Запуск: ./run -m scripts.analysis.annotations.translit_compare
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from scripts import REPO
from scripts.lib.out import results as R
from scripts.lib.text.regexes import BRACKETS, LOWER_RUN, TAGS

THIRD = Path(REPO) / "data" / "third_party"
DATA = THIRD / "transliterations"
NAME = "translit_compare.md"
USED = ["ZL3b-n", "IT2a-n", "RF1b-e", "RF1b-er", "VT0e-n", "GC2a-n"]
EXCLUDED = ["CD2a-n", "FG2a-n"]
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


def _cmp(zl: dict[str, str], other: dict[str, str], ids: set[str]) -> tuple[int, int]:
    token_exact = sum(tokens(zl[i]) == tokens(other[i]) for i in ids)
    char_exact = sum("".join(tokens(zl[i])) == "".join(tokens(other[i])) for i in ids)
    return token_exact, char_exact


def main() -> None:
    cur = load_current()
    ancient = pd.read_parquet(DATA / "voynich_ancientlanguages.parquet").reset_index()
    by = {
        s: dict(zip(ancient[ancient.source == s].locus_id, ancient[ancient.source == s].text))
        for s in USED + EXCLUDED
    }
    zl = by["ZL3b-n"]
    typ = dict(zip(ancient[ancient.source == "ZL3b-n"].locus_id,
                   ancient[ancient.source == "ZL3b-n"].locus_type.astype(str)))

    rows = []
    for src in USED:
        d = ancient[ancient.source == src]
        labels = d[d.locus_type.astype(str).str.startswith("L")]
        common = set(zl) & set(by[src])
        para = {i for i in common if typ.get(i, "").startswith("P")}
        lab = {i for i in common if typ.get(i, "").startswith("L")}
        t_all, c_all = _cmp(zl, by[src], common)
        t_par, _c_par = _cmp(zl, by[src], para)
        t_lab, _c_lab = _cmp(zl, by[src], lab)
        rows.append({
            "источник": src,
            "алфавит": ALPHABET[src],
            "локусов": len(d),
            "страниц": d.page.nunique(),
            "подписей": len(labels),
            "токенов": sum(len(tokens(t)) for t in by[src].values()),
            "общих": len(common),
            "токены": t_all,
            "буквы": c_all,
            "абзацы": f"{t_par}/{len(para)}",
            "подписи": f"{t_lab}/{len(lab)}",
        })

    ched = pd.read_parquet(DATA / "ched_eva_lines.parquet")
    same = sum(
        1 for r in ched.itertuples()
        if r.line_id in cur and cur[r.line_id].get("text_clean") == r.text_clean
    )

    lines = [
        "# Транслитерации: полнота и расхождения",
        "",
        ("Статус: наблюдение. Источники — HuggingFace, файлы лежат в "
         "`data/third_party/transliterations/` (в git не входят)."),
        "",
        "## Что скачано",
        "",
        "- `AncientLanguages/Voynich`: 8 транслитераций, 31 045 строк.",
        ("- `Ched-ai/voynich-eva`: ZL 3b с разметкой, 5 385 строк; дополнительный "
         "`locus_variants` (10 чтений) не используется и удалён — выводы ниже сделаны по ZL."),
        "- `Astrid64/voynich-manuscript-images`: `images.zip`, 2.1 ГБ (сканы).",
        "",
        "## Полнота",
        "",
        "| источник | алфавит | локусов | страниц | подписей | токенов | общих с ZL | токены = ZL | буквы = ZL | абзацы | подписи |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['источник']}` | {r['алфавит']} | {r['локусов']:,} | {r['страниц']} | "
            f"{r['подписей']} | {r['токенов']:,} | {r['общих']:,} | "
            f"{r['токены']:,} | {r['буквы']:,} | {r['абзацы']} | {r['подписи']} |".replace(",", " ")
        )
    lines += [
        "",
        ("CD2a-n (Currier, 2 196 локусов/131 страница) и FG2a-n (FSG, 3 692/174) "
         "исключены: неполные и другие алфавиты."),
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
        ("Среди EVA-транслитераций ближе всего к ZL **RF1b-er** (2 173/4 197 всех локусов; "
         "1 753/3 663 абзацев; 371/460 подписей), затем **IT2a** (2 028/4 191; 1 641/3 662; 351/455) "
         "и **VT0e** (1 781/4 183; 1 405/3 662; 340/447). **RF1b-e** заметно расходится "
         "(1 412/4 197; 1 040/3 663; 332/460) — это не тот же текст с другим шрифтом."),
        "",
        ("Расхождения — в основном **границы слов**, а не буквы: у IT2a буквы совпадают "
         "в 2 284/3 662 абзацев (62%), токены — только в 1 641 (45%); у RF1b-er — 2 394 (65%) "
         "и 1 753 (48%); у VT — 2 284 (62%) и 1 405 (38%). Для метрик, которые режут по словам, "
         "это чувствительно; для буквенных — нет."),
        "",
        ("**GC2a-n** (v101) по полноте хорош (4 192 локуса, 455 подписей), но его знаки не EVA: "
         "прямое сравнение токенов бессмысленно (26 совпадений, 0 абзацев)."),
        "",
        ("Рабочее правило: ZL — база; IT2a/RF1b-er/VT — проверка чувствительности; "
         "RF1b-e — отдельный случай; GC2a — только после перекодировки v101→EVA. "
         "CD/FG в анализ не идут."),
    ]
    p = R.write(R.NUMBERS, NAME, "\n".join(lines))
    print(p)


if __name__ == "__main__":
    main()
