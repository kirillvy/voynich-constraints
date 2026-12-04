#!/usr/bin/env python3
"""Восстановить след генерации в старых `results/**/*.md`.

Одноразовая миграция: у файлов без `<!-- provenance -->` находит коммит
создания (`git log --follow --diff-filter=A`), команду (json-запись, блок
«Как воспроизвести», текущий писатель или скрипт из того же коммита) и
дописывает футер. Тело файла не меняется — это проверяется перед записью.

    ./run -m scripts.tools.restore_provenance            # dry-run
    ./run -m scripts.tools.restore_provenance --apply    # записать

Футер помечен `*Восстановлено:* по git`: HEAD — коммит создания файла,
команда — ближайшая известная, а не обязательно точный запуск. При
следующей генерации `provenance.stamp` заменит футер обычным.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scripts import REPO
from scripts.lib.out import provenance, results

ROOT = Path(REPO)
RES = ROOT / "results"
SKIP = {"INDEX.md", "README.md", "review.md"}  # навигация, не записи


def git(*args):
    return subprocess.run(("git",) + args, cwd=ROOT, capture_output=True,
                          text=True)


def creation(path):
    """Коммит, где файл появился (для поиска исторического скрипта)."""
    rel = str(path.relative_to(ROOT))
    r = git("log", "--follow", "--diff-filter=A", "--format=%H", "--", rel)
    hs = [x for x in r.stdout.split() if re.fullmatch(r"[0-9a-f]{40}", x)]
    if hs:
        return hs[-1]
    return last_head(path)


def last_head(path):
    """Коммит, который последним менял файл (версия записи)."""
    rel = str(path.relative_to(ROOT))
    r = git("log", "-1", "--follow", "--format=%H", "--", rel)
    hs = [x for x in r.stdout.split() if re.fullmatch(r"[0-9a-f]{40}", x)]
    return hs[0] if hs else provenance.head()


def commit_md(path, sha):
    """Файл в том виде, в каком он был в коммите."""
    rel = str(path.relative_to(ROOT))
    return git("show", "%s:%s" % (sha, rel)).stdout


def module_cmd(rel):
    """Команда запуска для файла скрипта."""
    p = ROOT / rel
    txt = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""
    if rel.startswith("scripts/") and re.search(
            r'if\s+__name__\s*==\s*["\']__main__["\']', txt):
        return "./run -m " + ".".join(Path(rel).with_suffix("").parts)
    return "python3 " + rel


def hist_cmd(sha, path):
    """Скрипт, добавленный/изменённый тем же коммитом."""
    r = git("show", "--name-status", "--format=", sha)
    added, changed = [], []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, rel = parts[0], parts[-1]
        if not rel.endswith(".py") or rel.startswith("tests/"):
            continue
        (added if status.startswith("A") else changed).append(rel)
    pool = added or changed
    if not pool:
        return None
    stem = path.stem.lower()
    exact = [x for x in pool if stem in Path(x).stem.lower()]
    if len(exact) == 1:
        return module_cmd(exact[0])
    if len(pool) == 1:
        return module_cmd(pool[0])
    return None


def repro_cmd(text):
    i = text.find("Как воспроизвести")
    if i < 0:
        return None
    j = text.find("```bash", i)
    if j < 0:
        return None
    k = text.find("```", j + 7)
    for line in text[j + 7:k].splitlines():
        line = line.split("  #")[0].strip()
        if line.startswith("./run "):
            return line
    return None


def body(text):
    lines = text.rstrip("\n").split("\n")
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip() == provenance.MARK:
            return "\n".join(lines[:i]).rstrip("\n")
    return text.rstrip("\n")


def footer(cmd, sha):
    cmd = cmd or "не сохранилась"
    return (provenance.MARK
            + "\n*Команда:* `%s` · *HEAD:* `%s` · *Восстановлено:* по git"
            % (cmd, sha))


def migrate(path, apply=False):
    text = path.read_text(encoding="utf-8")
    if provenance.MARK in text:
        return ("уже есть", None, None)
    sha = last_head(path)
    csha = creation(path)
    cmd, why = None, "none"
    for j in (path.with_suffix(".json"), RES / "data" / (path.stem + ".json")):
        if not j.exists():
            continue
        try:
            g = json.loads(j.read_text(encoding="utf-8")).get("generated_by")
        except Exception:
            g = None
        if g and (ROOT / g).exists():
            cmd, why = module_cmd(g), "json"
            break
    if not cmd:
        cmd = repro_cmd(text)
        if cmd:
            why = "repro"
    if not cmd:
        # скрипт, который в этом же коммите создал файл
        cmd = hist_cmd(csha, path)
        if cmd:
            why = "history"
    new = body(text) + "\n\n" + footer(cmd, sha) + "\n"
    if body(new) != body(text):
        return ("тело изменилось", cmd, sha)
    if apply:
        path.write_text(new, encoding="utf-8")
    return (why, cmd, sha)


def main():
    apply = "--apply" in sys.argv
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    files = [p for p in sorted(RES.rglob("*.md")) if p.name not in SKIP]
    if only:
        files = [p for p in files if only in str(p)]
    counts = Counter()
    for p in files:
        if limit is not None and counts["всего"] >= limit:
            break
        why, cmd, sha = migrate(p, apply=apply)
        counts["всего"] += 1
        counts[why] += 1
        if not apply or why not in ("уже есть",):
            print("%-12s %s | %s | %s" % (why, p.relative_to(ROOT),
                                          cmd or "-", (sha or "")[:8]))
    print("\n", dict(counts))
    if not apply:
        print("dry-run: добавь --apply, чтобы записать")


if __name__ == "__main__":
    main()
