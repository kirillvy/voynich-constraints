"""Предсказывает ли окончание раздел на отложенных страницах?

Делим страницы пополам по фолио: на одной половине строим таблицу
«окончание → частый раздел», на другой предсказываем раздел каждого слова.
Базовая линия — самый частый раздел; контроль — окончания перемешаны.

Запуск: ./run -m scripts.analysis.text.sections.ending_predicts_section
"""
import collections
import json
import random

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "ending_predicts_section"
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
            words.append((page, sec, seg(w)[-1]))
    pages = sorted({p for p, _, _ in words})
    random.seed(1)
    random.shuffle(pages)
    half = set(pages[:len(pages) // 2])
    train = [w for w in words if w[0] in half]
    test = [w for w in words if w[0] not in half]

    table = collections.defaultdict(collections.Counter)
    for _, sec, end in train:
        table[end][sec] += 1
    major = collections.Counter(sec for _, sec, _ in train).most_common(1)[0][0]

    def acc(rows):
        ok = 0
        rec = collections.Counter()
        tot = collections.Counter()
        for _, sec, end in rows:
            pred = table[end].most_common(1)[0][0] if end in table else major
            tot[sec] += 1
            if pred == sec:
                ok += 1
                rec[sec] += 1
        per = {s: rec[s] / tot[s] for s in ORDER if tot[s]}
        return ok / len(rows), per

    real, per = acc(test)
    base = sum(1 for _, sec, _ in test if sec == major) / len(test)
    rnd = []
    for _ in range(20):
        sh = [(p, s, random.choice([e for _, _, e in test])) for p, s, _ in test]
        rnd.append(acc(sh)[0])
    md = ["# Окончание предсказывает раздел?", "",
          (f"Обучающих слов {len(train)}, тестовых {len(test)}, страниц "
          f"{len(half)} / {len(pages)-len(half)}."), "",
          f"- точность по окончанию: **{100*real:.0f}%**;",
          f"- базовая линия (самый частый раздел): {100*base:.0f}%;",
          (f"- контроль (окончания перемешаны): {100*sum(rnd)/len(rnd):.0f}% "
          f"({100*min(rnd):.0f}–{100*max(rnd):.0f}%)."), "",
          "| раздел | полнота |", "|---|---|"]
    for s in ORDER:
        if s in per:
            md.append(f"| {s} | {100*per[s]:.0f}% |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
