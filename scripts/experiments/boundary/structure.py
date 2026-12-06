"""Где в корпусе живёт стык: короткие слова и разрывы строк.

Вопрос после `transfer.py`: стык рукописи (0,166) выше прозы (0,02–0,10).
Это свойство «прозы вообще» или следствие того, что в прозе слова длиннее,
а строки рвут пары? Здесь стык раскладывается внутри корпуса:

1. по длине первого слова пары — `w1 ≤ 4` против `w1 > 4`;
2. по позиции пары — внутри строки против разрыва строки;
3. по объёму — стык префикса 1 000 … 30 000 токенов (насколько мера шумит).

Запуск:
    ./run -m scripts.experiments.boundary.structure
"""
from __future__ import annotations

import itertools
from collections.abc import Sequence

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import results as R

NAME = "структура стыка: длина слова, строки, объём"
SIZE = 30_000
SHORT = 4
LINE_WIDTH = 9  # медиана настоящей строки рукописи, в словах
FOLDS = (1_000, 3_000, 5_000, 10_000, 20_000, 30_000)
KEYS: tuple[str, ...] = ("manuscript", "cucina", "martino", "pliny",
                         "dante", "medit", "medlat", "emlap")
LABELS = {"manuscript": "рукопись", "cucina": "Cucina", "martino": "Martino",
          "pliny": "Pliny", "dante": "Dante", "medit": "Medit",
          "medlat": "MedLat", "emlap": "EMLAP"}
SIZE_TEXT = f"{SIZE:,}".replace(",", " ")

PREDICTION = """Стык сидит в коротких словах и слабеет на разрывах строк:
`стык(w1 ≤ 4) > стык(w1 > 4)` и `стык между строками < стык внутри строки`
хотя бы у прозаических корпусов. Если этого нет — стык не объясняется ни
длиной, ни строкой, и вопрос «чем проза ослабляет стык» остаётся открытым."""


def _lines(key: str) -> list[list[str]]:
    """Строки корпуса в глифах, обрезанные до SIZE токенов.

    Рукопись — настоящие строки ZL; чужие корпуса — нарезка по LINE_WIDTH слов:
    их исходные строки типографские (в EMLAP одна строка на весь текст), и без
    нормализации доля межстрочных пар и «связь внутри строки» несравнимы.
    """
    out: list[list[str]] = []
    left = SIZE
    width = None if key == "manuscript" else LINE_WIDTH
    for line in corpora.load_lines(key, width=width):
        glyphs = [T.to_glyphs(w) for w in line][:left]
        left -= len(glyphs)
        if glyphs:
            out.append(glyphs)
        if left <= 0:
            break
    return out


def _boundary(pairs: Sequence[tuple[str, str]]) -> float:
    return M.boundary_pairs(pairs) if pairs else 0.0


def _head(cols: Sequence[str]) -> str:
    return "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols)


def _length_table() -> str:
    rows = [_head(("корпус", "длина", "доля ≤ 4", "стык", f"w1 ≤ {SHORT}",
                   f"w1 > {SHORT}"))]
    for key in KEYS:
        flat = [w for line in _lines(key) for w in line]
        mean = sum(map(len, flat)) / len(flat)
        share = sum(1 for w in flat if len(w) <= SHORT) / len(flat)
        pairs = list(itertools.pairwise(flat))
        short = [(a[-1], b[0]) for a, b in pairs if len(a) <= SHORT]
        long_ = [(a[-1], b[0]) for a, b in pairs if len(a) > SHORT]
        rows.append(
            f"| {LABELS[key]} | {mean:.2f} | {share:.2f} | "
            f"{_boundary([(a[-1], b[0]) for a, b in pairs]):.3f} | "
            f"{_boundary(short):.3f} | {_boundary(long_):.3f} |")
    return "\n".join(rows)


def _line_table() -> str:
    rows = [_head(("корпус", "стык", "внутри строки", "между строками",
                   "доля межстрочных"))]
    for key in KEYS:
        lines = _lines(key)
        flat = [w for line in lines for w in line]
        inside: list[tuple[str, str]] = []
        across: list[tuple[str, str]] = []
        for line in lines:
            inside.extend((a[-1], b[0]) for a, b in itertools.pairwise(line))
        for a, b in itertools.pairwise(lines):
            across.append((a[-1][-1], b[0][0]))
        share = len(across) / (len(inside) + len(across)) if inside or across else 0.0
        rows.append(
            f"| {LABELS[key]} | {_boundary([(a[-1], b[0]) for a, b in itertools.pairwise(flat)]):.3f} | "
            f"{_boundary(inside):.3f} | {_boundary(across):.3f} | {share:.2f} |")
    return "\n".join(rows)


