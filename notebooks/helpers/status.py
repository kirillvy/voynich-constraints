"""Строка состояния и имя активного словаря."""
from __future__ import annotations

import os

from scripts.lib.out import corpus

from notebooks.helpers.config import VOCAB_PATH, vocabulary_name
from notebooks.helpers.storage import vocabulary


def status(path=VOCAB_PATH):
    """Строка состояния: где мы, что открыто, сколько решений."""
    voc = vocabulary(path)
    man = corpus.manuscript()
    assigned = sum(1 for e in voc.values() if (e.get("meaning") or "").strip())
    in_docker = os.path.exists("/.dockerenv")
    mode = "docker" if in_docker else "локальный .venv"
    return (f"режим: {mode}; репозиторий: {__import__('scripts').REPO}\n"
            f"рукопись: {len(man)} токенов, {len(set(man))} типов; "
            f"словарь: {len(voc)} статей, из них со значением {assigned}\n"
            f"решения: {vocabulary_name(path)}")
