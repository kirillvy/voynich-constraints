#!/usr/bin/env python3
"""Единое оформление таблиц: один список мерок, одни подписи, одни форматы.

Любая таблица в проекте собирается здесь, чтобы два прогона одного и того же
эксперимента нельзя было сравнить «на глаз» по-разному.

    from scripts.lib.out import tables
    tables.show([("Cucina", m)])              # печать
    s = tables.table([("Cucina", m)])         # строка markdown
    tables.row("Cucina", m)                   # одна строка без заголовка

Дополнительные колонки (токенов, концентрация, «внутри/рук.») передаются
аргументом extra=[...] и описываются extra_head=[...].
"""
METRICS = ["types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"]

HEAD = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
        "succ": "продолж", "top10": "топ-10", "within": "внутри", "boundary": "стык"}

FMT = {"types": "%.0f", "hapax": "%.1f", "length": "%.2f", "h2": "%.2f",
       "succ": "%.2f", "top10": "%.1f", "within": "%.2f", "boundary": "%.3f"}

MIN_TOK = 300  # куски меньше этого по числу токенов не считаются

def cell(key, value):
    s = FMT[key] % value
    return s + "%" if key in ("hapax", "top10") else s

def header(first="корпус", pre_head=(), extra_head=()):
    cols = [first] + list(pre_head or ()) + [HEAD[k] for k in METRICS] + list(extra_head or ())
    return "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols)

def row(name, m, pre=(), extra=()):
    cells = ([str(name)] + [str(x) for x in pre]
             + [cell(k, m[k]) for k in METRICS] + [str(x) for x in extra])
    return "| " + " | ".join(cells) + " |"

def table(rows, first="корпус", pre_head=(), extra_head=(), pres=None, extras=None):
    out = [header(first, pre_head, extra_head)]
    for i, (name, m) in enumerate(rows):
        out.append(row(name, m, pres[i] if pres else (),
                       extras[i] if extras else ()))
    return "\n".join(out)

def show(rows, first="корпус", pre_head=(), extra_head=(), pres=None, extras=None):
    print(table(rows, first, pre_head, extra_head, pres, extras))


if __name__ == "__main__":
    try:
        from scripts.lib.core.canon import EVA
    except ImportError:
        EVA = {"types": 0, "hapax": 0, "length": 0, "h2": 0, "succ": 0, "top10": 0, "within": 0, "boundary": 0}
    show([("рукопись", EVA)])

def reference(unit="eva"):
    """Эталон рукописи из canon.py — всегда актуальный, без копий в скриптах."""
    from scripts.lib.core import canon
    return dict(canon.GLYPH if unit == "glyph" else canon.EVA)

def ref_row(name="рукопись", unit="eva", pre=(), extra=()):
    """Строка эталона в том же формате, что и все остальные строки таблицы."""
    return row(name, reference(unit), pre, extra)

def ref_line(unit="eva", name="рукопись"):
    """Однострочная запись эталона для печати без шапки."""
    m = reference(unit)
    return (f"{name}  типы {m['types']:.0f}  гапакс {m['hapax']:.1f}%  "
            f"длина {m['length']:.2f}  h2 {m['h2']:.2f}  продолж {m['succ']:.2f}  "
            f"топ-10 {m['top10']:.1f}%  внутри {m['within']:.2f}  стык {m['boundary']:.3f}")
