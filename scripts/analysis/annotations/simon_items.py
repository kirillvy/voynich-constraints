"""Сборка simon_items.tsv из ручного списка «вещей» Симона Генуэзского.

Исходник — data/annotations/simon_items.txt, строки «Голова: синоним1, синоним2»
(1690 строк). Выход — длинная таблица: имя, группа (голова), вид записи.

Запуск: ./run -m scripts.analysis.annotations.simon_items
"""
import csv
import os

from scripts import REPO

SRC = os.path.join(REPO, "data", "annotations", "simon_items.txt")
DST = os.path.join(REPO, "data", "annotations", "simon_items.tsv")


def main():
    rows = []
    for line in open(SRC, encoding="utf-8"):
        line = line.strip()
        if ":" not in line:
            continue
        head, rest = line.split(":", 1)
        head = head.strip()
        if not head:
            continue
        rows.append((head, head, "head"))
        for syn in rest.split(","):
            syn = syn.strip()
            if len(syn) > 2:
                rows.append((syn, head, "synonym"))
    with open(DST, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("name", "group", "kind"))
        w.writerows(rows)
    print(f"{DST}: {len(rows)} строк")


if __name__ == "__main__":
    main()
