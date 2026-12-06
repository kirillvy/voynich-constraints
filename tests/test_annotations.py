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


def test_v101_common_mapping():
    from scripts.analysis.annotations.v101_map import load_alphabet, to_v101

    table = load_alphabet()
    assert to_v101("ch", table)[0] == "1"
    assert to_v101("sh", table)[0] == "2"
    assert to_v101("iin", table)[0] == "m"
    assert to_v101("qokaiin", table)[0] == "4oham"
    assert to_v101("sheeky", table)[0] == "2Ch9"


def test_v101_covers_all_syllables():
    from notebooks.helpers import syllables
    from scripts.analysis.annotations.v101_map import load_alphabet, to_v101

    table = load_alphabet()
    unknown = {unit: to_v101(unit, table)[1] for unit in syllables.learned_units() if to_v101(unit, table)[1]}
    assert not unknown, unknown
