"""Подбор кода под ТРАВНИК (10 813 слов), а не под рукопись целиком.

Цель: типы 3 324, гапакс 68,7, длина 4,77, h2 2,40, продолж. 7,98,
топ-10 35,66, внутри 1,60, стык 0,118 (results/numbers/claims/almagest_cut.md).

Сетка: доля частых диграфов p, доля позиционного ключа pf, память стыка q.

Запуск: ./run -m scripts.experiments.cribs.herbal.herbal_fit
"""
import hashlib

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.lib.text.inventory import EVA_ALPHABET as AL

VOW = "aeiouy"
PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "eo", "ed", "ar",
         "al", "or", "ot", "oc", "ee", "ct"]
TARGET = {"types": None, "hapax": 68.71, "length": 4.77, "h2": 2.40,
          "succ": 7.98, "top10": 34.75, "within": 1.60, "boundary": 0.09}
BAND = {"types": (3300, 4400), "hapax": (71.6, 74.3), "length": (4.75, 5.39),
        "h2": (2.38, 3.0), "succ": (7.11, 7.88), "top10": (33.5, 36.5),
        "within": (1.4, 1.72), "boundary": (0.03, 0.18)}
NAME = "herbal_fit"


def norm(w):
    w = w.lower().replace("v", "u").replace("j", "i").replace("w", "u").replace("k", "c").replace("z", "s")
    return "".join(c for c in w if c in AL)


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def encode(words, p, pf, q):
    out, prev = [], 0
    for i, w in enumerate(words):
        res = []
        for s in SY.syllabify(w):
            v = next((c for c in s if c in VOW), None)
            if v is None:
                continue
            j = s.index(v)
            onset, coda = s[:j], s[j + 1:]
            r = h(w, s)
            if r % 1000 < p * 1000:
                res.append(PAIRS[(r // 1000) % len(PAIRS)])
            else:
                o = AL[AL.index(onset[-1]) % len(AL)] if onset else AL[r % len(AL)]
                res.append(o)
                res.append(AL[(AL.index(o) * 3 + VOW.index(v)) % len(AL)])
                if coda:
                    res.append(AL[(r + len(coda)) % len(AL)])
                if (r // 7919) % 1000 < pf * 1000:
                    res.append(AL[(r // 11 + i) % len(AL)])
        if not res:
            continue
        code = "".join(res)
        if prev % 100 < q * 100:
            code = AL[(AL.index(code[0]) + prev) % len(AL)] + code[1:]
        out.append(code)
        prev = AL.index(code[-1])
    return out


def dist(m):
    s = 0.0
    for k, (lo, hi) in BAND.items():
        v = m[k]
        if not (lo <= v <= hi):
            s += min(abs(v - lo), abs(v - hi)) / ((hi - lo) / 2)
    return s


def main():
    lines = [l for l in open(C.path(C.TRACTATUS)) if len(l.strip()) > 150]
    words = [norm(w) for w in " ".join(lines).split()]
    words = [w for w in words if w][:10813]
    rows = []
    for p in (0.6, 0.7, 0.8, 0.85, 0.9):
        for pf in (0.0, 0.3, 0.6):
            for q in (0.0, 0.03):
                m = M.metrics(encode(words, p, pf, q))
                rows.append((p, pf, q, m, dist(m)))
    rows.sort(key=lambda r: r[4])
    md = ["# Подбор кода под травник (10 813 слов)", "",
          "| p | pf | q | типы | гапакс % | длина | h2 | продолж. | топ-10 % | внутри | стык | вне |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p, pf, q, m, d in rows[:10]:
        md.append(f"| {p} | {pf} | {q} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | "
                  f"{m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | "
                  f"{m['boundary']:.2f} | {d:.2f} |")
    md += ["", "| цель (травник) | | | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 | 0,118 | 0 |"]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
