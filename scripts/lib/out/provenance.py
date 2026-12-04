#!/usr/bin/env python3
"""След генерации: чем и на каком коммите сделан `.md`.

Зачем: запись должна объяснять себя сама. По файлу видно команду (`./run -m ...`)
и HEAD, на котором она выполнялась, — иначе через месяц не отличить свежий прогон
от старого, а числа «плавают» без причины.

След содержит дату коммита (committer date, ISO 8601) — она относится к HEAD,
а не к моменту запуска, поэтому не меняется, пока не меняется коммит.

    from scripts.lib.out import provenance
    text = provenance.stamp(text, cmd=None, sha=None)  # None — взять текущие
"""
import os
import shlex
import subprocess
import sys
from functools import lru_cache

from scripts import REPO

MARK = "<!-- provenance -->"


@lru_cache(maxsize=1)
def command():
    """Команда, которой запущен процесс: `./run -m <модуль> <аргументы>`."""
    spec = getattr(sys.modules.get("__main__"), "__spec__", None)
    mod = getattr(spec, "name", None) if spec else None
    args = list(sys.argv[1:])
    if mod and mod != "__main__":
        parts = ["./run", "-m", mod] + args
    else:
        argv0 = sys.argv[0]
        if os.path.isabs(argv0):
            try:
                argv0 = os.path.relpath(argv0, REPO)
            except ValueError:
                pass
        parts = ["./run", argv0] + args
    return " ".join(shlex.quote(p) for p in parts)


@lru_cache(maxsize=1)
def head():
    """Полный HEAD коммита; `?`, если git недоступен."""
    try:
        out = subprocess.run(
            ["git", "-C", REPO, "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip() or "?"
    except (OSError, subprocess.CalledProcessError):
        return "?"


@lru_cache(maxsize=1)
def script_sha():
    """Коммит, который последним менял тело запущенного скрипта.

    Тогда след не сдвигается от каждого нового коммита: меняется только когда
    меняется сам скрипт. Если путь неизвестен — HEAD.
    """
    spec = getattr(sys.modules.get("__main__"), "__spec__", None)
    origin = getattr(spec, "origin", None) if spec else None
    if not origin:
        return head()
    try:
        rel = os.path.relpath(origin, REPO)
    except ValueError:
        rel = origin
    try:
        out = subprocess.run(
            ["git", "-C", REPO, "log", "-1", "--format=%H", "--", rel],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip() or head()
    except (OSError, subprocess.CalledProcessError):
        return head()


@lru_cache(maxsize=64)
def commit_date(sha=None):
    """Дата коммита (committer date, ISO 8601); `?`, если git недоступен."""
    sha = sha or head()
    if not sha or sha == "?":
        return "?"
    try:
        out = subprocess.run(
            ["git", "-C", REPO, "show", "-s", "--format=%cI", sha],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip() or "?"
    except (OSError, subprocess.CalledProcessError):
        return "?"


def footer(cmd=None, sha=None):
    sha = sha or script_sha()
    return (MARK + "\n*Команда:* `{}` · *HEAD:* `{}` · *Дата:* `{}`".format(
        cmd or command(), sha, commit_date(sha)))


def stamp(text, cmd=None, sha=None):
    """Дописать след в конец `.md`, заменив прежний (не дублировать)."""
    lines = text.rstrip("\n").split("\n")
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip() == MARK:
            lines = lines[:i]
            break
    text = "\n".join(lines).rstrip("\n")
    return text + "\n\n" + footer(cmd, sha) + "\n"
