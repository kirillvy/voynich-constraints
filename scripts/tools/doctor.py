"""Проверка окружения: каким питоном работаем, что установлено, что на месте.

    ./run -m scripts.tools.doctor
"""
import os
import sys

from scripts import REPO

MIN = (3, 11)

def main():
    print("python      %s" % sys.version.split()[0])
    print("исполняемый %s" % sys.executable)
    print("префикс     %s" % sys.prefix)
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
            problems.append("%s не установлен (%s)" % (m, e))
    try:
        import mlx.core  # noqa: F401
        print("mlx         %s" % getattr(mlx.core if False else __import__("mlx.core", fromlist=["x"]), "__version__", "есть"))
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
