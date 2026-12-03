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
"""Собирает файлы устройства из корпуса: список слов, таблицу переходов,
распределение длин строк и инвентарь колеса.

Выход: device/lexicon.tsv, device/transitions.tsv, device/lengths.tsv, device/wheel.tsv
Запуск: python3 build_device.py
"""
import json, re, collections, os
import inventory as _inv  # единый инвентарь слогов

def clean(t):
    t = re.sub(r"<[^>]*>", "", t); t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]

recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
recs = [r for r in recs if r.get("line_type") == "paragraph"]
lines = []
sec_of = collections.defaultdict(collections.Counter)
for r in recs:
    l = clean(r.get("text_clean") or "")
    if len(l) >= 2:
        lines.append(l)
        for w in l: sec_of[w][r.get("section")] += 1

os.makedirs("device", exist_ok=True)

freq = collections.Counter(w for l in lines for w in l)
with open("device/lexicon.tsv", "w", encoding="utf-8") as f:
    f.write("word\tcount\tsection\n")
    for w, q in freq.most_common():
        f.write("%s\t%d\t%s\n" % (w, q, sec_of[w].most_common(1)[0][0]))

tr = collections.Counter()
for l in lines:
    for a, b in zip(l, l[1:]):
        tr[(a[-1], b[0])] += 1
rowtot = collections.Counter()
for (a, b), q in tr.items():
    rowtot[a] += q
with open("device/transitions.tsv", "w", encoding="utf-8") as f:
    f.write("last_glyph\tfirst_glyph\tcount\tp\n")
    for (a, b), q in tr.most_common():
        f.write("%s\t%s\t%d\t%.5f\n" % (a, b, q, q / rowtot[a]))

ln = collections.Counter(len(l) for l in lines)
with open("device/lengths.tsv", "w", encoding="utf-8") as f:
    f.write("words_per_line\tlines\n")
    for n, q in sorted(ln.items()):
        f.write("%d\t%d\n" % (n, q))

PRE  = ["", "qo", "o", "y", "ai", "a", "ot", "ok", "ol", "ch", "sh", "d", "s"]
CORE = ["k", "t", "p", "l", "r", "m", "d", "s", "ch", "sh", "n", "q", "c"]
VOW = _inv.VOW
SUF  = ["", "dy", "edy", "aiin", "iin", "ol", "or", "ar", "al", "y", "am",
        "ey", "l", "n", "s"]
# ширина абзаца и число строк в абзаце (нужно для раскладки по рисунку)
paras = []; cur = []
for r in recs:
    if "<%>" in (r.get("markers") or []) and cur:
        paras.append(cur); cur = []
    if len(clean(r.get("text_clean") or "")) >= 2:
        cur.append(" ".join(w for w in clean(r.get("text_clean") or "") if w))
if cur: paras.append(cur)
paras = [p for p in paras if len(p) >= 2]
wc = collections.Counter(max(len(l) for l in p) for p in paras)
with open("device/widths.tsv", "w", encoding="utf-8") as f:
    f.write("paragraph_width_chars\tparagraphs\n")
    for w, q in sorted(wc.items()): f.write("%d\t%d\n" % (w, q))
lc = collections.Counter(len(p) for p in paras)
with open("device/paragraph_lines.tsv", "w", encoding="utf-8") as f:
    f.write("lines_in_paragraph\tparagraphs\n")
    for n, q in sorted(lc.items()): f.write("%d\t%d\n" % (n, q))

with open("device/wheel.tsv", "w", encoding="utf-8") as f:
    f.write("slot\tsymbol\tweight\n")
    for slot, inv in (("prefix", PRE), ("core", CORE), ("vowel", VOW), ("suffix", SUF)):
        for s in inv:
            f.write("%s\t%s\t1\n" % (slot, s or "∅"))

print("устройство собрано: %d слов, %d переходов, %d строк, %d узлов колеса"
      % (len(freq), len(tr), len(ln), len(PRE) + len(CORE) + len(VOW) + len(SUF)))
