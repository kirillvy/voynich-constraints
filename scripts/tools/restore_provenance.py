"""Восстановить/поправить след генерации в `results/**/*.md`.

У файлов без `<!-- provenance -->` находит коммит, команду (json-запись,
блок «Как воспроизвести», скрипт из коммита создания) и дописывает футер.
`--refresh` пересчитывает HEAD у уже восстановленных футеров (полезно после
переименований/перемещений) и добавляет дату коммита старым футерам.

HEAD — последний коммит, менявший *содержимое* (`--diff-filter=M`), иначе
коммит создания. Чистые перемещения файла (`results: убрана нумерация папок`)
в HEAD не попадают.

    ./run -m scripts.tools.restore_provenance                # dry-run
    ./run -m scripts.tools.restore_provenance --apply
    ./run -m scripts.tools.restore_provenance --refresh --apply

Тело файла не меняется — это проверяется перед записью.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scripts import REPO
from scripts.lib.out import provenance

ROOT = Path(REPO)
RES = ROOT / "results"
SKIP = {"INDEX.md", "README.md", "review.md"}  # навигация, не записи


def git(*args):
    return subprocess.run(("git",) + args, cwd=ROOT, capture_output=True,
                          text=True, check=False)


def creation(path):
    """Коммит, где файл появился (с учётом переименований)."""
    rel = str(path.relative_to(ROOT))
    r = git("log", "--follow", "--diff-filter=A", "--format=%H", "--", rel)
    hs = [x for x in r.stdout.split() if re.fullmatch(r"[0-9a-f]{40}", x)]
    return hs[-1] if hs else provenance.head()


def footer_only(sha, path):
    """Коммит менял только provenance-футер (миграция), не тело."""
    rel = str(path.relative_to(ROOT))
    r = git("show", "--format=", "--unified=0", sha, "--", rel)
    changed = []
    for line in r.stdout.splitlines():
        if line.startswith(("+++", "---")) or line[:1] not in "+-":
            continue
        changed.append(line[1:].strip())
    if not changed:
        return False
    for line in changed:
        if not line:
            continue
        if line.startswith("<!-- provenance -->"):
            continue
        if line.startswith(("*Команда:*", "*HEAD:*", "*Дата:*",
                             "*Восстановлено:*")):
            continue
        return False
    return True


def content_head(path):
    """Последний коммит, менявший тело; чистые перемещения и футер пропускаем."""
    rel = str(path.relative_to(ROOT))
    r = git("log", "--follow", "--diff-filter=M", "--format=%H", "--", rel)
    for sha in [x for x in r.stdout.split()
                if re.fullmatch(r"[0-9a-f]{40}", x)]:
        if not footer_only(sha, path):
            return sha
    return creation(path)


def module_cmd(rel):
    """Команда запуска для файла скрипта."""
    p = ROOT / rel
    txt = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""
    if rel.startswith("scripts/") and re.search(
            r'if\s+__name__\s*==\s*["\']__main__["\']', txt):
        return "./run -m " + ".".join(Path(rel).with_suffix("").parts)
    return "./run " + rel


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


def footer(cmd, sha, restored):
    cmd = cmd or "не сохранилась"
    text = (provenance.MARK
            + f"\n*Команда:* `{cmd}` · *HEAD:* `{sha}` · *Дата:* `{provenance.commit_date(sha)}`")
    if restored:
        text += " · *Восстановлено:* по git"
    return text


def parse_footer(text):
    i = text.rfind(provenance.MARK)
    if i < 0:
        return None
    tail = text[i:]
    m = re.search(r"\*Команда:\* `(.*?)`", tail)
    h = re.search(r"\*HEAD:\* `([0-9a-f]{7,40})`", tail)
    if not h:
        return None
    return (m.group(1) if m else None, h.group(1),
            "*Восстановлено:*" in tail)


def migrate(path, apply=False, refresh=False):
    text = path.read_text(encoding="utf-8")
    if provenance.MARK in text:
        if not refresh:
            return ("уже есть", None, None, None)
        parsed = parse_footer(text)
        if not parsed:
            return ("футер не разобран", None, None, None)
        cmd, old, restored = parsed
        sha = content_head(path) if restored else old
        new = body(text) + "\n\n" + footer(cmd, sha, restored) + "\n"
        if new == text:
            return ("без изменений", cmd, sha, None)
        if apply:
            path.write_text(new, encoding="utf-8")
        return ("refresh", cmd, sha, old)

    sha = content_head(path)
    csha = creation(path)
    cmd, why = None, "none"
    for j in (path.with_suffix(".json"), RES / "data" / (path.stem + ".json")):
        if not j.exists():
            continue
        try:
            g = json.loads(j.read_text(encoding="utf-8")).get("generated_by")
        except (OSError, ValueError, json.JSONDecodeError):
            g = None
        if g and (ROOT / g).exists():
            cmd, why = module_cmd(g), "json"
            break
    if not cmd:
        cmd = repro_cmd(text)
        if cmd:
            why = "repro"
    if not cmd:
        cmd = hist_cmd(csha, path)
        if cmd:
            why = "history"
    new = body(text) + "\n\n" + footer(cmd, sha, True) + "\n"
    if body(new) != body(text):
        return ("тело изменилось", cmd, sha, None)
    if apply:
        path.write_text(new, encoding="utf-8")
    return (why, cmd, sha, None)


def main():
    apply = "--apply" in sys.argv
    refresh = "--refresh" in sys.argv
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
        why, cmd, sha, old = migrate(p, apply=apply, refresh=refresh)
        counts["всего"] += 1
        counts[why] += 1
        if why not in ("уже есть", "без изменений"):
            tail = " <- " + old[:8] if old else ""
            print("%-16s %s | %s | %s%s" % (why, p.relative_to(ROOT),
                                            cmd or "-", (sha or "")[:8], tail))
    print("\n", dict(counts))
    if not apply:
        print("dry-run: добавь --apply, чтобы записать")


if __name__ == "__main__":
    main()