def _volume_table() -> str:
    keys = ("manuscript", "martino", "dante")
    rows = [_head(("корпус", *(f"{n:,}".replace(",", " ") for n in FOLDS)))]
    for key in keys:
        toks = [w for line in _lines(key) for w in line]
        cells = []
        for n in FOLDS:
            cells.append(f"{M.metrics(toks[:n])['boundary']:.3f}"
                         if n <= len(toks) else "—")
        rows.append(f"| {LABELS[key]} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main() -> None:
    length = _length_table()
    line = _line_table()
    volume = _volume_table()
    md = "\n".join([
        "# Где в корпусе живёт стык: длина слова, разрывы строк, объём",
        "",
        "Статус: наблюдение. Канон не меняет; отвечает на вопрос, чем проза",
        "ослабляет буквенный стык.",
        "",
        "## Вопрос",
        "",
        "Стык рукописи (0,166) в 2–7 раз выше прозы. Это свойство «прозы вообще»",
        "или следствие длины слов и разрывов строк? Пара — два соседних слова;",
        "если слова длиннее, буквы на стыке значат меньше, а строка вставляет",
        "пары, которых в языке нет.",
        "",
        "## Предсказание",
        "",
        PREDICTION,
        "",
        "Предсказание записано до прогона.",
        "",
        "## Что сделано",
        "",
        f"Глифы, первые {SIZE_TEXT} токенов корпуса (короче — весь корпус).",
        "Стык — `metrics.boundary` на парах соседних слов: (а) весь корпус;",
        "(б) только пары с первым словом длиной ≤ 4; (в) только пары с первым",
        "словом длиннее 4; (г) пары внутри строки; (д) пары на разрыве строк;",
        "(е) стык префиксов 1 000 … 30 000 токенов.",
        "",
        "## Числа",
        "",
        "### Длина первого слова",
        "",
        length,
        "",
        "### Позиция: внутри строки и на разрыве",
        "",
        line,
        "",
        "### Объём: стык префикса",
        "",
        volume,
        "",
        "## Итог",
        "",
        "Стык концентрируется в коротких словах: у всех корпусов `w1 ≤ 4` даёт",
        "0,12–0,21, длинные слова — 0,00–0,07.",
        "",
        "Строки: у рукописи настоящий разрыв почти убивает пару — 0,010 на",
        "разрыве против 0,189 внутри строки. У прозы механический разрез через",
        "9 слов ничего не убивает (Cucina 0,094 на разрезе против 0,110 внутри;",
        "EMLAP 0,042 против 0,039): деление на строки у чужих корпусов",
        "типографское, и «стык между строками» у прозы не значит ничего. Поэтому",
        "строка объясняет разницу «рукопись — проза» только тем, что у рукописи",
        "концы строк настоящие.",
        "",
        "Объём: стык зависит от числа токенов — на префиксах до 5 000 он гуляет",
        "на 0,02–0,04 (рукопись: 0,119–0,134; Dante: 0,367→0,084). Сравнения",
        "ниже 30 000 токенов — шум, а не свойство текста (Martino 5 241 и Pliny",
        "9 992 токенов в `boundary_transfer.md`).",
        "",
        "## Что это опровергнет",
        "",
        "Если короткие слова в прозе держат тот же стык, что и в рукописи, а",
        "разрывы строк его не меняют, то высокая связь рукописи — не длина и не",
        "строка, и объяснение надо искать в другом месте.",
        "",
        "## Ограничения",
        "",
        "«Длина слова» считается в глифах, а не в EVA-знаках. У чужих корпусов",
        "строки нарезаны механически по 9 слов: настоящего деления на строки в",
        "исходниках нет, поэтому «между строками» у них — это разрез через",
        "9 слов, а не конец фразы. Вывод о строках опирается на рукопись, у",
        "которой строки настоящие.",
    ])
    print(length)
    print()
    print(line)
    print()
    print(volume)
    print()
    print(R.write(R.MECHANISMS, "boundary_structure.md", md))


if __name__ == "__main__":
    main()
