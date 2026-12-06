"""Хранение решений: словарь `vocabulary.tsv` и отложенные `deferred.tsv`.

Запись атомарная: сначала временный файл рядом, потом `os.replace`. Поэтому
падение ноутбука не оставляет половину TSV. Сортировка по типу — чтобы diff
показывал одну строку на решение.
"""
from __future__ import annotations

import csv
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from notebooks.helpers.config import (COLUMNS, CONFIDENCE, DEFERRED_PATH, VOCAB_PATH)


def vocabulary(path=VOCAB_PATH):
    """Словарь `тип → статья` из TSV. Пустой файл — пустой словарь."""
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            t = (row.get("type") or "").strip().lower()
            if not t:
                continue
            if t in out:
                raise ValueError(f"тип {t!r} встречается в {path} дважды")
            out[t] = {k: (row.get(k) or "") for k in COLUMNS}
            out[t]["type"] = t
    return out


def _write_vocabulary(voc, path=VOCAB_PATH):
    """Атомарная запись: сортировка по типу, чтобы diff был по одной строке."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".vocabulary-", suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t",
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for t in sorted(voc):
                row = dict(voc[t])
                row["type"] = t
                w.writerow(row)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def ensure_vocabulary(path=VOCAB_PATH):
    """Создать пустой словарь с заголовком, если файла ещё нет."""
    path = Path(path)
    if not path.exists():
        _write_vocabulary({}, path)
    return path


def save_entry(word, prefix="", core="", ending="", meaning="",
               confidence="unknown", source="", path=VOCAB_PATH):
    """Сохранить (или обновить) статью. Возвращает записанную строку."""
    from notebooks.helpers.records import pages_of  # локально: records импортирует storage

    word = (word or "").strip().lower()
    if not word or not all("a" <= c <= "z" for c in word):
        raise ValueError(f"слово должно быть из строчных латинских букв: {word!r}")
    if confidence not in CONFIDENCE:
        raise ValueError(f"уверенность должна быть из {CONFIDENCE}: {confidence!r}")
    if not (meaning or "").strip():
        confidence = "unknown"
    voc = vocabulary(path)
    voc[word] = {
        "type": word,
        "prefix": (prefix or "").strip().lower(),
        "core": (core or "").strip().lower(),
        "ending": (ending or "").strip().lower(),
        "meaning": (meaning or "").strip(),
        "confidence": confidence,
        "source": (source or "").strip(),
        "pages": ",".join(pages_of(word)),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    _write_vocabulary(voc, path)
    return voc[word]


def remove_entry(word, path=VOCAB_PATH):
    voc = vocabulary(path)
    if word in voc:
        del voc[word]
        _write_vocabulary(voc, path)
        return True
    return False


# --- отложенные слова -------------------------------------------------------
DEFERRED_COLUMNS = ("type", "note", "updated")


def deferred(path=DEFERRED_PATH):
    """`тип → запись` для отложенных слов. Нет файла — пусто."""
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            t = (row.get("type") or "").strip().lower()
            if t:
                out[t] = {k: (row.get(k) or "") for k in DEFERRED_COLUMNS}
    return out


def deferred_words(path=DEFERRED_PATH):
    return set(deferred(path))


def _write_deferred(items, path=DEFERRED_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".deferred-", suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=DEFERRED_COLUMNS, delimiter="\t",
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for t in sorted(items):
                w.writerow(items[t])
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def defer_entry(word, note="", path=DEFERRED_PATH):
    """Отложить слово: оно исчезнет из потока, но останется в файле."""
    word = (word or "").strip().lower()
    if not word or not all("a" <= c <= "z" for c in word):
        raise ValueError(f"слово должно быть из строчных латинских букв: {word!r}")
    items = deferred(path)
    items[word] = {"type": word, "note": (note or "").strip(),
                   "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    _write_deferred(items, path)
    return items[word]


def undefer_entry(word, path=DEFERRED_PATH):
    items = deferred(path)
    if word in items:
        del items[word]
        _write_deferred(items, path)
        return True
    return False
