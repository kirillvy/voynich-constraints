"""Меняется ли окончание вместе с разделом при одной основе?

Слово режется на лигатуры Тимма: основа — всё до последней группы,
окончание — последняя группа. Для основ, встречающихся в ≥2 разделах,
считаем условную энтропию H(окончание | основа) и её уменьшение при
знании раздела; контроль — перемешивание разделов внутри основы.

Запуск: ./run -m scripts.analysis.text.sections.stem_ending_sections
"""
import collections
import json
import math
import random

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "stem_ending_sections"
LIG = sorted(LIGATURES, key=len, reverse=True)


def seg(w):
    out, i = [], 0
    while i < len(w):
        for g in LIG:
            if w.startswith(g, i):
                out.append(g)
                i += len(g)
                break
        else:
            out.append(w[i])
            i += 1
    return out


def H(cnt):
    n = sum(cnt.values())
    return -sum(v / n * math.log2(v / n) for v in cnt.values())


def mi(occ):
    """occ = [(stem, end, section)] — I(end; section | stem)."""
    by_stem = collections.defaultdict(list)
    for s, e, sec in occ:
        by_stem[s].append((e, sec))
    total = 0.0
    n = 0
    for items in by_stem.values():
        ends = collections.Counter(e for e, _ in items)
        h1 = H(ends)
        by = collections.defaultdict(collections.Counter)
        for e, sec in items:
            by[sec][e] += 1
        h2 = sum(sum(c.values()) / len(items) * H(c) for c in by.values())
        total += len(items) * (h1 - h2)
        n += len(items)
    return total / n


def main():
    occ = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) < 2:
                continue
            g = seg(w)
            occ.append((tuple(g[:-1]), g[-1], sec))
    stems = collections.Counter(s for s, _, _ in occ)
    kept = [(s, e, sec) for s, e, sec in occ if stems[s] >= 6]
    real = mi(kept)
    secs_of = collections.defaultdict(list)
    for s, _, sec in kept:
        secs_of[s].append(sec)
    random.seed(1)
    nulls = []
    for _ in range(50):
        sh = [(s, e, random.choice(secs_of[s])) for s, e, _ in kept]
        nulls.append(mi(sh))
    md = ["# Окончание и раздел при одной основе", "",
          (f"Вхождений {len(kept)}, основ {len({s for s,_,_ in kept})}. "
          f"I(окончание; раздел | основа) = {real:.4f} бит; "
          f"контроль (разделы перемешаны внутри основы): "
          f"{sum(nulls)/len(nulls):.4f} бит, 5–95% "
          f"{sorted(nulls)[2]:.4f}–{sorted(nulls)[47]:.4f}."), "",
          ("Если окончание маркирует раздел, реальная величина должна быть "
          "выше контроля."), ""]
    by_stem = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for s, e, sec in kept:
        by_stem[s][sec][e] += 1
    rows = []
    for s, by in by_stem.items():
        if not s or sum(sum(c.values()) for c in by.values()) < 15 or len(by) < 2:
            continue
        mods = {sec: c.most_common(1)[0][0]
                for sec, c in by.items() if sum(c.values()) >= 4}
        if len(set(mods.values())) > 1:
            rows.append((s, mods))
    rows.sort(key=lambda r: -sum(sum(c.values()) for c in by_stem[r[0]].values()))
    md += ["| основа | окончания по разделам |", "|---|---|"]
    for s, mods in rows[:8]:
        md.append("| `" + "|".join(s) + "` | "
                  + "; ".join(f"{sec}: `{e}`" for sec, e in sorted(mods.items())) + " |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
