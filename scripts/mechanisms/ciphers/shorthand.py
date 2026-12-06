from scripts.lib.out import corpus

"""Скоропись и сокращения: три эксперимента, на которых держится один тезис.

1. Дипломатическая запись против раскрытой (cremma-medieval-lat).
2. Порча обычными сокращениями по уровням L0..L4.
3. Лигатуры: частая триграмма заменяется одним знаком (20/50/100 знаков).

Печатает таблицу и сохраняет results/mechanisms/codes/word_cipher/shorthand.md.
"""
import collections
import glob
import itertools
import math
import random
import re
import xml.etree.ElementTree as ET

from scripts.lib.out import results as _res  # куда писать
from scripts.lib.text import inventory as I
from scripts.lib.text.regexes import LOWER_RUN  # именованные регулярки


def load_cremma():
    dipp, expp = [], []
    for f in sorted(glob.glob("corpora/cremma-medieval-lat/data/*/*.xml")):
        if f.endswith(".chocomufin.xml"): continue
        try: root = ET.parse(f).getroot()
        except ET.ParseError: root = None
        if root is None: continue
        for el in root.iter():
            if not el.tag.endswith("String"): continue
            t = el.get("CONTENT") or ""
            if not t: continue
            dipp.extend(t.split())
            keep = set(I.LETTERS)
            w = "".join(ch for ch in t.lower() if ch in keep)
            expp.extend(w.split())
    return dipp, expp

def h2(words):
    c = collections.Counter()
    for w in words:
        s = " " + w + " "
        for a, b in itertools.pairwise(s): c[(a, b)] += 1
    tot = sum(c.values()); prev = collections.Counter()
    for (a, b), n in c.items(): prev[a] += n
    return -sum(n/tot*math.log2(n/prev[a]) for (a, b), n in c.items())

def within(words):
    c1 = collections.Counter(); c2 = collections.Counter(); cn = collections.Counter()
    for w in words:
        for i, g in enumerate(w):
            c1[g] += 1
            if i: c2[g] += 1; cn[(w[i-1], g)] += 1
    n = sum(c2.values()); N = sum(c1.values())
    return sum(k/n*math.log2((k/n)/((c1[a]/N)*(c2[b]/n))) for (a, b), k in cn.items())

def bound(words):
    c1 = collections.Counter(); c2 = collections.Counter(); cn = collections.Counter()
    for a, b in itertools.pairwise(words):
        if not a or not b: continue
        c1[a[-1]] += 1; c2[b[0]] += 1; cn[(a[-1], b[0])] += 1
    n = sum(cn.values())
    if not n: return 0.0
    return sum(k/n*math.log2((k/n)/((c1[a]/n)*(c2[b]/n))) for (a, b), k in cn.items())

def row(name, ws):
    return "| %s | %d | %d | %.2f | %.2f | %.3f |" % (name, len(ws), len(set(ws)), h2(ws), within(ws), bound(ws))

def abbrev(w, level, R):
    if level == 0: return w
    if level == 1: return w  # предлоги слиты (обрабатывается на уровне потока)
    if level == 2 and len(w) > 3 and w[-1] in "aeiou": return w[:-1]
    if level == 3 and len(w) > 4 and w.endswith(("us","um","am","em","is","ae","os")): return w[:-2]
    if level == 4 and len(w) > 5: return w[0] + w[1] + w[3:]   # выпадение внутренней гласной
    return w

def main():
    dipl, exp = load_cremma()
    if not dipl:
        print("cremma не найдена — беру Плиния с синтетическими сокращениями"); dipl = exp = []
    rnd = random.Random(3)
    out = ["# Скоропись: три эксперимента", "",
           "| вариант | токенов | типов | h2 | внутри | стык |", "|---|---|---|---|---|---|"]
    if dipl:
        out.append(row("дипломатическая запись", dipl))
        out.append(row("раскрытая запись", exp))
        base = exp
    else:
        base = [w.lower() for w in re.findall(LOWER_RUN, open(corpus.path(corpus.PLINY),encoding="utf-8").read().lower())][:20000]
        out.append(row("латынь как есть", base))
    # уровни порчи
    for lvl in range(1, 5):
        out.append(row("порча L%d" % lvl, [abbrev(w, lvl, rnd) for w in base]))
    # лигатуры
    tri = collections.Counter()
    for w in base:
        s = " " + w + " "
        for i in range(len(s)-2): tri[s[i:i+3]] += 1
    for k in (20, 50, 100):
        top = [t for t, _ in tri.most_common(k)]
        m = {t: chr(0x400 + i) for i, t in enumerate(top)}
        conv = []
        for w in base:
            s = w
            for t, sym in m.items(): s = s.replace(t, sym)
            conv.append(s)
        out.append(row("лигатуры, %d знаков" % k, conv))
    out += ["", "Эталон рукописи — canon.EVA (types/h2/within/boundary), см. tabs.ref_line()."]
    txt = "\n".join(out)
    _res.write(_res.MECHANISMS, _res.SHORTHAND, txt)
    print(txt)

if __name__ == "__main__":
    main()
