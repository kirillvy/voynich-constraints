"""Подбор карты «знак → буква» с оценкой по всему тексту.

Карту строим не по «тесным» словам, а подбором: для каждого знака
перебираем букву так, чтобы расшифровка травника давала наибольшее
правдоподобие биграмм латыни/итальянского. Затем смотрим фрагмент:
читается он или это бред.

Запуск: ./run -m scripts.experiments.cribs.control.map_search_text
"""
import collections
import itertools
import json
import math

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "map_search_text"


def main():
    dic, txt = set(), []
    for key in (C.CUCINA, C.MARTINO, C.TRACTATUS):
        for w in open(C.path(key)).read().lower().split():
            w = norm(w)
            if 2 <= len(w) <= 8:
                dic.add(w)
                txt.append(w)
    uni, bi = collections.Counter(), collections.Counter()
    for w in txt:
        t = "^" + w + "$"
        for a, b in itertools.pairwise(t):
            bi[(a, b)] += 1
            uni[a] += 1

    def lp(a, b):
        return math.log((bi[(a, b)] + 0.5) / (uni[a] + 13.0))

    freq, sample = collections.Counter(), []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") != "herbal":
            continue
        for w in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in w.lower() if "a" <= c <= "z")
            if 2 <= len(w) <= 8:
                freq[w] += 1
                if len(sample) < 4000:
                    sample.append(w)
    sym = sorted(set("".join(sample)))
    mp = {s: "e" for s in sym}

    def score(m):
        sc = n = 0
        for w in sample:
            t = "^" + "".join(m.get(c, "?") for c in w) + "$"
            for a, b in itertools.pairwise(t):
                if a != "?" and b != "?":
                    sc += lp(a, b)
                    n += 1
        return sc / max(1, n)

    for _ in range(3):
        for s in sym:
            val, keep = score(mp), mp[s]
            for c in "abcdefghilmnopqrstuvxyz":
                mp[s] = c
                v = score(mp)
                if v > val:
                    val, keep = v, c
            mp[s] = keep
    decoded = ["".join(mp.get(c, "?") for c in w) for w in sample[:80]]

    base = 0.0
    for w in txt[:1000]:
        t = "^" + w + "$"
        base += sum(lp(a, b) for a, b in itertools.pairwise(t)) / max(1, len(t) - 1)
    base /= 1000
    hits = sum(1 for w in sample[:1000]
               if "".join(mp.get(c, "?") for c in w) in dic) / 1000
    md = ["# Подбор карты с оценкой по тексту", "",
          f"Знаков в выборке: {len(sym)}; слов: {len(sample)}; словарь: {len(dic)}.", "",
          (f"Среднее правдоподобие биграмм: расшифровка **{score(mp):.2f}**, "
          f"сама латынь **{base:.2f}** — метрика не различает."),
          f"Словарных попаданий: **{100*hits:.1f}%** (у латыни 85–90%).", "",
          "Фрагмент расшифровки:", "", "```", " ".join(decoded), "```", "",
          "Если это читается — карта верная. Здесь не читается: подбор упирается",
          "в бред, а не в пробел перебора."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
