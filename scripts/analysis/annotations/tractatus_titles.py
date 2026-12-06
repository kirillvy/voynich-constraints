"""Сборка списка статей Tractatus de herbis из оглавления.

Источник — `data/third_party/tractatus.txt` (в git не лежит, лицензия издания
неясна), строки оглавления вида `De aloen`. Это не текст статей, а только
названия; они нужны как внешняя опора для криба по банкам (ADR-0011).

Выход: `data/annotations/tractatus_titles.tsv`, колонки:
`order, title, name, group, kind, line, source`.

Запуск: ./run -m scripts.analysis.annotations.tractatus_titles
"""
from __future__ import annotations

import csv
import os
import re

from scripts import REPO
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C

SRC = os.path.join(REPO, "data", "annotations", "tractatus_titles.tsv")
TITLE = re.compile(r"De\s+([A-Za-z][A-Za-z ]{2,60})\s*$")


def main() -> None:
    path = C.path(corpora.CORPORA["tractatus"]["file"])
    rows = []
    for line_no, line in enumerate(open(path, encoding="utf-8", errors="ignore"), 1):
        m = TITLE.match(line.rstrip("\n"))
        if not m:
            continue
        name = m.group(1).strip().lower()
        rows.append({
            "order": len(rows) + 1,
            "title": f"De {name}",
            "name": name,
            "group": name,
            "kind": "article",
            "line": line_no,
            "source": "Tractatus de herbis, оглавление",
        })
    with open(SRC, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=("order", "title", "name", "group", "kind", "line", "source"),
                           delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{SRC}: {len(rows)} статей; уникальных имён {len({r['name'] for r in rows})}")


if __name__ == "__main__":
    main()
