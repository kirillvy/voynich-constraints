#!/usr/bin/env python3
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
import corpus
"""Фонотактика: какие начала и хвосты слогов легальны и похоже ли это на язык.

Три теста:
1. инвентарь: сколько разных начал/хвостов нужно, чтобы покрыть 90% слогов;
2. принцип сонорности (SSP): в настоящем языке кластер в начале слога растёт
   по звонкости (pr-, tr-), а в конце — падает (-rt, -ns). Считаем нарушения;
3. переходы: доля возможных пар слогов, которые реально встречаются, и
   предсказуемость пары на отложенных страницах.

Запуск: python3 phonotactics.py
"""
import json, re, collections, math, statistics, random

import inventory as _inv  # единый инвентарь
MULTI, VOW = _inv.MULTI, _inv.VOWELS
SON = {"p": 1, "t": 1, "k": 1, "q": 1, "c": 1, "cth": 1, "ckh": 1, "cph": 1, "cfh": 1,
       "f": 2, "s": 2, "sh": 2, "ch": 2, "h": 2,
       "m": 3, "n": 3, "l": 4, "r": 4, "y": 5}
LAT_SON = {"p": 1, "t": 1, "k": 1, "c": 1, "b": 1, "d": 1, "g": 1, "q": 1,
           "f": 2, "s": 2, "h": 2, "x": 2,
           "m": 3, "n": 3, "l": 4, "r": 4, "v": 5, "i": 5, "u": 5}


def glyphs(w, multi=MULTI):
    out, i = [], 0
    while i < len(w):
        for m in multi:
            if w.startswith(m, i): out.append(m); i += len(m); break
        else:
            out.append(w[i]); i += 1
    return out


def syllabify(w, vow=VOW, multi=MULTI):
    g = glyphs(w, multi); n = len(g)
    if not n: return []
    vp = [i for i, x in enumerate(g) if x in vow]
    if not vp: return ["".join(g)]
    st = []
    for k, v in enumerate(vp):
        lim = (vp[k - 1] + 1) if k else 0; j = v
        while j - 1 >= lim and g[j - 1] not in vow: j -= 1
        st.append(j)
    st[0] = 0
    return ["".join(g[a:b]) for a, b in zip(st, st[1:] + [n]) if b > a]


def parts(s, vow=VOW, multi=MULTI, son=SON):
    g = glyphs(s, multi)
    i = 0
    while i < len(g) and g[i] not in vow: i += 1
    onset, v = g[:i], i
    while v < len(g) and g[v] in vow: v += 1
    coda = g[v:]
    return onset, g[i:v], coda


def ssp(cl, son):
    vals = [son.get(c, 3) for c in cl]
    return all(a < b for a, b in zip(vals, vals[1:]))   # начало растёт


def ssp_down(cl, son):
    vals = [son.get(c, 3) for c in cl]
    return all(a > b for a, b in zip(vals, vals[1:]))   # хвост падает


def analyse(name, words, vow, multi, son):
    sy = [s for w in words for s in syllabify(w, vow, multi)]
    ons, cod = collections.Counter(), collections.Counter()
    for s in sy:
        o, v, c = parts(s, vow, multi, son)
        ons["".join(o) or "∅"] += 1; cod["".join(c) or "∅"] += 1

    def cover(cnt):
        tot = sum(cnt.values()); acc = 0
        for i, (k, q) in enumerate(cnt.most_common(), 1):
            acc += q
            if acc / tot >= 0.9: return i
        return len(cnt)
    cl_on = [(k, q) for k, q in ons.items() if k not in ("∅",) and len(glyphs(k, multi)) >= 2]
    cl_co = [(k, q) for k, q in cod.items() if k != "∅" and len(glyphs(k, multi)) >= 2]
    viol_on = sum(q for k, q in cl_on if not ssp(glyphs(k, multi), son))
    viol_co = sum(q for k, q in cl_co if not ssp_down(glyphs(k, multi), son))
    print("%-10s слогов %6d | начал %3d (90%% по %2d) | хвостов %3d (90%% по %2d)"
          % (name, len(sy), len(ons), cover(ons), len(cod), cover(cod)))
    print("           кластеров в начале %d (%.0f%% токенов слогов), нарушают SSP %.1f%%"
          % (len(cl_on), 100 * sum(q for _, q in cl_on) / len(sy),
             100 * viol_on / max(1, sum(q for _, q in cl_on))))
    print("           кластеров в конце %d (%.0f%%), нарушают падение %.1f%%"
          % (len(cl_co), 100 * sum(q for _, q in cl_co) / len(sy),
             100 * viol_co / max(1, sum(q for _, q in cl_co))))
    return sy


if __name__ == "__main__":
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    mw = []
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        t = re.sub(r"<[^>]*>", " ", r.get("text_clean") or "")
        mw += [x.strip().lower() for x in re.split(r"[.,;?]", t)
               if x.strip() and re.fullmatch(r"[A-Za-z]+", x.strip())]
    msy = analyse("рукопись", mw, VOW, MULTI, SON)
    lat = [w for w in re.split(r"[^a-z]+", open(corpus.path("pliny.txt"), encoding="utf-8").read().lower()) if w]
    lat = [w.replace("j", "i").replace("u", "v") for w in lat]
    lsy = analyse("латынь", lat, set("aeiouy"), [], LAT_SON)
    # переходы между слогами внутри слова
    pairs = collections.Counter()
    for w in mw:
        s = syllabify(w)
        for a, b in zip(s, s[1:]): pairs[(a, b)] += 1
    top = [s for s, _ in collections.Counter(msy).most_common(50)]
    idx = {s: i for i, s in enumerate(top)}
    seen = sum(1 for (a, b) in pairs if a in idx and b in idx)
    print("\nпары слогов: %d типов, %d токенов; из 50x50=2500 возможных пар между топ-50 "
          "встречается %d (%.0f%%)" % (len(pairs), sum(pairs.values()), seen, 100 * seen / 2500))
    # предсказуемость пары на отложенных страницах
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        pages[r["page_id"]].extend(s for x in re.split(r"[.,;?]", re.sub(r"<[^>]*>", " ", r.get("text_clean") or ""))
                                   if x.strip() and re.fullmatch(r"[A-Za-z]+", x.strip()) for s in syllabify(x))
    ps = sorted(pages); random.Random(11).shuffle(ps)
    out = set(ps[:int(len(ps) * 0.1)])
    bi = collections.Counter()
    for p, ss in pages.items():
        if p in out: continue
        for a, b in zip(ss, ss[1:]): bi[(a, b)] += 1
    ctx = collections.defaultdict(collections.Counter)
    for (a, b), q in bi.items(): ctx[a][b] += q
    tot = sum(bi.values())
    def perplex(ss):
        n = 0; bits = 0.0
        for a, b in zip(ss, ss[1:]):
            row = ctx.get(a)
            if not row or b not in row:
                n += 1; bits += 11.0   # штраф за невиденную пару
                continue
            p = row[b] / sum(row.values())
            n += 1; bits += -math.log2(p)
        return bits / n if n else 0
    held = [s for p, ss in pages.items() if p in out for s in ss]
    print("предсказание следующего слога на отложенных страницах: %.2f бита "
          "(равномерно по %d слогам было бы %.2f)" % (perplex(held), len(set(msy)), math.log2(len(set(msy)))))
