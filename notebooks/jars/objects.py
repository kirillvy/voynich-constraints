"""Подписи объектов (не банок): чтение, bbox и визуальные вердикты.

`labels.tsv` помечает 42 подписи как `jar`, остальные 192 — как `object`.
Для object-подписей bbox берётся из LeafHandForensics там, где он есть;
35 подписей остаются без bbox и обводятся вручную.
"""
from __future__ import annotations

import csv
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from notebooks.core.config import LABELS_PATH


def _now() -> str:
    """UTC-таймштамп записи; не константа, иначе `updated` у всех строк одинаков."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

OBJECT_BOXES = "object_labels.tsv"
OBJECT_BOXES_PATH = Path(LABELS_PATH).parent / OBJECT_BOXES
ROOT_MATCHES = "root_matches.tsv"
ROOT_MATCHES_PATH = Path(LABELS_PATH).parent / ROOT_MATCHES
BOX_COLUMNS = ("label", "page", "row", "order", "line_id", "image",
               "x", "y", "w", "h", "note", "updated")
MATCH_COLUMNS = ("line_id", "label", "left_page", "right_page", "base",
                 "verdict", "note", "updated")


def _read(path: Path) -> list[dict[str, str]]:
    if not Path(path).is_file():
        return []
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _write(path: Path, columns: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(columns), delimiter="\t",
                                    extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def object_labels() -> list[dict[str, str]]:
    """Все object-подписи из labels.tsv."""
    return [r for r in _read(LABELS_PATH) if r.get("kind") == "object"]


def object_boxes() -> list[dict[str, str]]:
    """Таблица object-подписей с bbox (157 из 192 с координатами)."""
    return _read(OBJECT_BOXES_PATH)


def object_by_line(line_id: str) -> dict[str, str]:
    for row in object_labels():
        if row.get("line_id") == line_id:
            return row
    return {}


def object_box(line_id: str) -> dict[str, str]:
    for row in object_boxes():
        if row.get("line_id") == line_id:
            return row
    return {}


def save_object_box(line_id: str, image: str, x: float, y: float,
                    w: float, h: float, note: str = "") -> None:
    rows = object_boxes()
    row = object_by_line(line_id)
    if not row:
        return
    record = {
        "label": row.get("label", ""), "page": row.get("page", ""),
        "row": row.get("row", ""), "order": row.get("order", ""),
        "line_id": line_id, "image": image,
        "x": f"{x:.2f}", "y": f"{y:.2f}", "w": f"{w:.2f}", "h": f"{h:.2f}",
        "note": note, "updated": _now(),
    }
    replaced = False
    for i, current in enumerate(rows):
        if current.get("line_id") == line_id:
            rows[i] = record
            replaced = True
            break
    if not replaced:
        rows.append(record)
    _write(OBJECT_BOXES_PATH, BOX_COLUMNS, rows)


def object_matches() -> list[dict[str, str]]:
    return _read(ROOT_MATCHES_PATH)


def save_object_match(line_id: str, right_page: str, base: str,
                      verdict: str, note: str = "") -> None:
    row = object_by_line(line_id)
    if not row:
        return
    record = {
        "line_id": line_id, "label": row.get("label", ""),
        "left_page": row.get("page", ""), "right_page": right_page,
        "base": base, "verdict": verdict, "note": note,
        "updated": _now(),
    }
    rows = [r for r in object_matches() if r.get("line_id") != line_id]
    rows.append(record)
    _write(ROOT_MATCHES_PATH, MATCH_COLUMNS, rows)
