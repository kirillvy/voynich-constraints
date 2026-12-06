"""Семейство слоговых кодов с таблицей хвостов и памятью на стыке.

Модель: латинское слово режется на слоги; слог кодируется как
  начало(1 буква) + гласная(1 буква) + хвост(1 буква),
где хвост выбирается таблицей (гласная, класс хвоста) -> буква.
Класс хвоста — его тип (пустой, сонорный, s, t, прочее).
Память стыка: первая буква начала сдвигается на k = последняя буква
предыдущего слова mod m.

Восемь чисел против рукописи. Ничего не подгоняется под рукопись:
таблицы строятся из латыни.

Запуск: ./run -m scripts.experiments.cribs.codes.catalog.code_family
"""
import collections

from scripts.lib.core import metrics as M
from scripts.lib.core.canon import EVA
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.lib.text.inventory import EVA_ALPHABET as AL

VOW = "aeiouy"
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = ("типы", "гапакс %", "длина", "h2", "продолж.", "топ-10 %", "внутри", "стык")
NAME = "code_family"


def norm(w):
    w = w.lower().replace("v", "u").replace("j", "i").replace("w", "u").replace("k", "c").replace("z", "s")
    return "".join(c for c in w if c in AL)


def coda_class(syl):
    """Класс хвоста слога (после последней гласной)."""
    last = max((i for i, c in enumerate(syl) if c in VOW), default=-1)
    tail = syl[last + 1:]
    if not tail:
        return "0"
    if tail[-1] in "srlmntx":
        return tail[-1]
    return "x"


def build_table(words):
    """(гласная, класс хвоста) -> буква; гласная -> буква."""
    pairs = collections.Counter()
    for w in words:
        for s in SY.syllabify(w):
            v = next((c for c in s if c in VOW), None)
            if v:
                pairs[(v, coda_class(s))] += 1
    tab = {}
    for i, (k, _) in enumerate(sorted(pairs)):
        tab[k] = AL[i % len(AL)]
    vow_tab = {}
    for i, v in enumerate(sorted({k[0] for k in pairs})):
        vow_tab[v] = AL[(i + 7) % len(AL)]
    return tab, vow_tab


def encode(words, tab, vow_tab, m=0, vowel_from_onset=False, state_p=0.0):
    out, prev = [], 0
    for w in words:
        res = []
        for si, s in enumerate(SY.syllabify(w)):
            v = next((c for c in s if c in VOW), None)
            if v is None:
                res.append(AL[AL.index(s[0]) % len(AL)])
                continue
            j = s.index(v)
            onset, coda = s[:j], s[j + 1:]
            o = AL[AL.index(onset[-1]) % len(AL)] if onset else AL[len(res) % len(AL)]
            if not res and m and (state_p >= 1.0 or (state_p and prev % 10 < state_p * 10)):
                o = AL[(AL.index(o) + prev) % len(AL)]
            res.append(o)
            if vowel_from_onset:
                res.append(AL[(AL.index(o) * 3 + VOW.index(v)) % len(AL)])
            else:
                res.append(vow_tab[v])
            if coda:
                res.append(tab.get((v, coda_class(s)), AL[len(res) % len(AL)]))
        if res:
            out.append("".join(res))
            prev = AL.index(res[-1])
    return out


def main():
    words = [norm(w) for w in open(C.path(C.TRACTATUS)).read().split()]
    words = [w for w in words if w][:30000]
    tab, vow_tab = build_table(words[:5000])
    rows = []
    variants = [
        ("слог: гласная из таблицы, память 0", {"m": 0}),
        ("слог: гласная от начала (диграф)", {"m": 0, "vowel_from_onset": True}),
        ("то же + память 30% m=4", {"m": 4, "vowel_from_onset": True, "state_p": 0.3}),
        ("то же + память 30% m=7", {"m": 7, "vowel_from_onset": True, "state_p": 0.3}),
    ]
    for name, kw in variants:
        enc = encode(words, tab, vow_tab, **kw)
        rows.append((name, M.metrics(enc)))
    md = ["# Семейство слоговых кодов", "",
          "Слог = начало + гласная + хвост; хвост — по таблице (гласная,",
          "класс хвоста); память стыка — сдвиг первой буквы на m.",
          "Таблицы из латыни, рукопись не участвовала.", "",
          "| текст | " + " | ".join(TITLES) + " |",
          "|---|" + "---|" * len(TITLES)]
    for name, mtr in rows:
        cells = [f"{mtr[k]:.2f}" if isinstance(mtr[k], float) else str(mtr[k]) for k in KEYS]
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    md.append("| рукопись | " + " | ".join(
        f"{EVA[k]:.2f}" if isinstance(EVA[k], float) else str(EVA[k]) for k in KEYS) + " |")
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
