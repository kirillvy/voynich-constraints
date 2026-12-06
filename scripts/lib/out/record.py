"""Типизированная запись результата: сначала json, потом человекочитаемая таблица.

Зачем: диффы. Скрипт пишет `results/data/<имя>.json` с фиксированной схемой,
а печать и markdown собираются из него. Тогда изменение числа видно в git
как изменение одного поля, а не как переформатированная таблица.

    from scripts.lib.out import record as rec
    r = rec.make("tune_cucina",
                 columns=rec.METRIC_COLUMNS + [("C", "C", "%d")],
                 rows=[{"C": 200, "types": 5292, ...}],
                 params={"источник": "cucina.txt"},
                 notes=["лучшие 5 точек"])
    rec.save(r)          # results/data/tune_cucina.json
    print(rec.render(r)) # таблица в консоль

Схема (schema=1):
    name, schema, generated_by, command, head, params, notes,
    columns[{key,title,fmt}], rows[{...}]

`command` и `head` — след запуска: чем и на каком коммите сделана запись.
Они попадают и в json, и в `.md` (через results.write), поэтому запись
объясняет себя без внешнего журнала.
"""
import json
import os
import sys

from scripts.lib.out import provenance as _P
from scripts.lib.out import results as R
from scripts.lib.out import tables as _T

SCHEMA = 1

# Колонки чисел — те же, что в таблицах (порядок и подписи из tables.py).
METRIC_COLUMNS = [(k, _T.HEAD[k], _T.FMT[k]) for k in _T.METRICS]

def make(name, columns, rows, params=None, notes=None, source=None):
    """Собрать запись. rows — список словарей; ключи обязаны быть в columns."""
    cols = [{"key": k, "title": t, "fmt": f} for k, t, f in columns]
    keys = {c["key"] for c in cols}
    for i, row in enumerate(rows):
        extra = set(row) - keys
        if extra:
            raise ValueError("%s: строка %d содержит колонки вне схемы: %s"
                             % (name, i, ", ".join(sorted(extra))))
    return {"schema": SCHEMA, "name": name,
                "generated_by": source or _caller(),
                "command": _P.command(), "head": _P.script_sha(),
                "params": params or {}, "notes": list(notes or []),
                "columns": cols, "rows": rows}

def _caller():
    try:
        return os.path.relpath(sys.argv[0], os.getcwd())
    except (OSError, ValueError):
        return "?"

def _stable(x, nd=6):
    """Float до 6 знаков: разные версии python дают последний бит по-разному."""
    if isinstance(x, float):
        return round(x, nd)
    if isinstance(x, dict):
        return {k: _stable(v, nd) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_stable(v, nd) for v in x]
    return x

def save(rec, section=None):
    """Записать в results/data/<имя>.json (отсортированные ключи, стабильный float).

    Имя обязано быть объявлено в `results.RECORDS` — иначе это «файл на память»,
    а не запись проекта.
    """
    if section in (None, R.DATA) and rec["name"] not in R.RECORDS:
        raise ValueError("запись {!r} не объявлена в results.RECORDS".format(rec["name"]))
    p = R.path(section or R.DATA, rec["name"] + ".json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(_stable(rec), f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    return p

def load(name):
    with open(R.path(R.DATA, name + ".json"), encoding="utf-8") as f:
        return json.load(f)

def _fmt(col, v):
    try:
        return col["fmt"] % v
    except (TypeError, ValueError):
        return str(v)

def render(rec, md=True):
    """Таблица из записи: markdown (для файла) или выровненный текст."""
    cols = rec["columns"]
    head = [c["title"] for c in cols]
    body = [[_fmt(c, row.get(c["key"])) for c in cols] for row in rec["rows"]]
    if md:
        out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        out += ["| " + " | ".join(r) + " |" for r in body]
    else:
        widths = [max(len(h), *(len(r[i]) for r in body)) if body else len(h)
                  for i, h in enumerate(head)]
        out = ["  ".join(h.ljust(w) for h, w in zip(head, widths))]
        out += ["  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in body]
    if rec.get("notes"):
        out += ["", *("  " + n for n in rec["notes"])]
    return "\n".join(out)

def compare(a, b, keys=("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")):
    """Сравнить две записи построчно: те же колонки, значение до, после, разница.

    Строки сопоставляются по первой колонке (обычно это имя корпуса или точки).
    Возвращает новую запись: можно печатать и сохранять как обычный результат.
    """
    key = a["columns"][0]["key"]
    left = {row[key]: row for row in a["rows"]}
    right = {row[key]: row for row in b["rows"]}
    rows = []
    for name, left_row in left.items():
        if name not in right:
            continue
        right_row = right[name]
        row = {key: name}
        for k in keys:
            x, y = left_row.get(k), right_row.get(k)
            if x is None or y is None:
                continue
            row[k + "_было"] = x
            row[k + "_стало"] = y
            row[k + "_разн"] = round(y - x, 3)
        rows.append(row)
    cols = [(key, "строка", "%s")]
    for k in keys:
        cols += [(k + "_было", k + " было", "%.3f"), (k + "_стало", k + " стало", "%.3f"),
                 (k + "_разн", k + " разн", "%+.3f")]
    return make(a["name"] + "_vs_" + b["name"], cols, rows,
                params={"сравнение": "{} → {}".format(a["name"], b["name"])},
                source="scripts/lib/record.py::compare")

def write_md(rec, section=None, name=None):
    """Записать markdown-версию записи (по умолчанию — рядом с json).

    След берётся из самой записи (`command`/`head`), а не из текущего процесса:
    json и md должны говорить об одном запуске.
    """
    name = name or rec["name"]
    text = f"# {name}\n\n"
    if rec.get("params"):
        text += ", ".join("{}: {}".format(*kv) for kv in rec["params"].items()) + "\n\n"
    prov = (rec.get("command"), rec.get("head"))
    return R.write(section or R.DATA, name + ".md", text + render(rec) + "\n",
                   provenance=prov)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("использование: ./run -m scripts.lib.record <имя> [--md]")
        print("             : ./run -m scripts.lib.record <a> --compare <b>")
        print("записи:", ", ".join(sorted(R.RECORDS)))
        raise SystemExit(2)
    if "--compare" in sys.argv:
        other = sys.argv[sys.argv.index("--compare") + 1]
        print(render(compare(load(args[0]), load(other)), md=False))
    else:
        print(render(load(args[0]), md="--md" in sys.argv))
