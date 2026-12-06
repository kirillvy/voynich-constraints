"""Атака словарём: две проверки — длина и сохранение статистики.

1. Слоговой код: слово из k слогов даёт k знаков. Рукопись разбирается на
   3,9–5,1 знака при 2,16 слога в латинском слове — длины не сходятся.
2. Подстановка: по паттерну повторов у топ-100 слов медиана ~1 900
   кандидатов; и она сохраняет внутрисловную MI, а у рукописи 1,67 против
   0,74 у латыни.

Запуск: ./run -m scripts.experiments.cribs.control.dictionary_attack
"""
import collections
import glob
import json
import os

from scripts import REPO
from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "dictionary_attack"
PAIRS = ["ch", "sh", "qo", "dy", "ol", "in", "al", "or", "ar", "ee", "am", "ir", "om", "im"]
SING = "yktdeaoihcslrpfgb"
UNITS = sorted(PAIRS + list(SING), key=len, reverse=True)


def pat(w):
    d, out = {}, []
    for ch in w:
        if ch not in d:
            d[ch] = len(d)
        out.append(d[ch])
    return tuple(out)


def main():
    lo = hi = cnt = 0
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        for w in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in w.lower() if "a" <= c <= "z")
            if len(w) < 2:
                continue
            mn = [10**9] * (len(w) + 1)
            mx = [-1] * (len(w) + 1)
            mn[0] = mx[0] = 0
            for i in range(len(w)):
                if mx[i] < 0:
                    continue
                for u in UNITS:
                    if w.startswith(u, i):
                        mn[i + len(u)] = min(mn[i + len(u)], mn[i] + 1)
                        mx[i + len(u)] = max(mx[i + len(u)], mx[i] + 1)
            if mx[-1] < 0:
                continue
            cnt += 1
            lo += mn[-1]
            hi += mx[-1]
    syl = [len(SY.syllabify(w)) for w in
           [norm(x) for x in open(C.path(C.TRACTATUS)).read().split()][:10813]]

    idx = collections.defaultdict(set)
    for f in glob.glob(os.path.join(str(REPO), "data", "third_party", "*.txt")):
        if "eva" in f or "timm" in f:
            continue
        for w in open(f, errors="ignore").read().lower().split():
            w = norm(w)
            if 2 <= len(w) <= 8:
                idx[pat(w)].add(w)
    freq = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        for w in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in w.lower() if "a" <= c <= "z")
            if 2 <= len(w) <= 8:
                freq[w] += 1
    cand = [len(idx.get(pat(w), ())) for w, _ in freq.most_common(100)]
    cand.sort()

    md = ["# Атака словарём: две проверки", "",
          f"Рукопись: {cnt} слов, знаков на слово {lo/cnt:.2f}–{hi/cnt:.2f}.",
          f"Латынь (трактат): слогов на слово {sum(syl)/len(syl):.2f}.", "",
          "**1. Слоговой код не сходится по длине.** Слово из k слогов дало бы",
          "k знаков; у рукописи знаков в 2 раза больше, чем слогов.", "",
          f"**2. Подстановка даёт медиану {cand[len(cand)//2]} кандидатов** на слово",
          f"по паттерну повторов (топ-100; мин {cand[0]}, макс {cand[-1]}), и она",
          "не может изменить внутрисловную MI: у латыни 0,74, у рукописи 1,67.",
          "", "Вывод: атака словарём в лоб упирается не в перебор, а в две",
          "несовместимости — длина и сохранение статистики подстановкой."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
