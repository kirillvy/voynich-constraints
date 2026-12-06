"""Отдельный инвентарь: слово с k/t-связкой → чтение без буфера.

Не трогает канон и основной словарь. `k`/`t` считаются нулевыми вставками
только в позиции буфера: после `o` и перед гласным/`ch`/`sh`.
"""
from __future__ import annotations

from collections import Counter

from notebooks.core.compare import label_tokens
from notebooks.core.records import type_meta, words
from notebooks.dictionary.ambiguity import decisions
from notebooks.dictionary.syllables import decompose, glyph_units, learned_units
from scripts.lib.text import inventory

VOWELS = frozenset(inventory.VOWELS)
ONSETS = VOWELS | {"ch", "sh"}


def _onset(rest: list[str]) -> bool:
    if not rest:
        return False
    text = "".join(rest)
    return text[0] in VOWELS or text.startswith(("ch", "sh"))


def convert(word: str) -> dict:
    """Вернуть чтение без k/t-буфера и сами удалённые символы.

    `segments` — слоги чтения; если для слова есть решение в
    `decompositions.tsv`, оно имеет приоритет (там могут стоять `(k)`/`(t)`).
    """
    word = (word or "").strip().lower()
    chosen = decisions().get(word, {}).get("decomposition", "")
    if chosen and ("(k)" in chosen or "(t)" in chosen):
        seg = [s for s in chosen.split("·") if s]
        kept = []
        removed = []
        for part in seg:
            for marker in ("(k)", "(t)"):
                if marker in part:
                    removed.append(marker.strip("()"))
            clean = part.replace("(k)", "").replace("(t)", "")
            if clean:
                kept.append(clean)
        return {"word": word, "reading": "".join(kept), "segments": kept,
                "removed": removed, "source": "decision"}

    glyphs = glyph_units(word)
    kept = []
    removed = []
    for i, glyph in enumerate(glyphs):
        before = kept[-1] if kept else ""
        if (glyph in {"k", "t"} and before.endswith("o")
                and _onset(glyphs[i + 1:])):
            removed.append(glyph)
            continue
        kept.append(glyph)
    reading = "".join(kept)
    units = learned_units()
    seg = decompose(reading, units) or list(kept)
    return {"word": word, "reading": reading, "segments": list(seg),
            "removed": removed, "source": "rule"}


def rows(line_type: str = "paragraph", include_labels: bool = True) -> list[dict]:
    """Все слова/подписи, где правило снимает хотя бы один k/t."""
    counts = words(line_type=line_type)
    meta = type_meta(line_type=line_type)
    seen = set()
    out = []
    for word, freq in counts.items():
        item = convert(word)
        if not item["removed"]:
            continue
        m = meta.get(word, {})
        out.append({**item, "frequency": freq,
                    "sections": len(m.get("sections", ())),
                    "pages": sorted(m.get("pages", ())), "kind": "word"})
        seen.add(word)
    if include_labels:
        labels = Counter(label_tokens())
        for word, freq in labels.items():
            if word in seen:
                continue
            item = convert(word)
            if not item["removed"]:
                continue
            out.append({**item, "frequency": freq, "sections": 0,
                        "pages": [], "kind": "label"})
    out.sort(key=lambda r: (-r["frequency"], r["word"]))
    return out


def unit_inventory(line_type: str = "paragraph", include_labels: bool = True) -> list[dict]:
    """Слоги чтения: сколько токенов/типов их используют и какие k/t сняты."""
    rows_ = rows(line_type, include_labels)
    tokens = Counter()
    types = Counter()
    removed_by_unit = {}
    for row in rows_:
        for unit in row["segments"]:
            tokens[unit] += row["frequency"]
            types[unit] += 1
            removed_by_unit.setdefault(unit, Counter()).update(row["removed"])
    return [{"unit": unit, "frequency": tokens[unit], "types": types[unit],
             "removed": dict(removed_by_unit.get(unit, {}))} for unit in
            sorted(tokens, key=lambda u: (-tokens[u], u))]


def stats(line_type: str = "paragraph", include_labels: bool = True) -> dict:
    rows_ = rows(line_type, include_labels)
    removed = Counter(s for row in rows_ for s in row["removed"])
    return {"words": len(rows_),
            "tokens": sum(row["frequency"] for row in rows_),
            "removed": dict(removed),
            "units": len({u for row in rows_ for u in row["segments"]})}
