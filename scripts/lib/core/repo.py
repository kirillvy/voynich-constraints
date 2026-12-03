"""Поиск файла по имени внутри scripts/ (замена блока _repo в каждом скрипте).

    spec = importlib.util.spec_from_file_location("D", find_file("device.py"))
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
REPO = os.path.dirname(ROOT)  # корень репозитория


def find_file(name):
    for base, _dirs, files in os.walk(ROOT):
        if name in files:
            return os.path.join(base, name)
    return name


SCRIPTS = ROOT  # корень scripts/ (совместимость с прежним _SCRIPTS)
