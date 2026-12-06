"""Сводка отдельного инвентаря: k/t-связка → чтение без буфера.

Запуск: ./run -m scripts.experiments.probes.tools.conversions
"""
from __future__ import annotations

from notebooks.dictionary import conversions as C
from scripts.lib.out import results


def main() -> None:
    st = C.stats()
    inv = C.unit_inventory()
    rows = C.rows()
    lines = ["# Конверсии k/t: отдельный инвентарь", "",
             "Статус: наблюдение. Канон и основной словарь не меняются.", "",
             f"Слов/подписей с k/t-буфером: **{st['words']}**, токенов: **{st['tokens']}**.",
             f"Снято: k — {st['removed'].get('k', 0)}, t — {st['removed'].get('t', 0)}.",
             f"Слогов в чтениях: **{st['units']}**.", "",
             "## Примеры", "",
             "| слово | чтение | снято |", "|---|---|---|"]
    for row in rows[:25]:
        lines.append(f"| `{row['word']}` | `{row['reading']}` | "
                     f"{', '.join(row['removed'])} |")
    lines += ["", "## Инвентарь чтений (топ-40)", "",
              "| слог | токенов | типов |", "|---|---:|---:|"]
    for item in inv[:40]:
        lines.append(f"| `{item['unit']}` | {item['frequency']} | {item['types']} |")
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "conversions.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
