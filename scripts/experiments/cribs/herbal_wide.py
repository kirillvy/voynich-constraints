"""Травник: частоты сглажены + 8% связок.

Слоговый генератор из Tractatus, у которого частоты классов приглушены
(alpha=0,5 — словарь шире), плюс 8% коротких частых связок — роль in/sub/super.
Символы — 25, как в EVA.

Предсказание до опыта: топ-10 опустится к 35%, продолжения поднимутся к 7,9,
длина останется ~4,6.

Запуск: ./run -m scripts.experiments.cribs.herbal_wide
"""
import importlib
import random

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus as C, record as Rec, results as R

NAME = "herbal_wide"
CONNECT = ["s", "d", "y", "o"]
SHARE = 0.08


def main():
    src = importlib.import_module("scripts.experiments.cribs.herbal_rotator")
    words = src.load_words()
    base = src.build(words, 0.7, 0.5, 0.5)
    rng = random.Random(3)
    out = [rng.choice(CONNECT) if rng.random() < SHARE else w for w in base]

    hv = importlib.import_module("scripts.analysis.text.herbal_volume")
    mtoks = []
    for r in map(__import__("json").loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph":
            mtoks += hv.clean(r.get("text_clean") or "")
    man = M.metrics(mtoks)
    m = M.metrics(out)

    names = {"hapax": "гапакс", "length": "длина", "h2": "h2", "succ": "продолжения",
             "top10": "топ-10", "within": "внутри", "boundary": "стык"}
    out_md = ["# Травник: сглаженные частоты + 8% связок", "",
              f"Связок {SHARE:.0%} из {len(CONNECT)}; частоты классов приглушены (alpha=0,5).", "",
              "| мера | вариант | рукопись, травник |", "|---|---|---|"]
    for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        out_md.append(f"| {names[k]} | {m[k]:.2f} | {man[k]:.2f} |")
    bad = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= m[k] <= hi]
    out_md += ["", f"Вне коридора канона: {len(bad)} из 7 ({', '.join(bad)})."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out_md))
    cols = [("metric", "мера", "{}"), ("variant", "вариант", "{:.2f}"),
            ("manuscript", "рукопись", "{:.2f}")]
    rows = [{"metric": k, "variant": round(m[k], 2), "manuscript": round(man[k], 2)}
            for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")]
    print("\n".join(out_md))


if __name__ == "__main__":
    main()
