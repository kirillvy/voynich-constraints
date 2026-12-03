"""Поиск файла по имени внутри scripts/ (замена блока _repo в каждом скрипте).

Разрешение детерминированное: индекс строится один раз, имена файлов уникальны.
Если в scripts/ окажутся два файла с одним именем — это ошибка, а не «какой
первый нашёлся».

    spec = importlib.util.spec_from_file_location("D", find_file("device.py"))
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
REPO = os.path.dirname(ROOT)  # корень репозитория

_INDEX = None


def _index():
    """Имя файла → единственный путь. __init__.py не индексируется."""
    global _INDEX
    if _INDEX is None:
        idx = {}
        for base, dirs, files in os.walk(ROOT):
            dirs.sort()
            for f in sorted(files):
                if not f.endswith(".py") or f == "__init__.py":
                    continue
                idx.setdefault(f, []).append(os.path.join(base, f))
        _INDEX = idx
    return _INDEX


def find_file(name):
    hits = _index().get(name)
    if not hits:
        return name
    if len(hits) > 1:
        raise ImportError(
            "несколько файлов с именем %r в scripts/: %s — переименуйте один"
            % (name, ", ".join(hits)))
    return hits[0]


SCRIPTS = ROOT  # корень scripts/ (совместимость с прежним _SCRIPTS)
