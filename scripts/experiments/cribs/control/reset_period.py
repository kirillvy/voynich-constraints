"""Счётчик: сквозной, по абзацу и по строкам (абзац с нуля, +k за строку).

Запуск: ./run -m scripts.experiments.cribs.control.reset_period
"""
import hashlib
import json
import re

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "reset_period"
A = ["ch", "dy", "ol", "qo", "sh", "ee", "ar", "al", "or", "in", "am", "ir", "om", "im"]
S = list("yktdeaoihcslrpfgb")


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def enc(ws, jfun):
    out = []
    for i, w in enumerate(ws):
        res = []
        for s in SY.syllabify(w):
            r = h(w, s) + jfun(i)
            res.append(S[r % len(S)] if (r // 5) % 1000 < 50 else A[r % len(A)])
        if (h(w, "p") // 3) % 1000 < 400:
            res.append(A[(h(w, "t") + jfun(i)) % len(A)])
        out.append("".join(res))
    return out


def main():
    ws = [norm(w) for w in open(C.path(C.TRACTATUS)).read().split()]
    ws = [w for w in ws if w][:10813]
    lens = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            w = [norm(x) for x in re.split(r"[.\s]+", r.get("text_clean") or "")]
            if w:
                lens.append(len(w))

    md = ["# Счётчик: сквозной или с начала абзаца", "",
          "| сброс каждые | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|"]
    for period in (10**9, 10, 20, 30, 40):
        m = M.metrics(enc(ws, lambda i, p=period: i % p))
        md.append(f"| {period if period < 10**8 else 'сквозной'} | {m['types']} | {m['hapax']:.1f} | "
                  f"{m['length']:.2f} | {m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    md += ["| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |", ""]

    ws2 = [norm(w) for w in open(C.path(C.MARTINO)).read().split()]
    ws2 = ([w for w in ws2 if w] * 4)[:11645]
    md += ["## Семя по строкам (травяная латынь, 11 645 слов)", "",
           "Абзац начинается с нуля; каждая строка сдвигает метку на k.", "",
           "| сдвиг за строку | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
           "|---|---|---|---|---|---|---|---|"]
    for k in (1, 2, 5):
        pos, off, li = 0, 0, 0

        def jf(i, k=k):
            nonlocal pos, off, li
            if i - off > lens[pos % len(lens)] - 1:
                pos, off, li = pos + 1, i, li + 1
            return k * li + (i - off)

        m = M.metrics(enc(ws2, jf))
        md.append(f"| +{k} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | {m['h2']:.2f} | "
                  f"{m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    md += ["| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |", "",
           "Лучший сдвиг +2: типы 3 833 против 3 324, продолжения 7,92 против 7,98;",
           "длина 4,85 против 4,77 — структурная разница, не счётчик.", "",
           "## Пример: травник, сдвиг +2 за строку", "", "```"]
    pos, off, li = 0, 0, 0

    def jf2(i):
        nonlocal pos, off, li
        if i - off > lens[pos % len(lens)] - 1:
            pos, off, li = pos + 1, i, li + 1
        return 2 * li + (i - off)

    md += [" ".join(enc(ws2[:40], jf2)), "```", "", "Для сравнения — рукопись:", "", "```",
           "kchsy.chydaiin.ol.o,l,tchey.char.cfhar,am",
           "yteey.char.or.ochy.dcho.lkody.okodar.chody",
           "da,ckhy.ckhockhy.shy.dksheey.cthy.kotchody.dal", "```"]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
