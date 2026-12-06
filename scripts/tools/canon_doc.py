"""Таблица канонических чисел — проекция `canon.py` в документацию.

Единственный источник чисел — `scripts/lib/core/canon.py`. В `docs/INDEX.md`
они лежат между маркерами `<!-- canon:begin -->` и `<!-- canon:end -->`;
править этот блок руками нельзя — это ловит тест `L4l`.

    ./run -m scripts.tools.canon_doc            # напечатать таблицу
    ./run -m scripts.tools.canon_doc --write    # обновить docs/INDEX.md
    ./run -m scripts.tools.canon_doc --check    # код 1, если таблица устарела
"""
import os
import sys

from scripts import REPO
from scripts.lib.core import canon

BEGIN = "<!-- canon:begin -->"
END = "<!-- canon:end -->"
DOC = os.path.join(REPO, "docs", "INDEX.md")
DOC_RU = os.path.join(REPO, "docs", "INDEX.ru.md")
DOCS = (DOC, DOC_RU)

ORDER = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
         "succ": "продолжения", "top10": "топ-10", "within": "внутри",
         "boundary": "стык"}
FORMATS = {"types": ("%d", ""), "hapax": ("%.1f", "%"), "length": ("%.2f", ""),
       "h2": ("%.2f", ""), "succ": ("%.2f", ""), "top10": ("%.1f", "%"),
       "within": ("%.2f", ""), "boundary": ("%.3f", "")}


def num(key, value):
    """Число в русской записи: 4.98 → «4,98», 35.6 → «35,6%»."""
    spec, suffix = FORMATS[key]
    return (spec % value).replace(".", ",") + suffix


def rng(key, lo, hi):
    """Диапазон: 67.4–72.4% → «67,4–72,4%» (знак процента один, в конце)."""
    spec, suffix = FORMATS[key]
    return (spec % lo).replace(".", ",") + "–" + (spec % hi).replace(".", ",") + suffix


def render():
    """Markdown-блок: канонические значения и два коридора."""
    lines = ["| число | EVA (25 знаков) | глифы (31 знак) |", "|---|---|---|"]
    for k in ORDER:
        lines.append(f"| {TITLES[k]} | {num(k, canon.EVA[k])} | {num(k, canon.GLYPH[k])} |")
    lines += ["", "| мерка | ядро (приёмка) | полный разброс |", "|---|---|---|"]
    for k in ORDER:
        if k not in canon.CORE_BAND:
            continue
        lo, hi = canon.CORE_BAND[k]
        slo, shi = canon.SPREAD[k]
        lines.append(f"| {TITLES[k]} | {rng(k, lo, hi)} | {rng(k, slo, shi)} |")
    lines += ["", "`типы` в приёмку не входят: растут с объёмом текста.",
              "Топ-10 — доля десяти самых частых пар знаков; продолжения — `2^H`",
              "первого знака слова при условии последнего знака предыдущего."]
    return "\n".join(lines)


def replace_block(text, block):
    """Заменить содержимое между маркерами, оставив сами маркеры."""
    i, j = text.find(BEGIN), text.find(END)
    if i < 0 or j < 0 or j < i:
        raise SystemExit("в INDEX.md / INDEX.ru.md нет пары маркеров canon:begin / canon:end")
    return text[:i + len(BEGIN)] + "\n" + block + "\n" + text[j:]


def read_doc(path=DOC):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def current_block(text):
    i, j = text.find(BEGIN), text.find(END)
    if i < 0 or j < 0 or j < i:
        return None
    return text[i + len(BEGIN):j].strip("\n")


def main(argv):
    block = render()
    if "--check" in argv:
        for path in DOCS:
            name = os.path.relpath(path, REPO)
            if current_block(read_doc(path)) != block:
                print(f"{name}: таблица канона устарела; "
                      "запустите ./run -m scripts.tools.canon_doc --write")
                return 1
            print(f"{name}: таблица канона совпадает с canon.py")
        return 0
    if "--write" in argv:
        for path in DOCS:
            name = os.path.relpath(path, REPO)
            text = replace_block(read_doc(path), block)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"{name}: таблица канона обновлена")
        return 0
    print(block)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
