"""Среда словаря: один публичный вход для ноутбука.

`from notebooks import helpers as V` — все функции ниже. Модули внутри:
config (константы), storage (TSV), records (рукопись), syllables (слоги),
progress (прогресс), display (HTML), styles (CSS), compare, gate, status.
"""
from __future__ import annotations

from notebooks.helpers.config import (
    COLUMNS,
    CONFIDENCE,
    CONFIDENCE_RU,
    DECISION_COLUMNS,
    DECOMPOSITIONS,
    DECOMPOSITIONS_PATH,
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
from notebooks.helpers.records import (
    containing,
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
from notebooks.helpers.storage import (
    defer_entry,
    deferred,
    ensure_vocabulary,
    deferred_words,
    remove_entry,
    save_entry,
    undefer_entry,
    vocabulary,
)
from notebooks.helpers.syllables import (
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
from notebooks.helpers.progress import (
    decomposition_stats,
    next_unresolved,
    progress,
    progress_html,
    unresolved,
)
from notebooks.helpers.display import (
    gloss_line,
    render_line,
    split_check_html,
    split_html,
    word_card_html,
)
from notebooks.helpers.compare import available_corpora, comparison_rows, label_tokens
from notebooks.helpers.gate import coverage, gate, gate_html
from notebooks.helpers.status import status
from notebooks.helpers.ambiguity import (
    all_decompositions,
    ambiguity_rows,
    ambiguity_stats,
    coarsest_decompositions,
    decisions,
    remove_decision,
    save_decision,
)
from notebooks.helpers.typos import (
    entry_issues,
    layout_fix,
    repair_all,
    repair_entry,
    vocabulary_issues,
)

__all__ = [
    "COLUMNS", "CONFIDENCE", "CONFIDENCE_RU", "DEFERRED", "DEFERRED_PATH",
    "GATE", "LABELS_PATH", "SECTION_ORDER", "SECTION_TITLES", "VOCAB",
    "VOCAB_PATH", "list_vocabularies", "vocabulary_name",
    "DECOMPOSITIONS", "DECOMPOSITIONS_PATH", "DECISION_COLUMNS",
    "records", "section_title", "section_table", "sections_with_text", "words", "type_meta",
    "containing",
    "pages_of", "top_words", "priority_words", "unassigned", "unsplit",
    "next_unassigned", "next_unsplit", "word_stats", "page_ids", "line_ids",
    "line_record",
    "vocabulary", "ensure_vocabulary", "save_entry", "remove_entry", "deferred", "deferred_words",
    "defer_entry", "undefer_entry",
    "learned_parts", "learned_units", "wheel_units", "split_suggestion",
    "glyphs", "glyph_units", "decompose", "split_check", "split_text",
    "decomposition_stats", "progress", "progress_html",
    "unresolved", "next_unresolved",
    "split_html", "split_check_html", "word_card_html", "gloss_line",
    "render_line",
    "available_corpora", "label_tokens", "comparison_rows",
    "coverage", "gate", "gate_html", "status",
    "all_decompositions", "coarsest_decompositions", "ambiguity_rows",
    "ambiguity_stats", "decisions", "save_decision", "remove_decision",
    "layout_fix", "entry_issues", "vocabulary_issues", "repair_entry", "repair_all",
]
