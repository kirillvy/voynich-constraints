from scripts.lib.out import corpus

"""Собирает файлы устройства из корпуса: список слов, таблицу переходов,
распределение длин строк и инвентарь колеса.

Выход: data/device_v1/lexicon.tsv, data/device_v1/transitions.tsv, data/device_v1/lengths.tsv, data/device_v1/wheel.tsv
Запуск: ./run -m scripts.corpora.build_device
"""
import collections
import itertools
import json
import os

from scripts.lib.out import device as _DEV  # имена файлов устройства
from scripts.lib.text import inventory as _inv  # единый инвентарь слогов
from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    NOT_LETTER_DOT,
    TAGS,
)


def clean(t):
    t = TAGS.sub("", t); t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in NOT_LETTER_DOT.sub(".", t).split(".") if w]

recs = [json.loads(l) for l in open(corpus.path(corpus.EVA_LINES))]
recs = [r for r in recs if r.get("line_type") == "paragraph"]
lines = []
sec_of = collections.defaultdict(collections.Counter)
for r in recs:
    l = clean(r.get("text_clean") or "")
    if len(l) >= 2:
        lines.append(l)
        for w in l: sec_of[w][r.get("section")] += 1

os.makedirs("data/device_v1", exist_ok=True)

freq = collections.Counter(w for l in lines for w in l)
with open(_DEV.path(_DEV.LEXICON), "w", encoding="utf-8") as f:
    f.write("word\tcount\tsection\n")
    for w, q in freq.most_common():
        f.write("%s\t%d\t%s\n" % (w, q, sec_of[w].most_common(1)[0][0]))

tr = collections.Counter()
for l in lines:
    for a, b in itertools.pairwise(l):
        tr[(a[-1], b[0])] += 1
rowtot = collections.Counter()
for (a, b), q in tr.items():
    rowtot[a] += q
with open(_DEV.path(_DEV.TRANSITIONS), "w", encoding="utf-8") as f:
    f.write("last_glyph\tfirst_glyph\tcount\tp\n")
    for (a, b), q in tr.most_common():
        f.write("%s\t%s\t%d\t%.5f\n" % (a, b, q, q / rowtot[a]))

ln = collections.Counter(len(l) for l in lines)
with open(_DEV.path(_DEV.LENGTHS), "w", encoding="utf-8") as f:
    f.write("words_per_line\tlines\n")
    for n, q in sorted(ln.items()):
        f.write("%d\t%d\n" % (n, q))

PRE  = _inv.PRE_WHEEL
CORE = _inv.CORE_WHEEL
VOW = _inv.VOW
SUF  = _inv.SUF_WHEEL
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
with open(_DEV.path(_DEV.WIDTHS), "w", encoding="utf-8") as f:
    f.write("paragraph_width_chars\tparagraphs\n")
    for w, q in sorted(wc.items()): f.write("%d\t%d\n" % (w, q))
lc = collections.Counter(len(p) for p in paras)
with open(_DEV.path(_DEV.PARAGRAPH_LINES), "w", encoding="utf-8") as f:
    f.write("lines_in_paragraph\tparagraphs\n")
    for n, q in sorted(lc.items()): f.write("%d\t%d\n" % (n, q))

with open(_DEV.path(_DEV.WHEEL), "w", encoding="utf-8") as f:
    f.write("slot\tsymbol\tweight\n")
    for slot, inv in (("prefix", PRE), ("core", CORE), ("vowel", VOW), ("suffix", SUF)):
        f.writelines("{}\t{}\t1\n".format(slot, s or "∅") for s in inv)

print("устройство собрано: %d слов, %d переходов, %d строк, %d узлов колеса"
      % (len(freq), len(tr), len(ln), len(PRE) + len(CORE) + len(VOW) + len(SUF)))
