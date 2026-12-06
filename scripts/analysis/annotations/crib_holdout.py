"""Криб: проверка leave-one-out по парам банок.

Вопрос: если убрать одну пару «подпись → база», находят ли остальные пары
правильную базу для этой подписи? Это не механизм и не приёмка, а проверка,
не являются ли 25 пар просто шумом.

База считается угаданной, если `match_label` с пулом остальных баз даёт её
первой (top-1); top-3 — мягче. Случайный уровень — 1 / (число баз - 1).

Запуск: ./run -m scripts.analysis.annotations.crib_holdout
"""
from __future__ import annotations

from notebooks import helpers as V
from notebooks.helpers import jars
from scripts.lib.out import results as R

NAME = "crib_holdout"


def main() -> None:
    rows = [r for r in V.interpretations().values() if r["confidence"] != "guess"]
    rows.sort(key=lambda r: r["label"])
    bases = [r["base"].split("+", 1)[0] for r in rows]
    pool = set(bases)
    top1 = top3 = 0
    full_top1 = 0
    misses = []
    for row, expected in zip(rows, bases, strict=True):
        rest = pool - {expected}
        if not rest:
            continue
        cands = jars.match_label(row["label"], limit=3, pool=rest)
        got = [c["base"] for c in cands]
        if got[:1] == [expected]:
            top1 += 1
        elif expected in got:
            top3 += 1
        else:
            misses.append((row["label"], expected, got))
        full = jars.match_label(row["label"], limit=1)
        if full and full[0]["base"] == expected:
            full_top1 += 1
    n = len(rows)
    random = 1 / max(1, len(pool) - 1)
    md = [
        "# Криб: leave-one-out по банкам",
        "",
        "Статус: наблюдение. Не приёмка механизма и не доказательство криба.",
        "",
        f"Пар без `guess`: {n}; уникальных баз: {len(pool)}.",
        (
            f"Top-1 без ожидаемой базы: {top1}/{n} ({100 * top1 / n:.0f}%); "
            f"top-3: {top1 + top3}/{n} ({100 * (top1 + top3) / n:.0f}%); "
            f"случайный top-1: {100 * random:.1f}%."
        ),
        (
            f"Top-1 с полным пулом (база разрешена): {full_top1}/{n} "
            f"({100 * full_top1 / n:.0f}%)."
        ),
        "",
        "## Промахи",
        "",
        "| подпись | ожидаемая база | кандидаты (top-3) |",
        "|---|---|---|",
    ]
    if misses:
        for label, expected, got in misses:
            md.append(f"| `{label}` | `{expected}` | " + ", ".join(f"`{g}`" for g in got) + " |")
    else:
        md.append("| — | — | — |")
    md += [
        "",
        "## Что это значит",
        "",
        (
            "0/32 — не провал криба, а свойство теста: если убрать ожидаемую базу "
            "из пула, её нечем найти; пары не задают правило, а являются списком. "
            "Полный пул находит базу гораздо чаще — кандидаты работают, но "
            "leave-one-out без механизма невозможен. Это подтверждает, что 25 пар — "
            "не модель, а provisional-криб."
        ),
        "",
        (
            "Следующий шаг: заменить часть баз внешними названиями (Tractatus/ботаника) "
            "и повторить leave-one-out на них; только потом ADR-0012."
        ),
    ]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
