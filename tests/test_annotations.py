"""Внешние списки названий: Tractatus и Симон.

Проверяем не полноту перевода, а форму данных: список статей Tractatus
должен быть стабильным и пересекаться с именами Симона хотя бы частично.
"""
from __future__ import annotations

import csv
from pathlib import Path

from scripts import REPO


def rows(name: str) -> list[dict]:
    path = Path(REPO) / "data" / "annotations" / name
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_tractatus_titles_shape():
    rows_ = rows("tractatus_titles.tsv")
    assert len(rows_) == 441
    assert len({r["name"] for r in rows_}) == 440
    assert rows_[0]["name"] == "aloen"
    assert all(r["kind"] == "article" for r in rows_)
    assert all(r["source"].startswith("Tractatus") for r in rows_)


def test_simon_and_tractatus_overlap():
    tractatus = {r["name"] for r in rows("tractatus_titles.tsv")}
    simon = {r["name"].lower() for r in rows("simon_items.tsv")}
    assert len(simon) > 2000
    common = tractatus & simon
    assert len(common) >= 20, sorted(common)
