"""Сопоставление подписей банок: фасад модуля.

Код разложен: `labels` (таблица подписей), `candidates` (кандидаты ADR-0011,
составные чтения, две правки), `interpretations` (решения о подписях).
Публичные имена реэкспортируются как раньше.
"""
from __future__ import annotations

from notebooks.jars.candidates import (
    alternatives,
    candidates,
    compound_candidates,
    compound_splits,
    jar_stats,
    match_label,
    neighbors,
    readings,
    reliability,
    two_edit_candidates,
)
from notebooks.jars.interpretations import (
    COLUMNS,
    CONFIDENCE,
    INTERPRETATIONS,
    INTERPRETATIONS_PATH,
    ensure_interpretations,
    interpretations,
    remove_interpretation,
    save_interpretation,
)
from notebooks.jars.labels import LABELS_PATH, jar_labels

__all__ = [
    "COLUMNS",
    "CONFIDENCE",
    "INTERPRETATIONS",
    "INTERPRETATIONS_PATH",
    "LABELS_PATH",
    "alternatives",
    "candidates",
    "compound_candidates",
    "compound_splits",
    "ensure_interpretations",
    "interpretations",
    "jar_labels",
    "jar_stats",
    "match_label",
    "neighbors",
    "readings",
    "reliability",
    "remove_interpretation",
    "save_interpretation",
    "two_edit_candidates",
]
