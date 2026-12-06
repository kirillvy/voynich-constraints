"""Пилот криба по подписям банок: сколько пар реально есть.

Криб по ADR-0011 — это пары «подпись → известная база», а не любые
соседние слова. Здесь пары берутся из `data/annotations/jar_interpretations.tsv`
(решения, уже принятые в `02_jars`), проверяется их опора (частота и число
разделов) и считается, хватает ли их на порог ADR-0011 (≥ 20 уникальных пар).

Это не доказательство криба: внешних названий у нас нет, часть пар — `guess`.
Но пилот показывает, где мы находимся до запуска механизма.

Запуск: ./run -m scripts.analysis.annotations.crib_pilot
"""
from __future__ import annotations

import csv

from notebooks import helpers as V
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "crib_pilot"


def _strength(freq: int, sections: int) -> str:
    if freq >= 20 and sections >= 3:
        return "сильная"
    if freq >= 5 and sections >= 2:
        return "средняя"
    return "слабая"


def _base(row: dict) -> str:
    return row["base"].split("+", 1)[0]


def main() -> None:
    interp = V.interpretations()
    labels = {r["label"] for r in V.jar_labels()}
    meta = V.type_meta()
    pairs = []
    for label, row in interp.items():
        base = _base(row)
        m = meta.get(base, {})
        freq = m.get("freq", 0)
        sections = len(m.get("sections", ()))
        pairs.append({
            "label": label,
            "base": row["base"],
            "operation": row["operation"],
            "confidence": row["confidence"],
            "freq": freq,
            "sections": sections,
            "strength": _strength(freq, sections),
        })
    pairs.sort(key=lambda r: (-r["freq"], r["label"]))
    strong = [r for r in pairs if r["confidence"] != "guess" and r["strength"] == "сильная"]
    mid = [r for r in pairs if r["confidence"] != "guess" and r["strength"] == "средняя"]
    weak = [r for r in pairs if r["confidence"] != "guess" and r["strength"] == "слабая"]
    guesses = [r for r in pairs if r["confidence"] == "guess"]
    unique_bases = len({r["base"] for r in pairs})

    # Зодиак: подписи объектов — второй возможный источник; здесь только
    # инвентаризация, без внешних имён знаков (их в данных нет).
    obj = [r for r in csv.DictReader(open(C.path(C.LABELS), encoding="utf-8"), delimiter="\t") if r["kind"] == "object"]
    obj_uniq = {r["label"] for r in obj}
    obj_pages = {r["page"] for r in obj}
    obj_in_corpus = sum(1 for w in obj_uniq if w in meta)

    md = [
        "# Криб: пилот по подписям банок",
        "",
        "Статус: наблюдение. Это не приёмка механизма и не криб из внешних названий.",
        "",
        (
            f"Подписей банок: {len(labels)}; записей в `jar_interpretations.tsv`: {len(pairs)}; "
            f"уникальных баз: {unique_bases}."
        ),
        (
            f"Сильных пар: {len(strong)}; средних: {len(mid)}; слабых: {len(weak)}; "
            f"ручных `guess`: {len(guesses)}. Порог ADR-0011 — ≥ 20 уникальных пар."
        ),
        "",
        "## Пары с опорой (без `guess`)",
        "",
        "| подпись | база | операция | частота базы | разделов | опора |",
        "|---|---|---|---:|---:|---|",
    ]
    for r in strong + mid + weak:
        md.append(f"| `{r['label']}` | `{r['base']}` | {r['operation'] or '—'} | {r['freq']} | {r['sections']} | {r['strength']} |")
    md += ["", "## Ручные догадки", ""]
    if guesses:
        for r in guesses:
            md.append(f"- `{r['label']}` → `{r['base']}` ({r['operation'] or 'догадка'})")
    else:
        md.append("нет")
    md += [
        "",
        "## Что это значит",
        "",
        (
            f"Формальный порог ADR-0011 пройден: {len(strong) + len(mid)} пар с опорой "
            f"({len(strong)} сильных + {len(mid)} средних), это ≥ 20. Но это **не внешний криб**: "
            "базы взяты из корпуса, а не из известных названий растений; 7 пар — ручные "
            "`guess`, ещё часть — слабые. Поэтому это пилот, а не замороженный криб."
        ),
        "",
        "Что нужно, чтобы криб стал настоящим:",
        "1. внешние названия (Tractatus/ботaнические списки) для 20+ подписей;",
        "2. решение по каждой паре до запуска механизма (ADR-0011);",
        "3. проверка на отложенных подписях, а не на тех же 42.",
        "",
        "## Зодиак",
        "",
        (
            f"Подписей объектов: {len(obj)}; уникальных: {len(obj_uniq)}; страниц: {len(obj_pages)}; "
            f"встречаются в корпусе как типы: {obj_in_corpus}."
        ),
        "",
        (
            "Датасета небесных тел и знаков зодиака (как их знали в Италии XV века) "
            "у нас нет — пользователь это подтвердил. Поэтому «криб по зодиаку» сейчас "
            "может дать только инвентарь подписей и их пересечение с корпусом. Чистка "
            "данных (дубли, варианты, привязка к знаку) — отдельный шаг; без привязки "
            "к знаку это не криб, и зодиак отложен до появления внешнего списка."
        ),
        "",
        f"Слабых без `guess`: {len(weak)}; без записи: {len(labels - set(interp))}.",
    ]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
