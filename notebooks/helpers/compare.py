"""Сравнение рукописи с чужими корпусами (равные объёмы 30 000)."""
from __future__ import annotations

import csv

from notebooks.helpers.config import LABELS_PATH
from scripts.lib.core import metrics as C
from scripts.lib.out import corpora, corpus


def available_corpora():
    keys = corpora.keys()
    return [(corpora.title(k), k) for k in keys if corpora.exists(k)]


def label_tokens():
    if not LABELS_PATH.exists():
        return []
    with open(LABELS_PATH, encoding="utf-8", newline="") as f:
        return [(row.get("label") or "").strip().lower()
                for row in csv.DictReader(f, delimiter="\t")
                if (row.get("label") or "").strip()]


def comparison_rows(keys, include_labels=True, n=30000):
    """Таблица сравнения: рукопись, выбранные корпуса, подписи.

    Объёмы равные (30 000), кроме подписей: их всего несколько сотен слов,
    поэтому строка подписей — контекст, а не сравнение по объёму.
    """
    rows = []
    man = corpus.manuscript()
    rows.append(("Рукопись Войнича", C.metrics(corpus.sample(man, n)),
                 min(len(man), n)))
    rows += [(t, m, k) for (t, m, k) in corpora.table(keys, n=n)]
    if include_labels:
        lab = label_tokens()
        if lab:
            rows.append(("Подписи (контекст)", C.metrics(lab), len(lab)))
    out = []
    for title, m, k in rows:
        row = {"корпус": title, "токенов": k}
        row.update({key: round(m[key], 3) for key in
                    ("types", "hapax", "length", "h2", "succ", "top10",
                     "within", "boundary")})
        out.append(row)
    return out
