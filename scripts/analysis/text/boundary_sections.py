"""Стык по разделам: один и тот же механизм?

Считаем MI между последним знаком слова и первым знаком следующего
(минус перемешанный нуль) по каждому разделу отдельно. Если стык
заметно разный, значит правило на границе слов у разделов не одно.

Запуск: ./run -m scripts.analysis.text.boundary_sections
"""
import json

from scripts.analysis.text import herbal_volume as hv
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "boundary_sections"


def main():
    by = {}
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        toks = hv.clean(r.get("text_clean") or "")
        if not toks:
            continue
        key = (r.get("section") or "?", r.get("line_type") or "?")
        by.setdefault(key, []).extend(toks)
    allt = [t for ts in by.values() for t in ts]
    rows = []
    for (sec, lt), toks in sorted(by.items(), key=lambda x: -len(x[1])):
        if len(toks) < 600:
            continue
        rows.append({"section": sec, "type": lt, "tokens": len(toks),
                     "boundary": round(M.metrics(toks)["boundary"], 3)})
    rows.sort(key=lambda r: -r["boundary"])
    rows.append({"section": "вся рукопись", "type": "—", "tokens": len(allt),
                 "boundary": round(M.metrics(allt)["boundary"], 3)})
    cols = [("section", "раздел", "{}"), ("type", "строки", "{}"),
            ("tokens", "токенов", "{:,}".replace(",", " ")),
            ("boundary", "стык", "{:.3f}")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(
        ["# Стык по разделам", "",
         "MI последний знак → первый знак, минус перемешанный нуль, по разделам. "
         "Разные значения — разные правила на границе слов.", "",
         "| раздел | строки | токенов | стык |", "|---|---|---|---|"]
        + [f"| {r['section']} | {r['type']} | {r['tokens']} | {r['boundary']:.3f} |" for r in rows]
        + ["", "Слабейший — травник, сильнейший — звёзды и космология (круги)."]))
    print("\n".join(f"{r['section']:14s} {r['tokens']:6d} {r['boundary']:.3f}" for r in rows))


if __name__ == "__main__":
    main()
