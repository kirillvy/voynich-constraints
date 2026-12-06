"""Решения по подписям банок: `data/words/jar_interpretations.tsv`."""
from __future__ import annotations

import csv
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from notebooks.core import config

INTERPRETATIONS = "jar_interpretations.tsv"


INTERPRETATIONS_PATH = config.VOCAB_PATH.parent / INTERPRETATIONS


COLUMNS = ("label", "base", "operation", "reading", "confidence", "note", "source", "updated")


CONFIDENCE = ("unknown", "guess", "confirmed")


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
            writer = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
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
