"""Собрать бандл для voynich-playground.

Копирует в `web/voynich-playground/bundle/` ровно те модули, которые нужны
площадке (ядро + генератор на слогах), данные `data/words/` и адаптер, затем
упаковывает всё в `bundle.zip` для загрузки в Pyodide.

Метрики и генерация не переписываются: в браузере исполняется этот же Python.

    ./run -m scripts.tools.playground_bundle
    ./run -m scripts.tools.playground_bundle --check   # только проверить
"""
from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

from scripts import REPO

ROOT = Path(REPO)
OUT = ROOT / "web" / "voynich-playground"
BUNDLE = OUT / "bundle"
ZIP = OUT / "bundle.zip"

PARTS = (
    "scripts/lib",
    "scripts/mechanisms/generators/syllables",
    "data/words",
    "data/device",
    "scripts/mechanisms/wheels",
)


def _copy_tree(src: Path, dst: Path, *, pattern="*.py") -> None:
    for p in sorted(src.rglob(pattern)):
        rel = p.relative_to(ROOT)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)


def build(dest: Path | None = None) -> None:
    bundle = dest or BUNDLE
    if bundle.exists():
        shutil.rmtree(bundle)
    bundle.mkdir(parents=True)
    for rel in PARTS:
        src = ROOT / rel
        if not src.exists():
            raise SystemExit(f"нет {rel}")
        _copy_tree(src, bundle)
        for init in (src / "__init__.py",):
            if init.exists():
                target = bundle / rel / "__init__.py"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(init, target)
    # данные — таблицы, а не только *.py
    for sub in ("words", "device"):
        for p in sorted((ROOT / "data" / sub).glob("*.tsv")):
            target = bundle / "data" / sub / p.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
    # пакеты-обёртки
    for rel in ("scripts/__init__.py", "scripts/lib/__init__.py",
                "scripts/lib/core/__init__.py", "scripts/lib/text/__init__.py",
                "scripts/mechanisms/__init__.py",
                "scripts/mechanisms/generators/__init__.py"):
        src = ROOT / rel
        target = bundle / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy2(src, target)
    # рукопись: только токены, без разметки строк — частотам этого хватает
    import json
    eva = ROOT / "data" / "third_party" / "eva_lines.jsonl"
    if eva.exists():
        parts = []
        with eva.open(encoding="utf-8") as f:
            for line in f:
                parts.append(json.loads(line).get("text_clean", ""))
        rec = {"page_id": "p", "line_id": "p:1", "line_type": "paragraph",
               "text_clean": " ".join(parts)}
        target = bundle / "data" / "third_party" / "eva_lines.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copy2(OUT / "adapter" / "playground.py", bundle / "playground.py")
    shutil.copy2(ROOT / "scripts" / "mechanisms" / "generators" / "encoder.py",
                 bundle / "scripts" / "mechanisms" / "generators" / "encoder.py")
    shutil.copy2(ROOT / "scripts" / "mechanisms" / "generators" / "compact.py",
                 bundle / "scripts" / "mechanisms" / "generators" / "compact.py")
    shutil.copy2(ROOT / "scripts" / "mechanisms" / "generators" / "twowords.py",
                 bundle / "scripts" / "mechanisms" / "generators" / "twowords.py")
    if dest is not None:
        return
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(BUNDLE.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, p.relative_to(BUNDLE))
    size = ZIP.stat().st_size
    print(f"бандл: {BUNDLE.relative_to(REPO)}  архив: {ZIP.relative_to(REPO)} ({size/1024:.0f} КБ)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="только проверить сборку")
    a = ap.parse_args(argv)
    if a.check:
        build()
        print("проверка: бандл собран и упакован")
        return 0
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
