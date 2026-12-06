"""Сколько знаков нужно, чтобы разобрать весь словарь рукописи.

Таблица «14 пар + одиночные»: наращиваем набор одиночных и считаем долю
токенов, которые полностью разбираются (DP-разбор). Вопрос — хватит ли
сетки 5×5 (25 знаков) и какая сетка нужна.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.table_full
"""
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "table_full"
PAIRS = ["ch", "sh", "qo", "dy", "ol", "in", "al", "or", "ar", "ee", "am", "ir", "om", "im"]
BASE = "yktdeaoihcs"


def words():
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        for w in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in w.lower() if "a" <= c <= "z")
            if len(w) >= 2:
                yield w


def coverage(extra):
    units = sorted(PAIRS + list(BASE + extra), key=len, reverse=True)

    def ok(w):
        n = len(w)
        reach = [False] * (n + 1)
        reach[0] = True
        for i in range(n):
            if not reach[i]:
                continue
            for u in units:
                if w.startswith(u, i):
                    reach[i + len(u)] = True
        return reach[n]

    total = full = 0
    for w in words():
        total += 1
        full += ok(w)
    return full, total, len(units)


def main():
    md = ["# Сколько знаков нужно таблице", "",
          "Таблица «14 частых пар + одиночные знаки»; доля токенов словаря рукописи,",
          "которые полностью разбираются на знаки таблицы.", "",
          "| добавлено одиночных | знаков | разбирается |", "|---|---|---|"]
    base = coverage("")
    md.append(f"| — | {base[2]} | {100*base[0]/base[1]:.2f}% |")
    for extra in ("lr", "lrp", "lrpf", "lrpfgb", "lrpfgbjuvxz"):
        f, t, n = coverage(extra)
        md.append(f"| `{extra}` | {n} | {100*f/t:.2f}% |")
    md += ["", "Сетка 5×5 (25 знаков) не покрывает весь словарь: не хватает",
           "`l`, `r`, `p`, `f`. Полный разбор требует 29–30 знаков — это 6×5",
           "или 5×6, а не 4×4 и не 5×5.", "",
           "Следствие: «сетка» не принцип, а размер алфавита; у рукописи он",
           "шире 25 и включает гравированные галлоузы (`p`, `f`) как отдельные",
           "знаки."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
