"""Среда словаря: один публичный вход для ноутбука.

`from jupyter import voynich as V` — все функции ниже. Модули внутри:
config (константы), storage (TSV), records (рукопись), syllables (слоги),
progress (прогресс), display (HTML), styles (CSS), compare, gate, status.
"""
from __future__ import annotations

from .config import (
    COLUMNS,
    CONFIDENCE,
    CONFIDENCE_RU,
    DEFERRED,
    DEFERRED_PATH,
    GATE,
    LABELS_PATH,
    SECTION_ORDER,
    SECTION_TITLES,
    VOCAB,
    VOCAB_PATH,
    list_vocabularies,
    vocabulary_name,
)
from .records import (
    line_ids,
    line_record,
    next_unassigned,
    next_unsplit,
    page_ids,
    pages_of,
    priority_words,
    records,
    section_table,
    section_title,
    sections_with_text,
    top_words,
    type_meta,
    unassigned,
    unsplit,
    word_stats,
    words,
)
from .storage import (
    defer_entry,
    deferred,
    ensure_vocabulary,
    deferred_words,
    remove_entry,
    save_entry,
    undefer_entry,
    vocabulary,
)
from .syllables import (
    decompose,
    glyph_units,
    glyphs,
    learned_parts,
    learned_units,
    split_check,
    split_suggestion,
    split_text,
    wheel_units,
)
from .progress import decomposition_stats, progress, progress_html
from .display import (
    gloss_line,
    render_line,
    split_check_html,
    split_html,
    word_card_html,
)
from .compare import available_corpora, comparison_rows, label_tokens
from .gate import coverage, gate, gate_html
from .status import status

__all__ = [
    "COLUMNS", "CONFIDENCE", "CONFIDENCE_RU", "DEFERRED", "DEFERRED_PATH",
    "GATE", "LABELS_PATH", "SECTION_ORDER", "SECTION_TITLES", "VOCAB",
    "VOCAB_PATH", "list_vocabularies", "vocabulary_name",
    "records", "section_title", "section_table", "sections_with_text", "words", "type_meta",
    "pages_of", "top_words", "priority_words", "unassigned", "unsplit",
    "next_unassigned", "next_unsplit", "word_stats", "page_ids", "line_ids",
    "line_record",
    "vocabulary", "ensure_vocabulary", "save_entry", "remove_entry", "deferred", "deferred_words",
    "defer_entry", "undefer_entry",
    "learned_parts", "learned_units", "wheel_units", "split_suggestion",
    "glyphs", "glyph_units", "decompose", "split_check", "split_text",
    "decomposition_stats", "progress", "progress_html",
    "split_html", "split_check_html", "word_card_html", "gloss_line",
    "render_line",
    "available_corpora", "label_tokens", "comparison_rows",
    "coverage", "gate", "gate_html", "status",
]
