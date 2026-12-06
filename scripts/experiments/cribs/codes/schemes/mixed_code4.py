"""Смешанный код: частые диграфы плюс редкие комбинации, память стыка.

Часть слогов кодируется малым набором частых диграфов (даёт концентрацию
пар и низкую h2), часть — редкими многосимвольными кодами (даёт типы).
Память стыка включается с вероятностью q.

Перебор p (доля частых) и q (доля памяти); расстояние до рукописи —
среднее отклонение по семи мерам в полуширинах коридора ядра.

Запуск: ./run -m scripts.experiments.cribs.codes.schemes.mixed_code
"""
import hashlib

from scripts.lib.core import metrics as M
from scripts.lib.core.canon import CORE_BAND, EVA
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.lib.text.inventory import EVA_ALPHABET as AL

VOW = "aeiouy"
PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "eo", "ed", "ar",
         "al", "or", "ot", "oc", "ee", "ct"]
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
CHECK = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = ("типы", "гапакс %", "длина", "h2", "продолж.", "топ-10 %", "внутри", "стык")
NAME = "mixed_code4"


def norm(w):
    w = w.lower().replace("v", "u").replace("j", "i").replace("w", "u").replace("k", "c").replace("z", "s")
    return "".join(c for c in w if c in AL)


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def encode(words, p=0.8, q=0.1, hp=0.0, extra=0, vp=0.0, vn=2):
    out, prev = [], 0
    for w in words:
        res = []
        for s in SY.syllabify(w):
            v = next((c for c in s if c in VOW), None)
            if v is None:
                res.append(AL[AL.index(s[0]) % len(AL)])
                continue
            j = s.index(v)
            onset, coda = s[:j], s[j + 1:]
            r = h(w, s)
            if r % 1000 < p * 1000:
                pair = PAIRS[(r // 1000) % len(PAIRS)]
                if hp and (r // 7919) % 1000 < hp * 1000:
                    pair += "aeou"[(r // 104729) % 4]
                res.append(pair)
            else:
                o = AL[AL.index(onset[-1]) % len(AL)] if onset else AL[r % len(AL)]
                res.append(o)
                res.append(AL[(AL.index(o) * 3 + VOW.index(v)) % len(AL)])
                if coda:
                    res.append(AL[(r + len(coda)) % len(AL)])
                for e in range(extra):
                    res.append(AL[(r // (7 ** (e + 1)) + e * 5) % len(AL)])
        if not res:
            continue
        code = "".join(res)
        if q and prev % 100 < q * 100:
            code = AL[(AL.index(code[0]) + prev) % len(AL)] + code[1:]
        if vp and (h(w) // 13) % 1000 < vp * 1000:
            code += AL[(h(w) // 17) % vn]
        out.append(code)
        prev = AL.index(code[-1])
    return out


def dist(m):
    s = 0.0
    for k in CHECK:
        lo, hi = CORE_BAND[k]
        half = (hi - lo) / 2
        (hi + lo) / 2
        if not (lo <= m[k] <= hi):
            s += min(abs(m[k] - lo), abs(m[k] - hi)) / half
    return s


def main():
    words = [norm(w) for w in open(C.path(C.TRACTATUS)).read().split()]
    words = [w for w in words if w][:30000]
    rows = []
    for p in (0.9, 0.93, 0.95):
        for vp in (0.3, 0.5, 0.7):
            for vn in (2, 3, 4):
                m = M.metrics(encode(words, p, 0.02, 0.0, 0, vp, vn))
                rows.append((p, vp, vn, m, dist(m)))
    rows.sort(key=lambda r: -r[4])
    rows = rows[:8] if False else rows
    md = ["# Смешанный код 4: варианты слова (попытка подгонки)", "",
          "| p | vp | vn | " + " | ".join(TITLES) + " | вне |",
          "|---|---|---|" + "---|" * len(TITLES) + "---|"]
    rows.sort(key=lambda r: r[4])
    for p, extra, q, m, d in rows:
        cells = [f"{m[k]:.2f}" if isinstance(m[k], float) else str(m[k]) for k in KEYS]
        md.append(f"| {p} | {extra} | {q} | " + " | ".join(cells) + f" | {d:.2f} |")
    md.append("| — | — | — | " + " | ".join(
        f"{EVA[k]:.2f}" if isinstance(EVA[k], float) else str(EVA[k]) for k in KEYS) + " | 0 |")
    best = rows[0]
    md += ["", f"Ближе всего: p={best[0]}, vp={best[1]}, vn={best[2]}, вне {best[4]:.2f} полуширины.", "",
           "Статус: подгонка (варианты слова добавляют типы); это не объяснение."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
