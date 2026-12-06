"""Подписи банок: где лежит таблица подписей и как её читать."""
from __future__ import annotations

import csv

from notebooks.core import config

LABELS_PATH = config.LABELS_PATH


def jar_labels() -> list[dict]:
    """Уникальные подписи банок: label, page, line_id (в порядке labels.tsv)."""
    out: list[dict] = []
    seen: set[str] = set()
    with open(LABELS_PATH, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if row.get("kind") != "jar":
                continue
            label = (row.get("label") or "").strip()
            if not label or label in seen:
                continue
            seen.add(label)
            out.append({
                "label": label,
                "page": row.get("page", ""),
                "line_id": row.get("line_id", ""),
            })
    return out
