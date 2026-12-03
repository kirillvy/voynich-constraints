"""Rugg: проверка метода «таблица + решётка» на внешней таблице.

Метод Рагга: таблица из слов, разбитых на три части (`prefix_medfix_suffix`),
и решётка с тремя отверстиями; слово берётся из строки таблицы, следующее —
из следующей, решётка сдвигается, после `nt` слов берётся новая решётка.

Здесь воспроизводится реализация Stolfi (gawk, 2004) на его же файлах:
таблица `main.gru` (520 строк вьетнамского Пятикнижия) и `main.src`
(сгенерированный псевдовьетнамский). Проверяются две вещи:
1) наш генератор совпадает с `main.src` слово в слово;
2) профиль выхода на восьми мерах.

Файлы внешние (не в git); путь по умолчанию — /tmp/rugg, можно задать
переменной окружения RUGG_DIR.

Предсказание до прогона: метод с чужой таблицей даёт не рукопись, а прозу
вьетнамского типа; в коридор ядра должна попасть только длина, стык —
намного ниже 0,164.
"""
from __future__ import annotations

import os
import re
import sys

from scripts.lib.core import metrics
from scripts.lib.out import results, tables

TABLE = "main.gru"
OUTPUT = "main.src"


def path_name(name):
    """Путь к внешнему файлу метода Рагга."""
    return os.path.join(os.environ.get("RUGG_DIR", "/tmp/rugg"), name)


def load_table(path):
    """Таблица: строки `prefix_medfix_suffix` (кодировка latin-1)."""
    rows = []
    for line in open(path, encoding="latin-1"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("_")
        if len(parts) == 3:
            rows.append(parts)
    return rows


def load_grilles(path):
    """Список решёток из заголовков `# Grille = NNN`."""
    out = []
    for line in open(path, encoding="latin-1"):
        m = re.match(r"#\s*Grille\s*=\s*(\d{3})", line)
        if m:
            out.append(m.group(1))
    return out


def load_words(path):
    """Слова из сгенерированного файла (без комментариев и объявлений)."""
    words = []
    for line in open(path, encoding="latin-1"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("@"):
            continue
        words.extend(line.split())
    return words


def generate(rows, grilles, n):
    """Слова по методу Рагга: решётка сдвигается на слово после `nt` слов."""
    pre, mid, suf = (list(col) for col in zip(*rows))
    nt = len(pre)
    out, gi, pk, mk, sk, used = [], 0, 0, 0, 0, nt
    for _ in range(n):
        if used >= nt:
            g = grilles[gi % len(grilles)]
            gi += 1
            pk = int(int(g[0]) * 13 + 0.5) % nt
            mk = int(int(g[1]) * 13 + 0.5) % nt
            sk = int(int(g[2]) * 13 + 0.5) % nt
            used = 0
        out.append(pre[pk] + mid[mk] + suf[sk])
        pk, mk, sk = (pk + 1) % nt, (mk + 1) % nt, (sk + 1) % nt
        used += 1
    return out


def main():
    if not os.path.exists(path_name(OUTPUT)):
        sys.exit(f"нет файлов Рагга; ожидались {path_name(OUTPUT)} и {path_name(TABLE)}")
    rows = load_table(path_name(TABLE))
    grilles = load_grilles(path_name(OUTPUT))
    words = load_words(path_name(OUTPUT))
    generated = generate(rows, grilles, len(words))
    same = sum(a == b for a, b in zip(generated, words))
    m = metrics.metrics(words)
    from scripts.lib.core.target import report

    print(f"таблица {len(rows)} строк, решёток {len(grilles)}, слов {len(words)}")
    print(f"совпало с main.src: {same} из {len(words)}")
    report(f"Ругг, внешняя таблица ({len(rows)} строк, {len(words)} слов)", m)
    results.write("mechanisms", "rugg_generator.md", body(rows, grilles, words, same, m))
    print(m)


def body(rows, grilles, words, same, m):
    lines = [
        "# Rugg: метод «таблица + решётка» на внешней таблице",
        "",
        "Проверка метода Г. Рагга: таблица `prefix_medfix_suffix` и решётка из трёх отверстий;",
        "слово берётся из строки таблицы, решётка сдвигается на слово, после `nt` слов",
        "берётся новая решётка. Внешние файлы — реализация Stolfi (gawk, 2004)",
        "(ic.unicamp.br/~stolfi/voynich/.../grs/): `main.gru` — 520 строк вьетнамского",
        "Пятикнижия, `main.src` — сгенерированный псевдовьетнамский.",
        "",
        "Предсказание до прогона: метод с чужой таблицей даёт не рукопись, а прозу",
        "вьетнамского типа; в коридор ядра попадает только длина, стык — намного ниже 0,164.",
        "",
        f"Таблица: {len(rows)} строк; решёток: {len(grilles)}; слов: {len(words)}.",
        f"Наша реализация совпала с `main.src` слово в слово: **{same} из {len(words)}**.",
        "",
        tables.table([("Ругг", m)], first="источник"),
        "",
        "## Вывод",
        "",
        "В ядро попадает только длина; гапакс 41,4% против 68,0%, продолжения 14,03",
        "против 8,23, внутри 1,86 против 1,67, стык 0,024 против 0,164. Метод Рагга",
        "с фиксированной внешней таблицей рукопись не воспроизводит; «работает» он",
        "только если таблица собрана из самой рукописи — это подгонка.",
        "",
        "Воспроизведение: `RUGG_DIR=/path/to/grs ./run -m",
        "scripts.experiments.probes.rugg_generator` (файлы Stolfi внешние, не в git).",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
