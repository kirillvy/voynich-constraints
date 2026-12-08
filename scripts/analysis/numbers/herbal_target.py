"""Цели сравнения: травник рукописи (только абзацы) и вся рукопись.

Печатает восемь мер, посчитанных по данным, и рядом — константы canon.EVA.
Если они расходятся, значит constants устарели относительно текущей
нормализации eva_lines.jsonl.

Запуск: ./run -m scripts.analysis.numbers.herbal_target
"""

import json
import re

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as R
from scripts.lib.out import results as RES
from scripts.lib.text import ivtff

NAME = "herbal_target"
KEYS = (
    ("types", "типы"),
    ("hapax", "гапакс"),
    ("length", "длина"),
    ("h2", "h2"),
    ("succ", "продолжения"),
    ("top10", "топ-10"),
    ("within", "внутри"),
    ("boundary", "стык"),
)


def words(section=None):
    out = []
    for line in open(R.path(R.EVA_LINES), encoding="utf-8"):
        d = json.loads(line)
        if d.get("line_type") != "paragraph":
            continue
        if section and (d.get("section") or "") != section:
            continue
        out += ivtff.tokens(d.get("text_raw") or "")
        out += [
            w.strip().lower()
            for w in []
            if w and re.fullmatch(r"[a-z]+", w.strip().lower())
        ]
    return out


def main():
    herb, man = words("herbal"), words()
    mh, mm = M.metrics(herb), M.metrics(man)
    md = [
        "# Цели сравнения",
        "",
        (
            "Травник — только абзацы (`line_type=paragraph`), заголовки и подписи "
            "выброшены."
        ),
        "",
        f"Слов: травник {len(herb)}, рукопись {len(man)}.",
        "",
        "| мера | травник (сейчас) | рукопись (сейчас) | рукопись (canon) |",
        "|---|---|---|---|",
    ]
    for k, name in KEYS:
        md.append(f"| {name} | {mh[k]:.3f} | {mm[k]:.3f} | {C.EVA[k]:.3f} |")
    dev = max(abs(mm[k] - C.EVA[k]) / max(abs(C.EVA[k]), 1e-9) for k in C.EVA)
    md += [
        "",
        f"Максимальное расхождение рукописи с canon.EVA: {100 * dev:.1f}%.",
        (
            "Константа «травник» в генераторах (3 866 / 74,2 / 5,21) — из более "
            "ранней нормализации; текущая даёт другие числа."
        ),
    ]
    RES.write(RES.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
