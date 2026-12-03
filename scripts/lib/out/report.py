#!/usr/bin/env python3
"""Вывод в консоль: одна дорога для строк, таблиц и заметок.

Скрипты не собирают формат сами. Всё, что печатается, идёт через этот модуль,
а таблицы — через `tables.py`, чтобы один и тот же набор чисел выглядел
одинаково в любом прогоне.

    from scripts.lib.out import report as rep

    rep.title("Устройство: подгонка")
    rep.line("рукопись", canon.EVA)              # строка в формате таблицы
    rep.line("устройство", m)                    # те же колонки
    rep.note("16 066 слов, 30 000 токенов")      # пояснение
    rep.kv({"строк": 4100, "токенов": 35 201})   # пары «ключ — значение»
    rep.warn("стык на 30k шумит")                # предупреждение
"""
import os as _os

from scripts.lib.out import tables as _T

_HEADER_PRINTED = {"on": False}
_QUIET = {"on": bool(_os.environ.get("VOYNICH_QUIET"))}

def _p(*a, **k):
    if not _QUIET["on"]:
        print(*a, **k)

def quiet(on=True):
    """Выключить вывод (для тестов и вложенных вызовов)."""
    _QUIET["on"] = bool(on)

def title(text):
    _p("\n" + text)

def note(*parts, end="\n"):
    """Строка комментария: note("a", 1, "b") → «  a 1 b»."""
    _p("  " + " ".join(str(x) for x in parts), end=end)

def warn(text):
    _p("  ! " + text)

def kv(pairs):
    """Пары «ключ — значение», выровненные по самому длинному ключу."""
    if isinstance(pairs, dict):
        pairs = list(pairs.items())
    w = max(len(str(k)) for k, _ in pairs)
    for k, v in pairs:
        _p("  %-*s %s" % (w, k, v))

def header(first="текст", pre_head=None, extra_head=None):
    """Напечатать шапку таблицы чисел (колонки — из tables.py)."""
    _p(_T.header(first, pre_head, extra_head))
    _HEADER_PRINTED["on"] = True

def line(name, m, pre=(), extra=()):
    """Строка таблицы чисел. m — словарь metrics()."""
    if not _HEADER_PRINTED["on"]:
        header()
    _p(_T.row(name, m, pre, extra))

def table(rows, first="текст", pre_head=None, extra_head=None,
          pres=lambda r: (), extras=lambda r: ()):
    """Шапка и все строки: rows = [(имя, метрики), …]."""
    header(first, pre_head, extra_head)
    for name, m in rows:
        line(name, m, pres((name, m)), extras((name, m)))

def reset():
    _HEADER_PRINTED["on"] = False

def params(**cfg):
    """Параметры прогона одной строкой: `C=200 r=0.30 eps=0.10`.

    Числа выводятся без хвостовых нулей, целые — без точки.
    """
    out = []
    for k, v in cfg.items():
        if isinstance(v, float):
            out.append("%s=%.2f" % (k, v))
        else:
            out.append("%s=%s" % (k, v))
    return " ".join(out)

def scored(name, m, mean, worst, pre=(), extra=()):
    """Строка с оценкой: имя, средняя и худшая ошибка, затем числа метрик."""
    line(name, m, pre=("ср %.3f" % mean, "макс %.3f" % worst) + tuple(pre),
         extra=extra)

def audit(root=None):
    """Сколько строк таблиц ещё собирается руками (%‑форматом).

    Это не запрет, а счётчик долга: перевод на line() идёт постепенно.
    """
    import os
    import re
    if root is None:
        from scripts import SCRIPTS as root
    pat = re.compile(r'print\(\s*"%[-\d]*\w*.*тип')
    found = []
    for base, _d, files in os.walk(root):
        if "__pycache__" in base:
            continue
        for f in files:
            if not f.endswith(".py"):
                continue
            p = _os.path.join(base, f)
            n = sum(1 for ln in open(p, encoding="utf-8", errors="ignore")
                    if pat.search(re.sub(r"#.*$", "", ln)))
            if n:
                found.append((n, _os.path.relpath(p, root)))
    found.sort(reverse=True)
    _p("\nрукописных строк таблиц: %d в %d файлах" % (sum(n for n, _ in found), len(found)))
    for n, p in found[:12]:
        _p("  %2d  %s" % (n, p))
    return found


if __name__ == "__main__":
    from scripts.lib.core.canon import EVA
    title("report.py — пример")
    line("рукопись", EVA)
    note("строка собрана tables.row(), шапка — tables.header()")
    kv({"разделов results": 6, "модулей lib": 10})
    audit()
