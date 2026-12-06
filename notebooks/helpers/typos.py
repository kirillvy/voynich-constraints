"""Опечатки в словаре: раскладка, не латиница, части не складываются.

Проверка не пытается угадать смысл: она показывает, что запись нельзя
использовать как разбор, и предлагает самое безопасное исправление —
перевод кириллических букв в те же клавиши латинской раскладки.
"""
from __future__ import annotations

import csv
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from notebooks.helpers.config import COLUMNS, VOCAB_PATH
from notebooks.helpers.storage import vocabulary

# ЙЦУКЕН → QWERTY по физическим клавишам. Этого достаточно для случая
# «chу»: на клавише E в русской раскладке стоит «у», имелось в виду «che».
_LAYOUT = str.maketrans({
    "й": "q", "ц": "w", "у": "e", "к": "r", "е": "t", "н": "y",
    "г": "u", "ш": "i", "щ": "o", "з": "p", "х": "[", "ъ": "]",
    "ф": "a", "ы": "s", "в": "d", "а": "f", "п": "g", "р": "h",
    "о": "j", "л": "k", "д": "l", "ж": ";", "э": "'",
    "я": "z", "ч": "x", "с": "c", "м": "v", "и": "b", "т": "n",
    "ь": "m", "б": ",", "ю": ".",
})


def layout_fix(text):
    """Перевести кириллицу в латинские клавиши; остальное не трогать."""
    return (text or "").translate(_LAYOUT)


def entry_issues(word, entry):
    """Список проблем статьи и безопасное исправление, если оно есть."""
    parts = [(entry.get(k) or "").strip().lower()
             for k in ("prefix", "core", "ending")]
    issues = []
    fixed = []
    for name, part in zip(("prefix", "core", "ending"), parts):
        if part and not re.fullmatch(r"[a-z]+", part):
            issues.append(f"{name} «{part}»: не латинские строчные буквы")
            fixed.append(layout_fix(part))
        else:
            fixed.append(part)
    if any(parts) and "".join(parts) != word:
        issues.append("части не складываются в слово")
    if not any(parts):
        issues.append("разбор пуст")
    if word and not re.fullmatch(r"[a-z]+", word):
        issues.append(f"тип «{word}»: не латинские строчные буквы")
    suggestion = None
    if fixed != parts and all(re.fullmatch(r"[a-z]*", p) for p in fixed):
        if "".join(fixed) == word:
            suggestion = dict(zip(("prefix", "core", "ending"), fixed))
    return {"word": word, "issues": issues, "parts": parts,
            "suggestion": suggestion}


def vocabulary_issues(path=VOCAB_PATH):
    """Все статьи, которые нельзя использовать как разбор."""
    from notebooks.helpers.records import type_meta  # локально: records импортирует storage
    known = set(type_meta(None))
    out = []
    for word, entry in vocabulary(path).items():
        info = entry_issues(word, entry)
        if word not in known:
            info["issues"].append("слова нет в корпусе")
        if info["issues"]:
            out.append(info)
    return out


def repair_entry(word, path=VOCAB_PATH):
    """Исправить одну статью раскладкой, сохранив порядок строк."""
    voc = vocabulary(path)
    if word not in voc:
        return None
    info = entry_issues(word, voc[word])
    if not info["suggestion"]:
        return None
    row = dict(voc[word])
    row.update(info["suggestion"])
    row["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    voc[word] = row
    _write_in_order(voc, path)
    return row


def repair_all(path=VOCAB_PATH):
    """Исправить все статьи, для которых есть безопасное исправление."""
    voc = vocabulary(path)
    changed = 0
    for word, entry in voc.items():
        info = entry_issues(word, entry)
        if info["suggestion"]:
            entry.update(info["suggestion"])
            entry["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            changed += 1
    if changed:
        _write_in_order(voc, path)
    return changed


def _write_in_order(voc, path=VOCAB_PATH):
    """Запись без сортировки: правка одной строки не переставляет словарь."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".vocabulary-", suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t",
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for word, entry in voc.items():
                row = dict(entry)
                row["type"] = word
                w.writerow(row)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
