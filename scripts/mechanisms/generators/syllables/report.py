"""Текстовый образец, паспорт выборки и восемь чисел."""
from __future__ import annotations

import collections

from scripts.lib.core import metrics as M
from scripts.lib.core.target import to_glyphs


def sample_text(words, lines=8, per_line=10):
    """Первые `lines * per_line` слов, по `per_line` в строке."""
    chunk = words[: lines * per_line]
    return "\n".join(" ".join(w.text for w in chunk[i:i + per_line])
                     for i in range(0, len(chunk), per_line))


def stats(words):
    """Паспорт выборки: объём, словарь, длина, слоги, буфер, топ слогов."""
    texts = [w.text for w in words]
    readings = [u for w in words for u in w.reading]
    return {
        "words": len(words),
        "types": len(set(texts)),
        "length": sum(map(len, texts)) / len(texts),
        "syllables": sum(len(w.reading) for w in words) / len(words),
        "buffered": sum(1 for w in words if any("(" in p for p in w.parts)) / len(words),
        "top": collections.Counter(readings).most_common(10),
    }


def profile(words):
    """Восемь чисел по текстам выборки в единицах EVA."""
    return M.metrics([w.text for w in words])


def glyph_profile(words):
    """Восемь чисел на глифах: в этих единицах задан CORE_BAND (приёмка)."""
    return M.metrics([to_glyphs(w.text) for w in words])


def glyph_profile_texts(texts):
    """То же для готовых строк текста (например, плоского списка слов)."""
    return M.metrics([to_glyphs(t) for t in texts])
