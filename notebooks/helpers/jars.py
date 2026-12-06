"""Сопоставление подписей банок с известными словами корпуса.

Подпись банки — это строка EVA (например, `oldar`). Мы не знаем, какое слово
за ней стоит, но можем перечислить кандидатов, которые отличаются от неё
одной допустимой операцией (ADR-0011): замена/вставка/удаление одной буквы,
снятие/добавление известного слога-префикса или суффикса.

Модуль ничего не решает за человека. Он показывает 2–3 кандидата, их частоту
в тексте, все несравнимые разборы и соседние формы — чтобы можно было
сравнить интерпретацию мутации с тем, что реально есть в корпусе.
"""
from __future__ import annotations

import csv
import tempfile
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from notebooks.helpers import config, syllables
from notebooks.helpers.ambiguity import coarsest_decompositions
from notebooks.helpers.records import type_meta, words

LABELS_PATH = config.LABELS_PATH
INTERPRETATIONS = "jar_interpretations.tsv"
INTERPRETATIONS_PATH = config.VOCAB_PATH.parent / INTERPRETATIONS
COLUMNS = ("label", "base", "operation", "reading", "confidence", "note", "source", "updated")
CONFIDENCE = ("unknown", "guess", "confirmed")
ALPHABET = "abcdefghijklmnopqrstuvwxyz"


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


def _one_edit(word: str) -> dict[str, str]:
    """Все слова на расстоянии одной правки; значение — описание операции."""
    out: dict[str, str] = {}
    for i, ch in enumerate(word):
        out.setdefault(word[:i] + word[i + 1:], f"−{ch}")
    for i, ch in enumerate(word):
        for c in ALPHABET:
            if c != ch:
                out.setdefault(word[:i] + c + word[i + 1:], f"{ch}→{c}")
    for i in range(len(word) + 1):
        for c in ALPHABET:
            out.setdefault(word[:i] + c + word[i:], f"+{c}")
    return out


def _candidates(label: str, pool: set[str] | None = None) -> dict[str, str]:
    """Кандидаты для подписи: одна правка или снятие/добавление слога.

    `pool` — допустимые основы (по умолчанию все типы корпуса). Операция
    выбирается простейшая: точное совпадение, слог, одна буква.
    """
    if pool is None:
        pool = set(words())
    out: dict[str, str] = {}
    if label in pool:
        out[label] = "="
    # снятие/добавление известного слога
    for unit in syllables.learned_units():
        if label.startswith(unit) and len(label) > len(unit):
            base = label[len(unit):]
            if base in pool:
                out.setdefault(base, f"−префикс {unit}")
        if label.endswith(unit) and len(label) > len(unit):
            base = label[:-len(unit)]
            if base in pool:
                out.setdefault(base, f"−суффикс {unit}")
        if unit + label in pool:
            out.setdefault(unit + label, f"+префикс {unit}")
        if label + unit in pool:
            out.setdefault(label + unit, f"+суффикс {unit}")
    # одна буква
    for base, op in _one_edit(label).items():
        if base in pool:
            out.setdefault(base, op)
    return out


def _op_rank(op: str) -> int:
    if op == "=":
        return 0
    if op.startswith(("−префикс", "−суффикс", "+префикс", "+суффикс")):
        return 1
    return 2


def _entry_sections(base: str) -> tuple[int, int]:
    """Сколько разделов и страниц у основы."""
    meta = type_meta().get(base)
    if not meta:
        return 0, 0
    return len(meta.get("sections", ())), len(meta.get("pages", ()))


@lru_cache(maxsize=4096)
def _readings(base: str) -> tuple[tuple[str, ...], ...]:
    units = syllables.learned_units()
    ds = coarsest_decompositions(base, units, limit=12)
    if not ds:
        one = syllables.decompose(base, units)
        ds = [tuple(one)] if one else []
    return tuple(tuple(d) for d in ds[:3])


def readings(base: str) -> list[list[str]]:
    """До трёх несравнимых разборов основы."""
    return [list(x) for x in _readings(base)]


def match_label(label: str, limit: int = 3, pool: set[str] | None = None) -> list[dict]:
    """Кандидаты для одной подписи, отсортированные по простоте и частоте."""
    counts = words()
    cand = _candidates(label, pool)
    rows: list[dict] = []
    for base, op in cand.items():
        if len(base) < 2:
            continue
        freq = counts.get(base, 0)
        sections, pages = _entry_sections(base)
        rs = readings(base)
        rows.append({
            "label": label,
            "base": base,
            "operation": op,
            "rank": _op_rank(op),
            "frequency": freq,
            "sections": sections,
            "pages": pages,
            "readings": rs,
            "label_frequency": counts.get(label, 0),
        })
    rows.sort(key=lambda r: (r["rank"], -r["frequency"], len(r["readings"]), r["base"]))
    return rows[:limit]


