"""Константы среды: файлы, колонки, разделы, пороги ворот.

Здесь нет расчётов — только то, что должно совпадать у ноутбука и тестов.
"""
from __future__ import annotations

from pathlib import Path

from scripts import REPO

# --- файлы словаря ---------------------------------------------------------
VOCAB = "vocabulary.tsv"
VOCAB_PATH = Path(REPO) / "data" / "annotations" / VOCAB
DEFERRED = "deferred.tsv"
DEFERRED_PATH = Path(REPO) / "data" / "annotations" / DEFERRED
DECOMPOSITIONS = "decompositions.tsv"
DECOMPOSITIONS_PATH = Path(REPO) / "data" / "annotations" / DECOMPOSITIONS
LABELS_PATH = Path(REPO) / "data" / "annotations" / "labels.tsv"

COLUMNS = ("type", "prefix", "core", "ending", "meaning",
           "confidence", "source", "pages", "updated")
# confidence: unknown — не назначено, guess — догадка, confirmed — внешний источник.
CONFIDENCE = ("unknown", "guess", "confirmed")
CONFIDENCE_RU = {"unknown": "не знаю", "guess": "догадка",
                 "confirmed": "внешний источник"}

DECISION_COLUMNS = ("type", "decomposition", "note", "updated")

# Ворота словаря — из ADR-0010 (критерии приёмки). Это не числа рукописи,
# а порог этапа; менять только вместе с ADR.
GATE = {"confirmed_types": 1000, "confirmed_token_share": 0.50}

SECTION_ORDER = ("herbal", "pharmaceutical", "astronomical", "zodiac",
                 "cosmological", "biological", "stars", "text_only")
SECTION_TITLES = {
    "herbal": "травник",
    "pharmaceutical": "фармацевтика",
    "astronomical": "астрономия",
    "zodiac": "зодиак",
    "cosmological": "космология",
    "biological": "биология",
    "stars": "звёзды",
    "text_only": "только текст",
}


def list_vocabularies() -> list[Path]:
    """Все словари разметки: канонический и альтернативные `vocabulary-*.tsv`.

    Альтернативные файлы нужны, чтобы пробовать разные гипотезы, не затирая
    основной словарь. `deferred.tsv` сюда не входит — это не словарь.
    """
    base = VOCAB_PATH.parent
    if not base.is_dir():
        return [VOCAB_PATH]
    out = [VOCAB_PATH]
    out += [p for p in sorted(base.glob("vocabulary-*.tsv")) if p.is_file()]
    return out


def vocabulary_name(path=VOCAB_PATH) -> str:
    """Короткое имя словаря для подписи в ноутбуке."""
    path = Path(path)
    try:
        return str(path.relative_to(Path(REPO) / "data" / "annotations"))
    except ValueError:
        return str(path)
