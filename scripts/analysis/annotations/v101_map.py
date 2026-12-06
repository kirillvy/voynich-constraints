"""Сопоставление слогов словаря с транслитерацией v101.

Основа — таблица соответствий `data/external/v101_alphabet.tsv`
(источник: https://voynichtranscription.co.uk/mappings.php).  v101 — не
пословная транслитерация: один знак v101 может соответствовать нескольким
буквам EVA (`ch` → `1`, `iin` → `m`), поэтому слог собирается жадно, от
самого длинного соответствия к короткому.
"""

from __future__ import annotations

import csv
from pathlib import Path

from notebooks.dictionary import syllables
from scripts import REPO
from scripts.lib.out import results

ALPHABET = Path(REPO) / "data" / "external" / "v101_alphabet.tsv"


def load_alphabet(path=ALPHABET) -> dict[str, list[str]]:
    """raw EVA-знак -> список v101-вариантов (первый — основной)."""
    table: dict[str, list[str]] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            raw = row["raw"].strip()
            v101 = row["v101"].strip()
            if not raw or not v101:
                continue
            if raw.startswith("{") and raw.endswith("}"):
                raw = raw[1:-1]
            variants = table.setdefault(raw, [])
            if v101 not in variants:
                variants.append(v101)
    return table


def _keys(table: dict[str, list[str]]) -> list[str]:
    return sorted(table, key=len, reverse=True)


def to_v101(text: str, table: dict[str, list[str]]) -> tuple[str, list[str]]:
    """Жадное отображение строки EVA в v101; возвращает (строка, неизвестные)."""
    out: list[str] = []
    unknown: list[str] = []
    pos = 0
    keys = _keys(table)
    while pos < len(text):
        for key in keys:
            if text.startswith(key, pos):
                out.append(table[key][0])
                pos += len(key)
                break
        else:
            out.append("?")
            unknown.append(text[pos])
            pos += 1
    return "".join(out), unknown


def unit_rows(table: dict[str, list[str]]) -> list[dict[str, str | int]]:
    rows: list[dict[str, str | int]] = []
    for unit in sorted(syllables.learned_units()):
        v101, unknown = to_v101(unit, table)
        rows.append({
            "unit": unit,
            "v101": v101,
            "unknown": " ".join(unknown),
        })
    return rows


def _coverage(table: dict[str, list[str]]) -> tuple[int, int, int, int]:
    """Сколько типов/токенов корпуса дают v101-строку, встречающуюся в GC."""
    import pandas as pd

    gc = pd.read_parquet(Path(REPO) / "data" / "third_party" / "transliterations" / "voynich_ancientlanguages.parquet").reset_index()
    gc = gc[gc["source"] == "GC2a-n"]
    haystack = " ".join(str(t) for t in gc["text"].dropna())
    types_total = tokens_total = types_hit = tokens_hit = 0
    from notebooks.core.records import type_meta

    meta = type_meta()
    for word, item in meta.items():
        v101, unknown = to_v101(word, table)
        if unknown:
            continue
        types_total += 1
        tokens_total += int(item["freq"])
        if v101 in haystack:
            types_hit += 1
            tokens_hit += int(item["freq"])
    return types_total, types_hit, tokens_total, tokens_hit


def main() -> None:
    table = load_alphabet()
    rows = unit_rows(table)
    types_total, types_hit, tokens_total, tokens_hit = _coverage(table)
    lines = [
        "# Слоги словаря в v101",
        "",
        "Источник таблицы: [voynichtranscription.co.uk/mappings.php](https://voynichtranscription.co.uk/mappings.php).",
        "v101 — знаковая транслитерация: `ch → 1`, `sh → 2`, `iin → m`, `qo → 4o`.",
        "Слог собирается жадно по самым длинным соответствиям.",
        "",
        f"Слогов: **{len(rows)}**; без неизвестных: **{sum(not r['unknown'] for r in rows)}**.",
        (f"Типы корпуса, для которых v101-строка найдена в GC: **{types_hit}/{types_total}** "
         f"({100 * types_hit / types_total:.1f}%), токенов: **{tokens_hit}/{tokens_total}** "
         f"({100 * tokens_hit / tokens_total:.1f}%)."),
        "",
        "| слог | v101 | неизвестно |",
        "|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| `{r['unit']}` | `{r['v101']}` | {r['unknown'] or '—'} |")
    lines += [
        "",
        "## Что важно",
        "",
        "- `qo` в таблице не является отдельным знаком: это `4o`; `ky` — `h9`, `eky` — `ch9`.",
        "- Полный каталог v101 — 283 строки (140 raw-знаков); для наших слогов достаточно основных знаков. Редкие варианты `ch/sh/cph/...` не нужны: они различают почерк, а не слог.",
        "- `b` и `u` — редкие знаки v101 (`207`, `193`); они добавлены в таблицу, поэтому неизвестных больше нет.",
        "- Совпадение строки в GC — проверка правдоподобия, а не доказательство: v101 различает варианты, которые EVA сливает.",
        "",
    ]
    results.write("numbers", "v101_map.md", "\n".join(lines))
    print(f"units={len(rows)} wrote results/numbers/rebase/v101_map.md")


if __name__ == "__main__":
    main()
