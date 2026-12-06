"""Код каталога: таблица частых слов + список остатков + позиционный слой.

1. K самых частых латинских слов — таблица: короткий диграф-код (частые пары,
   низкая h2).
2. Остальные слова — «список»: слоговой код плюс символ по хешу слова
   (различает слова, не завися от позиции).
3. Позиционный слой: с вероятностью pf к коду редкого слова добавляется
   символ от номера слова (ключ на позицию).

Цель — травник 10 813 слов: типы 3 324, гапакс 68,7, длина 4,77, h2 2,40,
продолж. 7,98, топ-10 35,66, внутри 1,60, стык 0,118.

Запуск: ./run -m scripts.experiments.cribs.codes.catalog.catalog_code
"""
import collections
import hashlib

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.lib.text.inventory import EVA_ALPHABET as AL

VOW = "aeiouy"
PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "eo", "ed", "ar",
         "al", "or", "ot", "oc", "ee", "ct", "po", "ko", "to", "so",
         "do", "lo", "ro", "no", "mo", "ce", "te", "pe", "ke", "se"]
BAND = {"types": (3500, 4250), "hapax": (71.6, 74.3), "length": (4.75, 5.39),
        "h2": (2.38, 3.0), "succ": (7.11, 7.88), "top10": (33.5, 36.5),
        "within": (1.4, 1.72), "boundary": (0.03, 0.18)}
NAME = "catalog_code"


def norm(w):
    w = w.lower().replace("v", "u").replace("j", "i").replace("w", "u").replace("k", "c").replace("z", "s")
    return "".join(c for c in w if c in AL)


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def make_table(words, k):
    cnt = collections.Counter(words)
    return [w for w, _ in cnt.most_common(k)]


def encode(words, table, pf=0.0):
    rank = {w: i for i, w in enumerate(table)}
    out = []
    for i, w in enumerate(words):
        if w in rank:
            out.append(PAIRS[rank[w] % len(PAIRS)])
            continue
        res = []
        for s in SY.syllabify(w):
            v = next((c for c in s if c in VOW), None)
            if v is None:
                continue
            j = s.index(v)
            onset, coda = s[:j], s[j + 1:]
            r = h(w, s)
            o = AL[AL.index(onset[-1]) % len(AL)] if onset else AL[r % len(AL)]
            res.append(o)
            res.append(AL[(AL.index(o) * 3 + VOW.index(v)) % len(AL)])
            if coda:
                res.append(AL[(r + len(coda)) % len(AL)])
        r = h(w)
        res.append(AL[r % len(AL)])              # подпись слова (список)
        if pf and (r // 7919) % 1000 < pf * 1000:
            res.append(AL[(r // 11 + i) % len(AL)])  # позиционный слой
        if res:
            out.append("".join(res))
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
    for k in (20, 40, 60, 80):
        table = make_table(words, k)
        for pf in (0.0, 0.25, 0.5):
            m = M.metrics(encode(words, table, pf))
            rows.append((k, pf, m, dist(m)))
    rows.sort(key=lambda r: r[3])
    md = ["# Код каталога: таблица + список + позиционный слой", "",
          "| K | pf | типы | гапакс % | длина | h2 | продолж. | топ-10 % | внутри | стык | вне |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, pf, m, d in rows[:10]:
        md.append(f"| {k} | {pf} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | "
                  f"{m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | "
                  f"{m['boundary']:.2f} | {d:.2f} |")
    md += ["", "| цель (травник) | | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 | 0,118 | 0 |"]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
