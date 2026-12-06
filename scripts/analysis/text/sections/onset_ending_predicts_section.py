"""Раздел по паре «начало + окончание» на отложенных страницах.

То же деление страниц пополам, что и в ending_predicts_section, но признак —
(первая лигура, последняя лигура) Тимма; откат: пара → окончание → начало.
Контроль — пары перемешаны между тестовыми словами.

Запуск: ./run -m scripts.analysis.text.sections.onset_ending_predicts_section
"""
import collections
import json
import random

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "onset_ending_predicts_section"
LIG = sorted(LIGATURES, key=len, reverse=True)
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]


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


def main():
    words = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        page = (r.get("page_id") or "").lstrip("f")
        sec = r.get("section") or "?"
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) < 2:
                continue
            g = seg(w)
            words.append((page, sec, g[0], g[-1]))
    pages = sorted({p for p, *_ in words})
    random.seed(1)
    random.shuffle(pages)
    half = set(pages[:len(pages) // 2])
    train = [w for w in words if w[0] in half]
    test = [w for w in words if w[0] not in half]

    tab = collections.defaultdict(collections.Counter)
    for _, sec, a, b in train:
        tab[(a, b)][sec] += 1
        tab[("end", b)][sec] += 1
        tab[("start", a)][sec] += 1
    major = collections.Counter(sec for _, sec, *_ in train).most_common(1)[0][0]

    def pred(a, b):
        for k in ((a, b), ("end", b), ("start", a)):
            if tab[k]:
                return tab[k].most_common(1)[0][0]
        return major

    def acc(rows):
        ok, tot, rec = 0, 0, collections.Counter()
        allt = collections.Counter()
        for _, sec, a, b in rows:
            tot += 1
            allt[sec] += 1
            if pred(a, b) == sec:
                ok += 1
                rec[sec] += 1
        return ok / tot, {s: rec[s] / allt[s] for s in ORDER if allt[s]}

    real, per = acc(test)
    base = sum(1 for _, sec, *_ in test if sec == major) / len(test)
    rnd = []
    ends = [b for *_, b in test]
    for _ in range(20):
        sh = [(p, s, a, random.choice(ends)) for p, s, a, _ in test]
        rnd.append(acc(sh)[0])
    md = ["# Раздел по паре «начало + окончание»", "",
          f"Обучающих слов {len(train)}, тестовых {len(test)}.", "",
          f"- точность по паре: **{100*real:.0f}%**;",
          f"- базовая линия: {100*base:.0f}%;",
          f"- контроль (пары перемешаны): {100*sum(rnd)/len(rnd):.0f}%.", "",
          "| раздел | полнота |", "|---|---|"]
    for s in ORDER:
        if s in per:
            md.append(f"| {s} | {100*per[s]:.0f}% |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
