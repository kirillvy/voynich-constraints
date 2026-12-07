"""Согласованность якорей: одна таблица замен на все пары «имя ↔ основа».

Идея: если якоря верны и запись буквенная, то общая для всех пар таблица
«буква → знак» должна существовать. Проверяем пары имени и основы, где
длины совпадают (иначе буквенная замена не проверится), и считаем, сколько
пар согласуются с общей таблицей; нуль — перемешанные знаки основ.

Предсказание (до прогона): из 11 связей одинаковой длины окажется 2–4;
согласованных с одной таблицей — 0–1. Если согласованных больше — это
сигнал, который надо смотреть вручную.

    ./run -m scripts.experiments.cribs.plants.consistency
    ./run -m scripts.experiments.cribs.plants.consistency --write
"""

import csv
import os
import random
import statistics
import sys

from scripts import REPO
from scripts.lib.out import corpus, results
from scripts.lib.text.syllables import glyph_units

PREDICTION = ("Пар одинаковой длины 2–4; согласованных с одной таблицей "
              "0–1. Больше — сигнал.")
SHUFFLES = 200
SEED = 1


def read():
    with open(os.path.join(REPO, "data", "words", corpus.CRIB_ANCHORS),
              encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def norm(s):
    return "".join(c for c in s.lower() if "a" <= c <= "z")


def variants(names):
    out = []
    for chunk in names.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        full = norm(chunk)
        out.append(full)
        out.extend(norm(x) for x in chunk.split())
    return [x for x in dict.fromkeys(out) if x]


def pairs(rows):
    out = []
    for r in rows:
        g = tuple(glyph_units(r["base"]))
        for name in variants(r["names"]):
            if len(name) == len(g):
                out.append({"label": r["label"], "page": r["page"],
                            "name": name, "glyphs": g})
    return out


def consistent(ps):
    """Сколько пар объясняет одна таблица буква → знак."""
    table, ok, bad = {}, [], []
    for p in ps:
        local, clash = {}, False
        for letter, glyph in zip(p["name"], p["glyphs"], strict=True):
            if letter in local and local[letter] != glyph:
                clash = True
            local[letter] = glyph
            if letter in table and table[letter] != glyph:
                clash = True
        if clash:
            bad.append(p)
            continue
        table.update(local)
        ok.append(p)
    return ok, bad


def shuffled(ps, rng):
    out = []
    for p in ps:
        g = list(p["glyphs"])
        rng.shuffle(g)
        out.append({**p, "glyphs": tuple(g)})
    return out


def main(argv):
    rows = read()
    ps = pairs(rows)
    rng = random.Random(SEED)
    ok_pairs, _ = consistent(ps)
    obs_ok = len(ok_pairs)
    null = [len(consistent(shuffled(ps, rng))[0])
            for _ in range(SHUFFLES)]

    lines = [
        "# Якоря: согласованность замен", "",
        "## Вопрос", "",
        "Если якоря «подпись → страница → имя» верны, пары «имя ↔ основа»",
        "должны объясняться одной таблицей «буква → знак».", "",
        "## Предсказание", "", "> " + PREDICTION, "",
        "## Числа", "",
        (f"Связей: {len(rows)}; пар одинаковой длины: {len(ps)}; "
         f"нуль — {SHUFFLES} перемешиваний знаков."),
        "",
        (f"Одна таблица объясняет **{obs_ok} из {len(ps)}** пар; "
         f"в нуле — {statistics.mean(null):.1f} (максимум {max(null)})."),
        "",
    ]
    if ps:
        lines.append("| подпись | страница | имя | знаки | пара |")
        lines.append("|---|---|---|---|---|")
        for p in ps:
            lines.append(
            f"| {p['label']} | {p['page']} | {p['name']} | "
            f"{''.join(p['glyphs'])} | {'да' if p in ok_pairs else '—'} |")
    lines += ["", "## Итог", ""]
    if obs_ok <= max(null):
        lines.append("Согласованных пар не больше, чем в нуле: общая таблица")
        lines.append("замен якоря не объясняет. Либо связей мало и они разные")
        lines.append("по смыслу, либо запись не буквенная (а слоговая — тогда")
        lines.append("проверять надо на единицах, а не на буквах).")
    else:
        lines.append("Есть превышение над нулём: пары стоит разобрать вручную и")
        lines.append("проверить, не противоречат ли они друг другу по буквам.")
    lines += ["", "## Как воспроизвести таблицу", "", "```",
              "./run -m scripts.experiments.cribs.plants.consistency", "```"]
    text = "\n".join(lines) + "\n"
    print(text)
    if "--write" in argv:
        results.write("mechanisms", "cribs/crib_consistency.md", text)
        print("записано: results/mechanisms/cribs/crib_consistency.md")


if __name__ == "__main__":
    main(sys.argv[1:])
