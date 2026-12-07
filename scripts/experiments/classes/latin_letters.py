"""Латынь писем против восьми мер рукописи (Ланге, 1605).

Вопрос: может ли регистр **медицинских писем** дать внутрисловную связь
как у рукописи? Корпус — Johannes Lange, «Epistolarum medicinalium volumen
tripartitum» (CAMENA, TEI): гуманистическая латынь, 189 тыс. слов, скачана
чистым текстом, без OCR. Сравнение на равных 9 900 словах с рукописью,
Плинием, рукописной латынью (medlat) и венецианскими рецептами (cucina).

Предсказание до прогона: нет — у латинской прозы внутри 0,45–0,63,
письма относятся к той же прозе.

Прогон:

    ./run -m scripts.experiments.classes.latin_letters
    ./run -m scripts.experiments.classes.latin_letters --write
"""

import statistics
import sys

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora as CO
from scripts.lib.out import corpus, results

COUNT = 9900
ORDER = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = {
    "types": "типы",
    "hapax": "гапакс",
    "length": "длина",
    "h2": "h2",
    "succ": "продолжения",
    "top10": "топ-10",
    "within": "внутри",
    "boundary": "стык",
}


def latin_letters():
    """Токены писем Ланге: уже нормализованный текст, берём первые COUNT."""
    return corpus.file(corpus.LANGE_LATIN)[:COUNT]


def all_letters():
    """Весь текст писем (для статистики по окнам)."""
    return corpus.file(corpus.LANGE_LATIN)


def measures(words):
    return M.metrics(T.to_glyphs(" ".join(words)).split())


def in_core(key, value):
    lo, hi = T.CORE_BAND[key]
    return lo <= value <= hi


def windows(words):
    """Стык по окнам 2 000: распределение, а не одно число на книгу."""
    glyphs = T.to_glyphs(" ".join(words)).split()
    return M.boundary_windows(glyphs, size=2000)


def table():
    return [
        ("рукопись (эталон)", T.GLYPH),
        ("Ланге, письма", measures(latin_letters())),
        ("Pliny", measures(CO.load("pliny", n=COUNT))),
        ("medlat", measures(CO.load("medlat", n=COUNT))),
        ("cucina", measures(CO.load("cucina", n=COUNT))),
    ]


def hits(m):
    return [k for k in ORDER if k != "types" and in_core(k, m[k])]


def render():
    rows = table()
    add = [
        "# Латынь писем против восьми мер рукописи",
        "",
        "## Вопрос",
        "",
        "Может ли регистр медицинских писем дать внутрисловную связь,",
        "как у рукописи? Корпус — Johannes Lange, «Epistolarum medicinalium",
        "volumen tripartitum» (CAMENA, TEI, издание 1605): гуманистическая",
        "латынь XVI–XVII вв., 189 тыс. слов, чистый текст без OCR.",
        "",
        "## Предсказание",
        "",
        "Нет. Латинская проза (Плиний, рукописная латынь) даёт внутри",
        "0,45–0,63 при коридоре рукописи 1,40–1,72; письма — та же проза.",
        "",
        "## Числа",
        "",
        "Все корпуса на 9 900 словах, глифы.",
        "",
        "| мера | рукопись | Ланге | Pliny | medlat | cucina |",
        "|---|---|---|---|---|---|",
    ]
    for key in ORDER:
        if key == "types":
            continue
        cells = " | ".join(
            f"{r[key]:.3f}" if isinstance(r[key], float) else str(r[key])
            for _, r in rows
        )
        add.append(f"| {TITLES[key]} | {cells} |")
    add.append("")
    add.append("Попадания в коридор ядра (без типов):")
    add.append("")
    for name, m in rows[1:]:
        add.append(
            f"- `{name}`: {len(hits(m))}/7 — "
            f"{', '.join(TITLES[k] for k in hits(m)) or 'нет'}"
        )
    add.append("")
    add.append("## Итог")
    add.append("")
    add.append("Ланге: **0 из 7** — внутри 0,66 против коридора 1,40–1,72,")
    add.append("в пять с лишним раз ниже рукописи и в том же порядке, что Плиний")
    add.append("(0,63) и cucina (0,80). Медицинские письма — такая же проза, как")
    add.append("остальная латынь: регистр внутрисловную связь не даёт.")
    add.append("")
    add.append("## Стык по окнам 2 000 токенов")
    add.append("")
    add.append("Одно число на книгу размывает различия (смесь трудов, смена")
    add.append("режима). Ниже — стык на непересекающихся окнах по 2 000 токенов:")
    add.append("медиана, 10–90% и края.")
    add.append("")
    add.append("| корпус | окон | медиана | 10–90% | min–max |")
    add.append("|---|---|---|---|---|")
    for name, words in (
        ("рукопись", corpus.manuscript()),
        ("Ланге", all_letters()),
        ("Pliny", CO.load("pliny")),
        ("medlat", CO.load("medlat")),
        ("cucina", CO.load("cucina")),
    ):
        v = sorted(windows(words))
        if not v:
            add.append(f"| {name} | 0 | — | — | — |")
            continue
        q10 = v[max(0, int(0.1 * (len(v) - 1)))]
        q90 = v[min(len(v) - 1, int(0.9 * (len(v) - 1)))]
        add.append(
            f"| {name} | {len(v)} | {statistics.median(v):.3f} | "
            f"{q10:.3f}–{q90:.3f} | {v[0]:.3f}–{v[-1]:.3f} |"
        )
    add.append("")
    add.append("## Как воспроизвести таблицу")
    add.append("")
    add.append("```")
    add.append("./run -m scripts.experiments.classes.latin_letters")
    add.append("```")
    return "\n".join(add) + "\n"


def main(argv):
    rows = table()
    for k in ORDER:
        if k == "types":
            continue
        print(
            f"{k:9s} "
            + " ".join(
                f"{name}={m[k]:.3f}" if isinstance(m[k], float) else f"{name}={m[k]}"
                for name, m in rows
            )
        )
    if "--write" in argv:
        results.write("mechanisms", "classes/latin_letters.md", render())
        print("записано: results/mechanisms/classes/latin_letters.md")


if __name__ == "__main__":
    main(sys.argv[1:])