def candidates(label: str, pool: set[str] | None = None) -> list[dict]:
    """Все кандидаты без обрезки (для отладки/таблицы)."""
    return match_label(label, limit=10**9, pool=pool)


def neighbors(base: str, limit: int = 8, pool: set[str] | None = None) -> list[dict]:
    """Формы корпуса, отличающиеся от основы одной допустимой операцией."""
    counts = words()
    if pool is None:
        pool = set(counts)
    out: list[dict] = []
    for word, op in _candidates(base, pool).items():
        if word == base:
            continue
        out.append({"word": word, "operation": op, "frequency": counts.get(word, 0)})
    out.sort(key=lambda r: (-r["frequency"], r["word"]))
    return out[:limit]


def compound_splits(label: str, limit: int = 3, pool: set[str] | None = None) -> list[dict]:
    """Разбить подпись на два известных слова корпуса.

    Это не мутация ADR-0011, а отдельная гипотеза «составная подпись». Она
    показывается рядом с кандидатами, но не подменяет одну операцию.
    """
    counts = words()
    if pool is None:
        pool = set(counts)
    out: list[dict] = []
    for i in range(2, len(label) - 1):
        left, right = label[:i], label[i:]
        if left not in pool or right not in pool:
            continue
        if len(left) < 2 or len(right) < 2:
            continue
        out.append({
            "label": label,
            "left": left,
            "right": right,
            "left_frequency": counts.get(left, 0),
            "right_frequency": counts.get(right, 0),
            "left_readings": readings(left),
            "right_readings": readings(right),
        })
    out.sort(key=lambda r: (-min(r["left_frequency"], r["right_frequency"]),
                            -r["left_frequency"] - r["right_frequency"], r["left"]))
    return out[:limit]


def compound_candidates(label: str, limit: int = 3) -> list[dict]:
    """Составные чтения в форме кандидатов, чтобы их можно было сохранить.

    `base` здесь — не слово корпуса, а запись `left+right`; `kind=compound`
    отделяет её от одной мутации ADR-0011.
    """
    counts = words()
    out: list[dict] = []
    for c in compound_splits(label, limit=limit):
        left_read = c["left_readings"][0] if c["left_readings"] else []
        right_read = c["right_readings"][0] if c["right_readings"] else []
        reading = "%s | %s" % (
            "·".join(left_read) or "—",
            "·".join(right_read) or "—",
        )
        out.append({
            "label": label,
            "base": f"{c['left']}+{c['right']}",
            "operation": "составное",
            "kind": "compound",
            "rank": 3,
            "frequency": min(c["left_frequency"], c["right_frequency"]),
            "sections": 0,
            "pages": 0,
            "readings": [[reading]],
            "label_frequency": counts.get(label, 0),
            "parts": (c["left"], c["right"]),
        })
    return out


def jar_stats() -> dict:
    labels = jar_labels()
    matched = 0
    total_candidates = 0
    for row in labels:
        n = len(match_label(row["label"], limit=10**9))
        if n:
            matched += 1
        total_candidates += n
    return {
        "labels": len(labels),
        "matched": matched,
        "unmatched": len(labels) - matched,
        "candidates": total_candidates,
    }


def interpretations(path: Path = INTERPRETATIONS_PATH) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return {
            row["label"]: row
            for row in csv.DictReader(fh, delimiter="\t")
            if row.get("label")
        }


def _write_interpretations(rows: list[dict], path: Path = INTERPRETATIONS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    try:
        with open(fd, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t")
            writer.writeheader()
            writer.writerows(rows)
        Path(tmp).replace(path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def save_interpretation(
    label: str,
    base: str,
    operation: str = "",
    reading: str = "",
    confidence: str = "unknown",
    note: str = "",
    source: str = "",
    path: Path = INTERPRETATIONS_PATH,
) -> dict:
    if confidence not in CONFIDENCE:
        raise ValueError(f"confidence: {confidence!r}, ожидается {CONFIDENCE}")
    rows = list(interpretations(path).values())
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    row = {
        "label": label,
        "base": base,
        "operation": operation,
        "reading": reading,
        "confidence": confidence,
        "note": note,
        "source": source,
        "updated": stamp,
    }
    for i, old in enumerate(rows):
        if old["label"] == label:
            rows[i] = row
            break
    else:
        rows.append(row)
    _write_interpretations(rows, path)
    return row


def remove_interpretation(label: str, path: Path = INTERPRETATIONS_PATH) -> None:
    rows = [r for r in interpretations(path).values() if r["label"] != label]
    _write_interpretations(rows, path)


def ensure_interpretations(path: Path = INTERPRETATIONS_PATH) -> None:
    if not path.exists():
        _write_interpretations([], path)
