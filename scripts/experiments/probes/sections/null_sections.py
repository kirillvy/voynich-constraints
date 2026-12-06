"""Нули по разделам: устойчив ли эффект удаления k/t-слогов.

Гипотеза ADR-0014: нулевой слой — свойство рукописи, а не одного раздела.
Если удаление k/t-слогов двигает стык/длину одинаково во всех разделах,
это аргумент за слой; если эффект есть только в одном — это локальная
особенность раздела, а не нуль.

Это наблюдение; канон не меняется.
Запуск: ./run -m scripts.experiments.probes.sections.null_sections
"""
from __future__ import annotations

from collections import Counter

from scripts.lib.core.metrics import metrics
from scripts.lib.out import corpus, results

UNITS = ("ok", "ot", "ke", "te", "ky")
SECTIONS = (
    "herbal",
    "pharmaceutical",
    "astronomical",
    "cosmological",
    "biological",
    "stars",
    "text_only",
)


def strip(tokens: list[str], units: tuple[str, ...]) -> tuple[list[str], int]:
    out = []
    changed = 0
    for word in tokens:
        x = word
        for unit in units:
            x = x.replace(unit, "")
        if x and x != word:
            changed += 1
        if x:
            out.append(x)
    return out, changed


def by_section() -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    for row in corpus.manuscript_records():
        sections.setdefault(row["section"], []).extend(row["tokens"])
    return sections


def main() -> None:
    sections = by_section()
    lines = ["# Нули по разделам", "",
             "Статус: наблюдение. Удаляются `ok/ot/ke/te/ky`; канон не меняется.", "",
             "| раздел | токенов | типов | длина | стык | внутри | изменено |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for name in SECTIONS:
        tokens = sections.get(name, [])
        if len(tokens) < 200:
            continue
        clean, changed = strip(tokens, UNITS)
        before = metrics(tokens)
        after = metrics(clean)
        lines.append(
            f"| `{name}` | {len(tokens)} | {len(set(tokens))} | "
            f"{before['length']:.2f} → {after['length']:.2f} | "
            f"{before['boundary']:.3f} → {after['boundary']:.3f} | "
            f"{before['within']:.3f} → {after['within']:.3f} | "
            f"{100 * changed / len(tokens):.0f}% |"
        )

    lines.extend(["", "## Пары, где qo+k/qo+t снимаются до одного слова", "",
                  "| слово | снято | база | токенов |", "|---|---|---|---:|"])
    counts = Counter(corpus.manuscript())
    types = set(counts)
    pairs = [
        ("qokaiin", "qo+k", "aiin"),
        ("qotaiin", "qo+t", "aiin"),
        ("qokeedy", "ke", "qoedy"),
        ("qoteedy", "te", "qoedy"),
        ("okaiin", "ok", "aiin"),
        ("otaiin", "ot", "aiin"),
    ]
    for word, removed, base in pairs:
        if word in types and base in types:
            lines.append(f"| `{word}` | `{removed}` | `{base}` | {counts[word]} |")

    lines.extend(["", ("Вывод: если направление сдвига одинаково во всех разделах, "
                   "это свойство текста; если нет — локальная привычка писца.")])
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "null_sections.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
