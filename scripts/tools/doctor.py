"""Проверка окружения: каким питоном работаем, что установлено, что на месте.

    ./run -m scripts.tools.doctor
"""
import os
import importlib
import sys

from scripts import REPO

MIN = (3, 11)

def main():
    print(f"python      {sys.version.split()[0]}")
    print(f"исполняемый {sys.executable}")
    print(f"префикс     {sys.prefix}")
    problems = []
    if sys.version_info < MIN:
        problems.append("нужен python >= %d.%d" % MIN)
    if sys.prefix == sys.base_prefix:
        problems.append("не в виртуальном окружении: запускайте через ./run")
    for m in ("numpy", "pandas", "pyarrow"):
        try:
            mod = __import__(m)
            print("%-11s %s" % (m, getattr(mod, "__version__", "?")))
        except Exception as e:
            problems.append(f"{m} не установлен ({e})")
    try:
        import mlx.core
        print("mlx         {}".format(getattr(importlib.import_module("mlx.core"), "__version__", "есть")))
    except Exception:
        print("mlx         нет (необязательно: нейросетевые зонды)")
    d = os.path.join(REPO, "data", "third_party", "eva_lines.jsonl")
    print("рукопись    %s" % ("есть" if os.path.exists(d) else "НЕТ: scripts/corpora/fetch_all.py"))
    if not os.path.exists(d):
        problems.append("нет data/third_party/eva_lines.jsonl")
    print()
    if problems:
        print("ПРОБЛЕМЫ:")
        for p in problems:
            print("  - " + p)
        return 2
    print("ок")
    return 0


if __name__ == "__main__":
    sys.exit(main())
